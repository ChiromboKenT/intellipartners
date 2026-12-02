import json
import os
import re
import secrets
from datetime import datetime, timezone
from pathlib import Path

import pymysql
from dotenv import load_dotenv
from flask import Flask, jsonify, request

load_dotenv(Path(__file__).with_name(".env"))
app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 32768


def connect_db():
    return pymysql.connect(
        host=os.getenv("DB_HOST", "localhost"), database=os.environ["DB_NAME"],
        user=os.environ["DB_USER"], password=os.environ["DB_PASS"],
        charset="utf8mb4", connect_timeout=4, read_timeout=5, write_timeout=5,
        cursorclass=pymysql.cursors.DictCursor,
    )


def save_lead(reference, fields, snapshot):
    jobs = ["team"]
    if os.getenv("SEND_LEAD_RECEIPT") == "1":
        jobs.append("receipt")
    with connect_db() as connection, connection.cursor() as cursor:
        cursor.execute(
            """INSERT INTO audit_requests
            (reference_code, full_name, work_email, company, role_title,
             workflow_type, monthly_volume, message, roi_snapshot)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            (reference, *fields.values(), json.dumps(snapshot) if snapshot else None),
        )
        cursor.executemany(
            "INSERT INTO lead_notifications (reference_code, kind) VALUES (%s, %s)",
            [(reference, kind) for kind in jobs],
        )
        connection.commit()


# Passenger may strip the /api mount prefix from PATH_INFO.
@app.get("/api/health")
@app.get("/health")
def health():
    return jsonify(ok=True, service="intellipartners-python-api")


@app.post("/api/contact")
@app.post("/contact")
def contact():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(ok=False, error="Expected a JSON object."), 400
    reference = "IP-" + datetime.now(timezone.utc).strftime("%y%m") + "-" + secrets.token_hex(5).upper()
    if data.get("websiteUrl") or data.get("website_url"):
        return jsonify(ok=True, referenceCode=reference)
    lengths = {"fullName": 180, "workEmail": 254, "company": 180, "roleTitle": 180,
               "workflowType": 180, "monthlyVolume": 32, "message": 5000}
    fields = {}
    for key, limit in lengths.items():
        value = data.get(key, "")
        if not isinstance(value, str) or len(value) > limit:
            return jsonify(ok=False, error=f"Invalid {key}."), 400
        fields[key] = value.strip()
    if not all(fields[k] for k in ("fullName", "company", "message")) or not re.fullmatch(
        r"[^\s@]+@[^\s@]+\.[^\s@]+", fields["workEmail"]
    ):
        return jsonify(ok=False, error="Check the required fields and email address."), 400
    snapshot = data.get("roiSnapshot")
    if snapshot is not None and not isinstance(snapshot, dict):
        return jsonify(ok=False, error="Invalid ROI attachment."), 400
    try:
        save_lead(reference, fields, snapshot)
    except (KeyError, pymysql.MySQLError):
        app.logger.exception("Lead storage failed")
        return jsonify(ok=False, error="We could not save your request. Please email it directly."), 503
    return jsonify(ok=True, referenceCode=reference)
