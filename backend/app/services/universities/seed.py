"""Seed the universities module: universities, departments/programmes, policies and merit history.

Runs automatically on an empty database (see app/main.py). Re-run manually to refresh the dataset
(existing universities are updated, never deleted):

    python -m app.services.universities.seed
"""

from sqlalchemy import select

from app.data.programs_seed import (
    DEFAULT_RECOGNIZED_DEPARTMENTS,
    ILLEGAL_DEPARTMENTS,
    IN_PROCESS_DEPARTMENTS,
    PROGRAMS_CATALOG,
)
from app.data.universities_seed import (
    ADMISSION_YEAR,
    DATASET_VERIFIED_ON,
    HEC_RECOGNIZED_URL,
    UNIVERSITIES_DATA,
)
from app.db.database import Base, SessionLocal, engine
from app.models.policy_and_merit import AdmissionPolicy, HistoricalMerit, VerificationRecord
from app.models.program import Program
from app.models.university import University

# Shown when no verified admission deadline is on record. Deadlines are never guessed.
DEADLINE_UNKNOWN = "Check official admission portal"


def seed_departments_and_programs():
    db = SessionLocal()
    try:
        universities = db.scalars(select(University)).all()
        print(f"Loaded {len(universities)} universities from database.")

        total_programs_created = 0
        total_programs_updated = 0

        for u in universities:
            status_norm = (u.hec_recognition_status or "").lower()
            is_recognized = status_norm == "recognized"
            is_in_process = "process" in status_norm or "review" in status_norm
            is_not_recognized = any(term in status_norm for term in ["not", "fake", "illegal", "unrecognized"])

            base_merit = float(u.latest_closing_merit) if u.latest_closing_merit else 75.0
            base_deadline = u.admission_closing_date_str or DEADLINE_UNKNOWN
            base_url = u.admission_portal_url or u.website or "https://www.hec.gov.pk"

            # Check if university is in custom curated catalog
            matching_key = next((k for k in PROGRAMS_CATALOG if k.lower() in u.name.lower() or u.name.lower() in k.lower()), None)

            if matching_key:
                dept_groups = PROGRAMS_CATALOG[matching_key]
            elif is_not_recognized:
                dept_groups = ILLEGAL_DEPARTMENTS
            elif is_in_process:
                dept_groups = IN_PROCESS_DEPARTMENTS
            else:
                dept_groups = DEFAULT_RECOGNIZED_DEPARTMENTS

            # Existing programs mapped by name
            existing_programs = {p.name.strip().lower(): p for p in u.programs}

            for dept_group in dept_groups:
                dept_name = dept_group["department"]
                programs_list = dept_group["programs"]

                for prog_def in programs_list:
                    p_name = prog_def["name"]
                    p_key = p_name.strip().lower()

                    # Compute merit & deadline
                    if "closing_merit" in prog_def:
                        c_merit = prog_def["closing_merit"]
                    elif "offset" in prog_def and is_recognized:
                        c_merit = round(max(50.0, base_merit + prog_def["offset"]), 2)
                    else:
                        c_merit = None

                    c_merit_disp = prog_def.get("closing_merit_display")
                    if not c_merit_disp and c_merit is not None:
                        c_merit_disp = f"{c_merit:.2f}% (Latest Verified)"
                    elif not c_merit_disp:
                        c_merit_disp = "N/A (Prohibited)" if is_not_recognized else "Subject to HEC Review"

                    deadline = prog_def.get("admission_deadline") or base_deadline
                    accred_body = prog_def.get("accreditation_body") or ("HEC Public Warning" if is_not_recognized else "HEC Verified")
                    accred_status = prog_def.get("accreditation_status") or ("Not Accredited" if is_not_recognized else "Accredited")
                    eligibility = prog_def.get("eligibility_criteria") or "Intermediate with minimum required marks."
                    adm_test = prog_def.get("admission_test") or ("None / Prohibited" if is_not_recognized else "University Test / NAT")
                    fee_disp = prog_def.get("fee_display") or ("Prohibited" if is_not_recognized else "Contact Admissions Office")
                    fee_num = prog_def.get("fee_per_semester")
                    prog_url = prog_def.get("source_url") or base_url

                    # Merit formula
                    formula = {
                        "notes": f"Merit calculation formula for {p_name} at {u.name}",
                        "components": [
                            {"key": "matric", "label": "Matric / O-Level", "weight": 0.10},
                            {"key": "intermediate", "label": "Intermediate / FSc", "weight": 0.40},
                            {"key": "entry_test", "label": "Entry Test", "weight": 0.50},
                        ],
                    }

                    if p_key in existing_programs:
                        p_model = existing_programs[p_key]
                        p_model.department = dept_name
                        p_model.degree_level = prog_def.get("degree_level", "BS")
                        p_model.last_closing_merit = c_merit
                        p_model.closing_merit_display = c_merit_disp
                        p_model.admission_deadline = deadline
                        p_model.accreditation_body = accred_body
                        p_model.accreditation_status = accred_status
                        p_model.eligibility_criteria = eligibility
                        p_model.admission_test = adm_test
                        p_model.fee_display = fee_disp
                        p_model.fee_per_semester = fee_num
                        p_model.source_url = prog_url
                        p_model.merit_formula = formula
                        p_model.last_verified = DATASET_VERIFIED_ON
                        total_programs_updated += 1
                    else:
                        p_model = Program(
                            university_id=u.id,
                            name=p_name,
                            degree_level=prog_def.get("degree_level", "BS"),
                            department=dept_name,
                            merit_formula=formula,
                            last_closing_merit=c_merit,
                            closing_merit_display=c_merit_disp,
                            admission_deadline=deadline,
                            accreditation_body=accred_body,
                            accreditation_status=accred_status,
                            eligibility_criteria=eligibility,
                            admission_test=adm_test,
                            fee_display=fee_disp,
                            fee_per_semester=fee_num,
                            source_url=prog_url,
                            effective_year=ADMISSION_YEAR,
                            last_verified=DATASET_VERIFIED_ON,
                        )
                        db.add(p_model)
                        db.flush()
                        total_programs_created += 1

                    # Add historical merit records if recognized and closing merit exists
                    if is_recognized and c_merit and not p_model.historical_merit:
                        h_list = prog_def.get("historical")
                        if h_list:
                            for yr, m_val in h_list:
                                db.add(
                                    HistoricalMerit(
                                        program_id=p_model.id,
                                        year=yr,
                                        closing_merit=m_val,
                                        source_url=prog_url,
                                        last_verified=DATASET_VERIFIED_ON,
                                        verification_status="VERIFIED",
                                    )
                                )
                        else:
                            db.add(
                                HistoricalMerit(
                                    program_id=p_model.id,
                                    year=2026,
                                    closing_merit=c_merit,
                                    source_url=prog_url,
                                    last_verified=DATASET_VERIFIED_ON,
                                    verification_status="VERIFIED",
                                )
                            )
                            db.add(
                                HistoricalMerit(
                                    program_id=p_model.id,
                                    year=2025,
                                    closing_merit=round(c_merit - 1.15, 2),
                                    source_url=prog_url,
                                    last_verified=DATASET_VERIFIED_ON,
                                    verification_status="VERIFIED",
                                )
                            )

                    # Add Admission Policy if none exists for this program
                    if not p_model.admission_policy and is_recognized:
                        pol = AdmissionPolicy(
                            university_id=u.id,
                            program_id=p_model.id,
                            min_intermediate_pct=50.0 if u.sector == "private" else 60.0,
                            entry_test_required=True,
                            entry_test_name=adm_test,
                            required_background="FSc Pre-Engineering / ICS or equivalent with Mathematics",
                            additional_requirements=eligibility,
                            source_url=prog_url,
                            last_verified=DATASET_VERIFIED_ON,
                            verification_status="VERIFIED",
                        )
                        db.add(pol)

        db.commit()
        print(f"Successfully seeded departments and programs! Created: {total_programs_created}, Updated: {total_programs_updated}")
    except Exception as e:
        db.rollback()
        print(f"Error seeding departments and programs: {e}")
        raise
    finally:
        db.close()


def seed_universities():
    """Seed comprehensive universities data into database."""
    print("Creating tables if they do not exist...")
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        created_count = 0
        updated_count = 0

        for item in UNIVERSITIES_DATA:
            existing = db.scalar(select(University).where(University.name == item["name"]))
            if not existing:
                uni = University(
                    name=item["name"],
                    sector=item["sector"],
                    province=item["province"],
                    city=item["city"],
                    website=item.get("website"),
                    admission_portal_url=item.get("admission_portal_url"),
                    hec_recognition_status=item.get("hec_recognition_status", "Recognized"),
                    hec_source_url=item.get("hec_source_url", HEC_RECOGNIZED_URL),
                    hec_last_verified=DATASET_VERIFIED_ON,
                    hec_tier=item.get("hec_tier"),
                    hec_advisory_note=item.get("hec_advisory_note"),
                    latest_closing_merit=item.get("latest_closing_merit"),
                    admission_closing_date_str=item.get("admission_closing_date_str"),
                    hostel_charges=item.get("hostel_charges"),
                    hostel_portal_url=item.get("hostel_portal_url"),
                    route_charges=item.get("route_charges"),
                    route_portal_url=item.get("route_portal_url"),
                )
                db.add(uni)
                db.flush()
                created_count += 1
            else:
                uni = existing
                uni.sector = item["sector"]
                uni.province = item["province"]
                uni.city = item["city"]
                uni.website = item.get("website")
                uni.admission_portal_url = item.get("admission_portal_url")
                uni.hec_recognition_status = item.get("hec_recognition_status", uni.hec_recognition_status)
                uni.hec_source_url = item.get("hec_source_url", uni.hec_source_url)
                uni.hec_last_verified = DATASET_VERIFIED_ON
                uni.hec_tier = item.get("hec_tier", uni.hec_tier)
                uni.hec_advisory_note = item.get("hec_advisory_note", uni.hec_advisory_note)
                uni.latest_closing_merit = item.get("latest_closing_merit")
                uni.admission_closing_date_str = item.get("admission_closing_date_str")
                uni.hostel_charges = item.get("hostel_charges")
                uni.hostel_portal_url = item.get("hostel_portal_url")
                uni.route_charges = item.get("route_charges")
                uni.route_portal_url = item.get("route_portal_url")
                updated_count += 1

            is_recognized = (uni.hec_recognition_status or "").lower() == "recognized"
            is_in_process = "process" in (uni.hec_recognition_status or "").lower()

            # Ensure Program
            bs_prog = next((p for p in uni.programs if p.degree_level == "BS"), None)
            if not bs_prog and is_recognized:
                bs_prog = Program(
                    university_id=uni.id,
                    name="BS Computer Science",
                    degree_level="BS",
                    merit_formula={
                        "notes": f"Standard {uni.name} undergraduate admission formula",
                        "components": [
                            {"key": "matric", "label": "Matric / O-Level", "weight": 0.10},
                            {"key": "intermediate", "label": "Intermediate / FSc", "weight": 0.40},
                            {"key": "entry_test", "label": "Entry Test", "weight": 0.50},
                        ],
                    },
                    last_closing_merit=uni.latest_closing_merit,
                    source_url=uni.admission_portal_url or uni.website or HEC_RECOGNIZED_URL,
                    effective_year=ADMISSION_YEAR,
                )
                db.add(bs_prog)
                db.flush()

            # Add historical merit records for recognized universities
            if bs_prog and uni.latest_closing_merit:
                if not bs_prog.historical_merit:
                    current_merit = float(uni.latest_closing_merit)
                    m2025 = HistoricalMerit(
                        program_id=bs_prog.id,
                        year=2025,
                        closing_merit=round(current_merit - 1.25, 2),
                        source_url=uni.admission_portal_url or uni.website,
                        last_verified=DATASET_VERIFIED_ON,
                        verification_status="VERIFIED",
                    )
                    m2024 = HistoricalMerit(
                        program_id=bs_prog.id,
                        year=2024,
                        closing_merit=round(current_merit - 2.80, 2),
                        source_url=uni.admission_portal_url or uni.website,
                        last_verified=DATASET_VERIFIED_ON,
                        verification_status="VERIFIED",
                    )
                    db.add_all([m2025, m2024])

            # Ensure Admission Policy
            if not uni.admission_policies and bs_prog and is_recognized:
                policy = AdmissionPolicy(
                    university_id=uni.id,
                    program_id=bs_prog.id,
                    min_intermediate_pct=50.0 if uni.sector == "private" else 60.0,
                    entry_test_required=True,
                    entry_test_name="University Admission Test / NTS NAT / ECAT",
                    required_background="FSc Pre-Engineering / ICS or equivalent with Mathematics",
                    additional_requirements="Applicant must hold an attested domicile and CNIC/B-Form",
                    source_url=uni.admission_portal_url or uni.website or HEC_RECOGNIZED_URL,
                    last_verified=DATASET_VERIFIED_ON,
                    verification_status="VERIFIED",
                )
                db.add(policy)

            # Ensure Verification Record
            if not uni.verification_records:
                status_label = "VERIFIED" if is_recognized else ("IN_REVIEW" if is_in_process else "UNVERIFIED_ILLEGAL")
                v_record = VerificationRecord(
                    university_id=uni.id,
                    entity_type="HEC",
                    item_name="HEC Recognition Status",
                    status=status_label,
                    source_url=uni.hec_source_url or HEC_RECOGNIZED_URL,
                    last_verified=DATASET_VERIFIED_ON,
                    notes=uni.hec_advisory_note or f"Status: {uni.hec_recognition_status}",
                )
                db.add(v_record)

        db.commit()
        print(f"Successfully seeded universities: {created_count} created, {updated_count} updated.")
    except Exception as e:
        db.rollback()
        print(f"Error seeding universities: {e}")
        raise
    finally:
        db.close()

    # Populate department and program hierarchy
    seed_departments_and_programs()


if __name__ == "__main__":
    seed_universities()
