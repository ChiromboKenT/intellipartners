"""Private cPanel worker and lead operations CLI."""
import argparse
import json
import os
import smtplib
import ssl
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage

from app import connect_db

RETRY_MINUTES = (5, 15, 60, 240, 720)
STAGES = ("responded", "qualified", "booked", "closed")


def deliver(job):
    reference = job["reference_code"]
    sender = os.environ["SMTP_USER"]
    recipient = os.environ["NOTIFY_TO"]
    message = EmailMessage()
    message["From"] = sender
    message["Message-ID"] = f"<{reference}.{job['kind']}@{sender.rsplit('@', 1)[-1]}>"
    if job["kind"] == "receipt":
        message["To"] = job["work_email"]
        message["Reply-To"] = recipient
        message["Subject"] = f"We received your Intellipartners audit request ({reference})"
        message.set_content(f"Thank you for requesting an architecture audit. Your reference is {reference}. "
                            "Our team will review the details and follow up by email.")
    else:
        message["To"] = recipient
        message["Reply-To"] = job["work_email"]
        message["Subject"] = f"New architecture audit request ({reference})"
        message.set_content("\n".join(f"{key}: {job[key] or ''}" for key in (
            "full_name", "work_email", "company", "role_title", "workflow_type",
            "monthly_volume", "message", "roi_snapshot",
        )))
    with smtplib.SMTP_SSL(os.environ["SMTP_HOST"], int(os.getenv("SMTP_PORT", "465")),
                          context=ssl.create_default_context(), timeout=5) as smtp:
        smtp.login(sender, os.environ["SMTP_PASS"])
        smtp.send_message(message)


def drain(connection, cursor):
    lock = f"ip-leads:{os.environ['DB_NAME']}"[:64]
    cursor.execute("SELECT GET_LOCK(%s, 0) AS acquired", (lock,))
    if cursor.fetchone()["acquired"] != 1:
        return
    try:
        cursor.execute("""
            SELECT j.*, r.full_name, r.work_email, r.company, r.role_title,
                   r.workflow_type, r.monthly_volume, r.message, r.roi_snapshot
            FROM lead_notifications j JOIN audit_requests r USING (reference_code)
            WHERE j.sent_at IS NULL AND j.failed_at IS NULL AND j.due_at <= CURRENT_TIMESTAMP
            ORDER BY j.due_at, j.reference_code, j.kind DESC LIMIT 20
        """)
        for job in cursor.fetchall():
            key = job["reference_code"], job["kind"]
            try:
                deliver(job)
            except (KeyError, OSError, smtplib.SMTPException, ValueError):
                attempt = job["attempts"] + 1
                if attempt > len(RETRY_MINUTES):
                    cursor.execute("""UPDATE lead_notifications SET attempts=%s, failed_at=CURRENT_TIMESTAMP
                                      WHERE reference_code=%s AND kind=%s""", (attempt, *key))
                else:
                    delay = timedelta(minutes=RETRY_MINUTES[attempt - 1])
                    due = datetime.now(timezone.utc).replace(tzinfo=None) + delay
                    cursor.execute("""UPDATE lead_notifications SET attempts=%s, due_at=%s
                                      WHERE reference_code=%s AND kind=%s""", (attempt, due, *key))
                print(f"{key[0]} {key[1]} delivery failed on attempt {attempt}")
            else:
                cursor.execute("""UPDATE lead_notifications SET sent_at=CURRENT_TIMESTAMP
                                  WHERE reference_code=%s AND kind=%s""", key)
            connection.commit()
    finally:
        cursor.execute("SELECT RELEASE_LOCK(%s)", (lock,))


def report(cursor):
    cursor.execute("""
        SELECT COALESCE(NULLIF(r.workflow_type,''),'Unspecified') AS workflow,
               COUNT(*) AS leads, COUNT(f.first_response_at) AS responded,
               SUM(f.stage='booked') AS currently_booked,
               ROUND(AVG(TIMESTAMPDIFF(MINUTE,r.created_at,f.first_response_at))) AS avg_response_minutes
        FROM audit_requests r LEFT JOIN lead_feedback f USING (reference_code)
        WHERE r.created_at >= CURRENT_TIMESTAMP - INTERVAL 7 DAY
        GROUP BY 1 ORDER BY 2 DESC
    """)
    workflows = cursor.fetchall()
    cursor.execute("""
        SELECT COUNT(*) AS pending, COUNT(failed_at) AS failed,
               TIMESTAMPDIFF(MINUTE,MIN(due_at),CURRENT_TIMESTAMP) AS oldest_due_minutes
        FROM lead_notifications WHERE sent_at IS NULL
    """)
    queue = cursor.fetchone()
    cursor.execute("""
        SELECT COUNT(*) AS open_over_four_elapsed_hours FROM audit_requests r
        LEFT JOIN lead_feedback f USING (reference_code)
        WHERE f.reference_code IS NULL AND r.created_at <= CURRENT_TIMESTAMP - INTERVAL 4 HOUR
    """)
    print(json.dumps({"last_7_days": workflows, "delivery": queue, **cursor.fetchone()}, default=str))
    return int(bool(queue["failed"] or (queue["oldest_due_minutes"] or 0) > 30))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("drain")
    commands.add_parser("report")
    mark = commands.add_parser("mark")
    mark.add_argument("reference")
    mark.add_argument("stage", choices=STAGES)
    retry = commands.add_parser("retry")
    retry.add_argument("reference")
    retry.add_argument("kind", choices=("team", "receipt"))
    args = parser.parse_args()
    with connect_db() as connection, connection.cursor() as cursor:
        cursor.execute("SET time_zone = '+00:00'")
        if args.command == "drain":
            drain(connection, cursor)
        elif args.command == "report":
            return report(cursor)
        elif args.command == "mark":
            cursor.execute("SELECT 1 FROM audit_requests WHERE reference_code=%s", (args.reference,))
            if not cursor.fetchone():
                parser.error("Unknown lead reference")
            cursor.execute("""
                INSERT INTO lead_feedback (reference_code, first_response_at, stage)
                VALUES (%s,CURRENT_TIMESTAMP,%s)
                ON DUPLICATE KEY UPDATE stage=%s
            """, (args.reference, args.stage, args.stage))
        elif args.command == "retry":
            cursor.execute("""UPDATE lead_notifications SET attempts=0, failed_at=NULL, due_at=CURRENT_TIMESTAMP
                              WHERE reference_code=%s AND kind=%s AND failed_at IS NOT NULL
                              AND sent_at IS NULL""", (args.reference, args.kind))
            if not cursor.rowcount:
                parser.error("No failed notification matched")
        connection.commit()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
