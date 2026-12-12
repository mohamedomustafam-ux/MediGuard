"""SQLite data layer for MediGuard.

MediGuard is an educational prototype. All data is synthetic and the database
must never hold real patient information.
"""

import sqlite3
from contextlib import contextmanager
from pathlib import Path

# Database location (git-ignored, created on first run)
DB_PATH = Path(__file__).resolve().parent / "mediguard.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS patients (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_code TEXT UNIQUE NOT NULL,
    age INTEGER CHECK(age BETWEEN 0 AND 120),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS medical_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id INTEGER NOT NULL,
    condition_name TEXT NOT NULL,
    notes TEXT,
    FOREIGN KEY (patient_id) REFERENCES patients(id)
);

-- generic_name is unique ignoring case ("Drug A" and "drug a" are the same medication)
CREATE TABLE IF NOT EXISTS medications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    generic_name TEXT NOT NULL UNIQUE COLLATE NOCASE,
    display_name TEXT,
    data_source TEXT
);

CREATE TABLE IF NOT EXISTS prescriptions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id INTEGER NOT NULL,
    status TEXT DEFAULT 'draft',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (patient_id) REFERENCES patients(id)
);

CREATE TABLE IF NOT EXISTS prescription_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    prescription_id INTEGER NOT NULL,
    medication_id INTEGER NOT NULL,
    dose_text TEXT,
    frequency TEXT,
    duration_days INTEGER,
    FOREIGN KEY (prescription_id) REFERENCES prescriptions(id),
    FOREIGN KEY (medication_id) REFERENCES medications(id)
);

-- Designed for the future review engine; nothing writes to this table yet.
CREATE TABLE IF NOT EXISTS safety_alerts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    prescription_item_id INTEGER,
    severity TEXT CHECK(severity IN ('yellow', 'red')),
    alert_message TEXT NOT NULL,
    explanation TEXT,
    source_reference TEXT,
    review_status TEXT DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (prescription_item_id) REFERENCES prescription_items(id)
);
"""


def get_connection():
    """Create a database connection (rows behave like dictionaries)."""
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


@contextmanager
def _transaction():
    """Commit on success, roll back on error, always close the connection."""
    connection = get_connection()
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def init_db():
    """Create all MediGuard tables if they do not exist yet."""
    with _transaction() as connection:
        connection.executescript(SCHEMA)


# ---------------------------------------------------------------------------
# Patients
# ---------------------------------------------------------------------------

def create_patient(patient_code, age, condition_name=None, notes=None):
    """Save a synthetic patient and an optional medical-history entry."""
    with _transaction() as connection:
        cursor = connection.execute(
            "INSERT INTO patients (patient_code, age) VALUES (?, ?)",
            (patient_code, age),
        )
        patient_id = cursor.lastrowid

        if condition_name and condition_name.strip():
            connection.execute(
                "INSERT INTO medical_history (patient_id, condition_name, notes) "
                "VALUES (?, ?, ?)",
                (patient_id, condition_name.strip(), notes),
            )
        return patient_id


def get_all_patients():
    """Return all synthetic patients, newest first."""
    with _transaction() as connection:
        rows = connection.execute(
            "SELECT id, patient_code, age, created_at FROM patients ORDER BY id DESC"
        ).fetchall()
        return [dict(row) for row in rows]


def get_patient(patient_id):
    """Return one patient by database ID, or None."""
    with _transaction() as connection:
        row = connection.execute(
            "SELECT id, patient_code, age, created_at FROM patients WHERE id = ?",
            (patient_id,),
        ).fetchone()
        return dict(row) if row else None


def get_patient_history(patient_id):
    """Return the patient's synthetic medical history, newest first."""
    with _transaction() as connection:
        rows = connection.execute(
            "SELECT condition_name, notes FROM medical_history "
            "WHERE patient_id = ? ORDER BY id DESC",
            (patient_id,),
        ).fetchall()
        return [dict(row) for row in rows]


# ---------------------------------------------------------------------------
# Medications
# ---------------------------------------------------------------------------

def create_medication(generic_name, display_name, data_source="synthetic"):
    """Add a medication. Raises sqlite3.IntegrityError if the name already exists."""
    with _transaction() as connection:
        cursor = connection.execute(
            "INSERT INTO medications (generic_name, display_name, data_source) "
            "VALUES (?, ?, ?)",
            (generic_name, display_name, data_source),
        )
        return cursor.lastrowid


def get_all_medications():
    """Return all medications, newest first."""
    with _transaction() as connection:
        rows = connection.execute(
            "SELECT id, generic_name, display_name, data_source "
            "FROM medications ORDER BY id DESC"
        ).fetchall()
        return [dict(row) for row in rows]


def get_medication(medication_id):
    """Return one medication by database ID, or None."""
    with _transaction() as connection:
        row = connection.execute(
            "SELECT id, generic_name, display_name, data_source "
            "FROM medications WHERE id = ?",
            (medication_id,),
        ).fetchone()
        return dict(row) if row else None


# ---------------------------------------------------------------------------
# Prescriptions
# ---------------------------------------------------------------------------

def create_prescription_with_item(patient_id, medication_id):
    """Create a draft prescription with one placeholder item."""
    with _transaction() as connection:
        cursor = connection.execute(
            "INSERT INTO prescriptions (patient_id, status) VALUES (?, 'draft')",
            (patient_id,),
        )
        prescription_id = cursor.lastrowid

        connection.execute(
            "INSERT INTO prescription_items "
            "(prescription_id, medication_id, dose_text, frequency, duration_days) "
            "VALUES (?, ?, ?, ?, ?)",
            (
                prescription_id,
                medication_id,
                "SYNTHETIC-PLACEHOLDER",
                "SYNTHETIC-PLACEHOLDER",
                None,
            ),
        )
        return prescription_id


def get_all_prescriptions():
    """Return all prescriptions with patient code and medication name."""
    with _transaction() as connection:
        rows = connection.execute(
            """
            SELECT
                p.id,
                pt.patient_code,
                p.status,
                p.created_at,
                COALESCE(m.display_name, m.generic_name) AS medication
            FROM prescriptions p
            JOIN patients pt ON p.patient_id = pt.id
            JOIN prescription_items pi ON p.id = pi.prescription_id
            JOIN medications m ON pi.medication_id = m.id
            ORDER BY p.id DESC
            """
        ).fetchall()
        return [dict(row) for row in rows]


def count_prescriptions():
    """Return the number of prescriptions."""
    with _transaction() as connection:
        return connection.execute("SELECT COUNT(*) FROM prescriptions").fetchone()[0]


if __name__ == "__main__":
    init_db()
    print("MediGuard database initialized successfully!")
