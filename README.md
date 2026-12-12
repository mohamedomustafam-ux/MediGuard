# MediGuard: Prescription Safety Review (Educational Prototype)

> **Status: early prototype.** All data is synthetic. This is **not** a medical product and must not be used for clinical or prescribing decisions.

## What it is
A Streamlit and SQLite application for managing synthetic patients, a medication catalogue and draft prescriptions. It is the foundation for a tool that will review a prescription against a patient's medical history. The review engine itself is **not implemented yet**.

## Current status
| Component | Status |
|---|---|
| Patient registration and medical history | Working |
| Medication catalogue (synthetic) | Working |
| Draft prescriptions (placeholder dose and frequency) | Working |
| Database schema, including a `safety_alerts` table | Designed, not yet used |
| Drug interaction / contraindication checks | **Not implemented** |
| Machine-learning component | **Not implemented** |

## Data
Everything is entered by the user and is synthetic. The project includes **no medical knowledge base** and no interaction data source has been chosen yet. Do not enter real patient information.

## Design
Six SQLite tables: `patients`, `medical_history`, `medications`, `prescriptions`, `prescription_items`, `safety_alerts`.
- Foreign keys enforced; `CHECK` constraints on age (0 to 120) and alert severity (`yellow` / `red`)
- Parameterised queries and transactions with rollback
- Alerts are designed to carry an explanation, a source reference and a human review status

## Run
```bash
git clone [<repository-url>](https://github.com/mohamedomustafam-ux/MediGuard.git)
cd <repository-folder>
pip install -r requirements.txt
streamlit run app.py
```
The database file (`mediguard.db`) is created on first run and is git-ignored.

## Project structure
```
app.py                 # Streamlit interface
database/database.py   # schema and data-access functions
```

## Roadmap
1. Choose an openly licensed drug-interaction source and record it here, with its licence.
2. Implement rule-based checks first, with explainable alerts and source references.
3. Add automated tests for the database layer.
4. Later: experiment with a machine-learning model alongside the rules.

## Development note
The first prototype was built with an AI coding assistant. I am rebuilding it myself while learning each tool it uses.

## License
MIT (code).
