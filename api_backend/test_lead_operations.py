import os
import unittest
from unittest.mock import MagicMock, patch

from app import app, save_lead
from lead_jobs import drain


class LeadOperationsTests(unittest.TestCase):
    def test_request_returns_reference_after_save(self):
        with patch("app.save_lead") as save:
            response = app.test_client().post("/api/contact", json={
                "fullName": "Test User", "workEmail": "test@example.com",
                "company": "Example", "message": "Process review",
            })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["referenceCode"], save.call_args.args[0])

    def test_save_commits_lead_and_notification_jobs_together(self):
        with patch("app.connect_db") as connect, patch.dict(os.environ, {"SEND_LEAD_RECEIPT": "1"}):
            connection = connect.return_value.__enter__.return_value
            cursor = connection.cursor.return_value.__enter__.return_value
            save_lead("IP-TEST", {}, None)
            self.assertEqual(cursor.executemany.call_args.args[1], [
                ("IP-TEST", "team"), ("IP-TEST", "receipt"),
            ])
            connection.commit.assert_called_once()

    def test_job_write_error_prevents_commit(self):
        with patch("app.connect_db") as connect:
            connection = connect.return_value.__enter__.return_value
            cursor = connection.cursor.return_value.__enter__.return_value
            cursor.executemany.side_effect = RuntimeError("job write failed")
            with self.assertRaises(RuntimeError):
                save_lead("IP-TEST", {}, None)
            connection.commit.assert_not_called()

    def test_worker_marks_sent_and_schedules_failure(self):
        connection, cursor = MagicMock(), MagicMock()
        cursor.fetchone.return_value = {"acquired": 1}
        cursor.fetchall.return_value = [
            {"reference_code": "IP-ONE", "kind": "team", "attempts": 0},
            {"reference_code": "IP-TWO", "kind": "team", "attempts": 0},
            {"reference_code": "IP-THREE", "kind": "team", "attempts": 5},
        ]
        with patch.dict(os.environ, {"DB_NAME": "test"}), patch(
            "lead_jobs.deliver", side_effect=[None, OSError(), OSError()]
        ):
            drain(connection, cursor)
        statements = [call.args[0] for call in cursor.execute.call_args_list]
        self.assertTrue(any("SET sent_at" in sql for sql in statements))
        self.assertTrue(any("due_at=%s" in sql for sql in statements))
        self.assertTrue(any("failed_at=CURRENT_TIMESTAMP" in sql for sql in statements))
        self.assertEqual(connection.commit.call_count, 3)
