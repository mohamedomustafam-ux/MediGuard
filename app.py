"""MediGuard: educational prototype for prescription-safety review.

Synthetic data only. Not intended for clinical use or prescribing decisions.
Run with:  streamlit run app.py
"""

import sqlite3

import streamlit as st

from database.database import (
    count_prescriptions,
    create_medication,
    create_patient,
    create_prescription_with_item,
    get_all_medications,
    get_all_patients,
    get_all_prescriptions,
    get_patient,
    get_patient_history,
    init_db,
)

st.set_page_config(page_title="MediGuard", page_icon="🩺", layout="wide")


@st.cache_resource
def setup_database():
    """Create the tables once per server run."""
    init_db()
    return True


setup_database()


def flash(message):
    """Keep a success message across the rerun that follows a save."""
    st.session_state["flash"] = message


def show_flash():
    message = st.session_state.pop("flash", None)
    if message:
        st.success(message)


def patient_label(patient):
    return f"{patient['patient_code']} (ID: {patient['id']})"


def medication_label(medication):
    name = medication["display_name"] or medication["generic_name"]
    return f"{name} (ID: {medication['id']})"


st.title("MediGuard")
st.caption("Prescription safety review: educational prototype")
st.info("Synthetic data only. Not intended for clinical use or prescribing decisions.")

page = st.sidebar.radio(
    "Navigation",
    [
        "Dashboard",
        "Patient Profile",
        "Medication Management",
        "Prescription Management",
        "Prescription Review",
    ],
)

show_flash()


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------

if page == "Dashboard":
    st.header("System Dashboard")

    patients = get_all_patients()

    col1, col2, col3 = st.columns(3)
    col1.metric("Demo Patients", len(patients))
    col2.metric("Prescriptions", count_prescriptions())
    col3.metric("Safety Alerts", "Not implemented")

    st.subheader("Recent Patients")
    if patients:
        st.dataframe(patients, hide_index=True)
    else:
        st.info("No demo patients registered yet.")


# ---------------------------------------------------------------------------
# Patient profile
# ---------------------------------------------------------------------------

elif page == "Patient Profile":
    st.header("Patient Management")
    st.subheader("Register a Demo Patient")

    with st.form("patient_form"):
        patient_code = st.text_input("Patient Code", placeholder="DEMO-001")
        age = st.number_input("Age", min_value=0, max_value=120, value=25)
        condition = st.text_input(
            "Fictional Medical Condition", placeholder="Example: Demo Condition A"
        )
        notes = st.text_area("Additional Synthetic Notes")
        submitted = st.form_submit_button("Save Patient")

        if submitted:
            if not patient_code.strip():
                st.error("Patient code is required.")
            else:
                try:
                    patient_id = create_patient(
                        patient_code.strip(), int(age), condition, notes
                    )
                    flash(f"Patient saved. Database ID: {patient_id}")
                    st.rerun()
                except sqlite3.IntegrityError:
                    st.error("This patient code already exists.")
                except sqlite3.Error as error:
                    st.error(f"Database error: {error}")

    st.divider()
    st.subheader("Retrieve Patient Profile")

    patients = get_all_patients()

    if patients:
        patient_options = {patient_label(p): p["id"] for p in patients}
        selected_patient = st.selectbox(
            "Select a patient", options=list(patient_options.keys())
        )

        if st.button("Load Patient Profile"):
            patient_id = patient_options[selected_patient]
            patient = get_patient(patient_id)
            history = get_patient_history(patient_id)

            if patient:
                col1, col2 = st.columns(2)
                col1.metric("Patient Code", patient["patient_code"])
                col2.metric("Age", patient["age"])

                st.subheader("Synthetic Medical History")
                if history:
                    for item in history:
                        st.write("**Condition:**", item["condition_name"])
                        st.write("**Notes:**", item["notes"] or "No notes")
                        st.divider()
                else:
                    st.info("No medical history recorded.")
    else:
        st.info("Register a demo patient first.")


# ---------------------------------------------------------------------------
# Medication management
# ---------------------------------------------------------------------------

elif page == "Medication Management":
    st.header("Medication Management")
    st.caption("Synthetic medication catalogue")

    with st.form("medication_form"):
        generic_name = st.text_input("Generic Name")
        display_name = st.text_input("Display Name")
        submitted = st.form_submit_button("Add Medication")

        if submitted:
            if not generic_name.strip() or not display_name.strip():
                st.error("Both fields are required.")
            else:
                try:
                    create_medication(
                        generic_name.strip(), display_name.strip(), "synthetic"
                    )
                    flash("Synthetic medication added.")
                    st.rerun()
                except sqlite3.IntegrityError:
                    st.warning("This medication already exists.")
                except sqlite3.Error as error:
                    st.error(f"Database error: {error}")

    st.divider()
    st.subheader("Medication Catalogue")

    medications = get_all_medications()
    if medications:
        for medication in medications:
            with st.container(border=True):
                st.write(f"**{medication['display_name']}**")
                st.caption(f"Generic name: {medication['generic_name']}")
                st.caption(f"Source: {medication['data_source']}")
    else:
        st.info("No medications registered yet.")


# ---------------------------------------------------------------------------
# Prescription management
# ---------------------------------------------------------------------------

elif page == "Prescription Management":
    st.header("Prescription Management")
    st.caption("Draft prescriptions use placeholder dose and frequency values.")

    patients = get_all_patients()
    medications = get_all_medications()

    if not patients:
        st.warning("Register a synthetic patient first.")
    elif not medications:
        st.warning("Add a synthetic medication first.")
    else:
        patient_options = {patient_label(p): p["id"] for p in patients}
        medication_options = {medication_label(m): m["id"] for m in medications}

        with st.form("prescription_form"):
            selected_patient = st.selectbox("Select Patient", list(patient_options))
            selected_medication = st.selectbox(
                "Select Medication", list(medication_options)
            )
            submitted = st.form_submit_button("Create Synthetic Prescription")

            if submitted:
                try:
                    prescription_id = create_prescription_with_item(
                        patient_options[selected_patient],
                        medication_options[selected_medication],
                    )
                    flash(f"Synthetic prescription #{prescription_id} created.")
                    st.rerun()
                except sqlite3.Error as error:
                    st.error(f"Database error: {error}")

    st.divider()
    st.subheader("Prescription Records")

    prescriptions = get_all_prescriptions()
    if prescriptions:
        for prescription in prescriptions:
            with st.container(border=True):
                st.write(f"**Prescription #{prescription['id']}**")
                st.write(f"Patient: {prescription['patient_code']}")
                st.write(f"Medication: {prescription['medication']}")
                st.write(f"Status: {prescription['status']}")
                st.caption(f"Created: {prescription['created_at']}")
    else:
        st.info("No prescriptions registered yet.")


# ---------------------------------------------------------------------------
# Prescription review (not implemented)
# ---------------------------------------------------------------------------

elif page == "Prescription Review":
    st.header("Prescription Review")
    st.warning("The review engine has not been implemented yet.")
    st.caption(
        "Planned: rule-based checks against a patient's history, with an explanation, "
        "a source reference and a human review step for every alert."
    )
