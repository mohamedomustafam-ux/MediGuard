"""Tests for the MediGuard data layer. Run from the project root:  python -m unittest"""

import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from database import database as db


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        patcher = mock.patch.object(db, "DB_PATH", Path(tmp.name) / "test.db")
        patcher.start()
        self.addCleanup(patcher.stop)
        db.init_db()

    def test_all_tables_are_created(self):
        connection = db.get_connection()
        names = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
        }
        connection.close()
        expected = {
            "patients", "medical_history", "medications",
            "prescriptions", "prescription_items", "safety_alerts",
        }
        self.assertTrue(expected.issubset(names))

    def test_patient_code_must_be_unique(self):
        db.create_patient("DEMO-001", 30)
        with self.assertRaises(sqlite3.IntegrityError):
            db.create_patient("DEMO-001", 31)

    def test_age_must_be_between_0_and_120(self):
        with self.assertRaises(sqlite3.IntegrityError):
            db.create_patient("DEMO-002", 150)

    def test_patient_history_is_saved(self):
        patient_id = db.create_patient("DEMO-003", 40, "Demo Condition A", "note")
        history = db.get_patient_history(patient_id)
        self.assertEqual(history, [{"condition_name": "Demo Condition A", "notes": "note"}])

    def test_medication_name_is_unique_ignoring_case(self):
        db.create_medication("drugA", "Drug A")
        with self.assertRaises(sqlite3.IntegrityError):
            db.create_medication("DRUGA", "Drug A again")

    def test_prescription_requires_existing_patient(self):
        medication_id = db.create_medication("drugB", "Drug B")
        with self.assertRaises(sqlite3.IntegrityError):
            db.create_prescription_with_item(999, medication_id)

    def test_prescription_is_created_and_counted(self):
        patient_id = db.create_patient("DEMO-004", 50)
        medication_id = db.create_medication("drugC", "Drug C")
        prescription_id = db.create_prescription_with_item(patient_id, medication_id)

        self.assertEqual(db.count_prescriptions(), 1)
        record = db.get_all_prescriptions()[0]
        self.assertEqual(record["id"], prescription_id)
        self.assertEqual(record["patient_code"], "DEMO-004")
        self.assertEqual(record["medication"], "Drug C")
        self.assertEqual(record["status"], "draft")

    def test_alert_severity_is_restricted(self):
        connection = db.get_connection()
        with self.assertRaises(sqlite3.IntegrityError):
            connection.execute(
                "INSERT INTO safety_alerts (severity, alert_message) VALUES ('green', 'x')"
            )
        connection.close()


if __name__ == "__main__":
    unittest.main()
