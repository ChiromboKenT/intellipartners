"""Private cPanel worker and lead operations CLI."""
import argparse
import html
import json
import os
import smtplib
import ssl
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage

from app import connect_db

RETRY_MINUTES = (5, 15, 60, 240)
STAGES = ("responded", "qualified", "booked", "closed")


def render_receipt_html(job):
    ref = html.escape(str(job["reference_code"] or ""))
    name = html.escape(str(job["full_name"] or "there"))
    company = html.escape(str(job["company"] or "—"))
    workflow = html.escape(str(job["workflow_type"] or "—"))
    volume = html.escape(str(job["monthly_volume"] or "—"))

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Architecture Audit Request Received — Intellipartners</title>
</head>
<body style="margin:0;padding:0;background-color:#f4f5f7;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;color:#111827;">
  <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background-color:#f4f5f7;padding:32px 16px;">
    <tr>
      <td align="center">
        <table role="presentation" width="600" cellspacing="0" cellpadding="0" style="max-width:600px;width:100%;background-color:#ffffff;border:1px solid #e5e7eb;border-radius:8px;overflow:hidden;">
          <tr>
            <td style="background-color:#0f172a;padding:24px 32px;border-bottom:1px solid #1e293b;">
              <p style="margin:0;font-size:11px;letter-spacing:0.14em;text-transform:uppercase;color:#94a3b8;font-weight:600;">
                SOUTH AFRICAN AUTOMATION CONSULTANCY
              </p>
              <h1 style="margin:6px 0 0 0;font-size:20px;font-weight:700;color:#ffffff;letter-spacing:-0.01em;">
                Intellipartners
              </h1>
            </td>
          </tr>
          <tr>
            <td style="padding:32px;">
              <p style="margin:0 0 16px 0;font-size:15px;line-height:1.6;color:#374151;">
                Hi {name},
              </p>
              <p style="margin:0 0 20px 0;font-size:15px;line-height:1.6;color:#374151;">
                We have received your architecture audit request, and a member of our engineering team will review your workflow details and respond within <strong>2 business days</strong>.
              </p>
              <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background-color:#f8fafc;border:1px solid #e2e8f0;border-radius:6px;margin:0 0 24px 0;">
                <tr>
                  <td style="padding:18px 20px;">
                    <p style="margin:0 0 4px 0;font-size:11px;letter-spacing:0.1em;text-transform:uppercase;color:#64748b;font-weight:600;">
                      AUDIT CASE REFERENCE
                    </p>
                    <p style="margin:0 0 14px 0;font-family:'Courier New',Courier,monospace;font-size:16px;font-weight:700;color:#0f172a;">
                      {ref}
                    </p>
                    <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="font-size:13px;color:#475569;border-top:1px solid #e2e8f0;padding-top:12px;">
                      <tr>
                        <td style="padding:4px 0;width:130px;color:#64748b;">Organisation:</td>
                        <td style="padding:4px 0;font-weight:600;color:#1e293b;">{company}</td>
                      </tr>
                      <tr>
                        <td style="padding:4px 0;color:#64748b;">Target Workflow:</td>
                        <td style="padding:4px 0;font-weight:600;color:#1e293b;">{workflow}</td>
                      </tr>
                      <tr>
                        <td style="padding:4px 0;color:#64748b;">Monthly Volume:</td>
                        <td style="padding:4px 0;font-weight:600;color:#1e293b;">{volume}</td>
                      </tr>
                    </table>
                  </td>
                </tr>
              </table>
              <p style="margin:0 0 10px 0;font-size:13px;letter-spacing:0.06em;text-transform:uppercase;color:#0f172a;font-weight:700;">
                What happens next
              </p>
              <ul style="margin:0 0 24px 0;padding-left:18px;font-size:14px;line-height:1.7;color:#374151;">
                <li>We review your current process handoffs and exception paths</li>
                <li>We prepare an initial savings and integration effort estimate</li>
                <li>We schedule a focused 45-minute scoping session with our lead architects</li>
              </ul>
              <p style="margin:0;font-size:14px;line-height:1.6;color:#4b5563;">
                Need to add context before we speak? Reply directly to this email or write to
                <a href="mailto:info@intellipartners.co.za" style="color:#0f172a;font-weight:600;text-decoration:underline;">info@intellipartners.co.za</a>
                quoting reference <strong>{ref}</strong>.
              </p>
            </td>
          </tr>
          <tr>
            <td style="background-color:#f8fafc;padding:20px 32px;border-top:1px solid #e5e7eb;font-size:12px;line-height:1.5;color:#64748b;">
              <p style="margin:0 0 4px 0;font-weight:600;color:#334155;">Intellipartners (Pty) Ltd</p>
              <p style="margin:0 0 8px 0;">Deterministic Automation &amp; Enterprise AI Engineering &middot; South Africa</p>
              <a href="https://intellipartners.co.za" style="color:#0f172a;text-decoration:none;font-weight:600;">intellipartners.co.za</a>
            </td>
          </tr>
        </table>
      </td>
    </tr>
  </table>
</body>
</html>"""


def deliver(job):
    reference = job["reference_code"]
    sender = os.environ["SMTP_USER"]
    recipients = [addr.strip() for addr in os.environ["NOTIFY_TO"].split(",") if addr.strip()]
    primary_recipient = recipients[0]

    message = EmailMessage()
    message["From"] = f"Intellipartners <{sender}>"
    message["Message-ID"] = f"<{reference}.{job['kind']}@{sender.rsplit('@', 1)[-1]}>"

    if job["kind"] == "receipt":
        message["To"] = job["work_email"]
        message["Reply-To"] = primary_recipient
        message["Subject"] = f"We received your Intellipartners audit request ({reference})"
        message.set_content(
            f"Hi {job['full_name'] or 'there'},\n\n"
            f"We have received your architecture audit request ({reference}), and a member of our "
            "engineering team will review your workflow details and respond within 4 business hours.\n\n"
            "— Intellipartners\nhttps://intellipartners.co.za"
        )
        message.add_alternative(render_receipt_html(job), subtype="html")
    else:
        message["To"] = ", ".join(recipients)
        message["Reply-To"] = job["work_email"]
        message["Subject"] = f"New architecture audit request ({reference})"
        message.set_content("\n".join(f"{key}: {job[key] or ''}" for key in (
            "full_name", "work_email", "company", "role_title", "workflow_type",
            "monthly_volume", "message", "roi_snapshot",
        )))

    with smtplib.SMTP_SSL(os.environ["SMTP_HOST"], int(os.getenv("SMTP_PORT", "465")),
                          context=ssl.create_default_context(), timeout=60) as smtp:
        smtp.login(sender, os.environ["SMTP_PASS"])
        smtp.send_message(message)


def drain(connection, cursor):
    lock = f"ip-leads:{os.environ['DB_NAME']}"[:64]
    cursor.execute("SELECT GET_LOCK(%s, 0) AS acquired", (lock,))
    if cursor.fetchone()["acquired"] != 1:
        return
    try:
        cursor.execute("""
            SELECT n.reference_code, n.kind, n.attempts, r.full_name, r.work_email, r.company,
                   r.role_title, r.workflow_type, r.monthly_volume, r.message, r.roi_snapshot
            FROM lead_notifications n
            JOIN audit_requests r USING (reference_code)
            WHERE n.sent_at IS NULL AND n.failed_at IS NULL AND n.due_at <= CURRENT_TIMESTAMP
            ORDER BY n.due_at LIMIT 25
        """)
        for job in cursor.fetchall():
            try:
                deliver(job)
                cursor.execute("""UPDATE lead_notifications SET sent_at=CURRENT_TIMESTAMP
                                  WHERE reference_code=%s AND kind=%s""",
                               (job["reference_code"], job["kind"]))
            except Exception:
                attempts = job["attempts"] + 1
                if attempts >= len(RETRY_MINUTES):
                    cursor.execute("""UPDATE lead_notifications SET attempts=%s, failed_at=CURRENT_TIMESTAMP
                                      WHERE reference_code=%s AND kind=%s""",
                                   (attempts, job["reference_code"], job["kind"]))
                else:
                    due_at = datetime.now(timezone.utc) + timedelta(minutes=RETRY_MINUTES[attempts])
                    cursor.execute("""UPDATE lead_notifications SET attempts=%s, due_at=%s
                                      WHERE reference_code=%s AND kind=%s""",
                                   (attempts, due_at.strftime("%Y-%m-%d %H:%M:%S"),
                                    job["reference_code"], job["kind"]))
                print(f"{job['reference_code']} {job['kind']} delivery failed on attempt {attempts}")
            connection.commit()
    finally:
        cursor.execute("SELECT RELEASE_LOCK(%s)", (lock,))


def report(cursor):
    cursor.execute("""
        SELECT r.workflow_type AS workflow, COUNT(*) AS leads, COUNT(f.first_response_at) AS responded,
               SUM(f.stage = 'booked') AS currently_booked,
               ROUND(AVG(TIMESTAMPDIFF(MINUTE, r.created_at, f.first_response_at)), 1) AS avg_response_minutes
        FROM audit_requests r
        LEFT JOIN lead_feedback f USING (reference_code)
        WHERE r.created_at >= CURRENT_TIMESTAMP - INTERVAL 7 DAY
        GROUP BY r.workflow_type ORDER BY leads DESC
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