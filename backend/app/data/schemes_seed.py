"""Seed data for the Government Schemes module.

DATA POLICY
- Every record points to an official portal that responded on VERIFIED_ON.
- `verified=True` records: every stated fact (benefits, eligibility, documents) was read from the
  official page cited in `verification_notes` on VERIFIED_ON. Nothing is paraphrased beyond it.
- `verified=False` records: the official portal exists, but TrustPK could not extract the details
  (JavaScript-only or login pages). They are stored as "Verification Pending" with no benefits or
  eligibility filled in, and appear in the admin review queue.
- No dates are seeded: none of the official pages published opening/closing/expiry dates.
- `review` entries create admin review items for known uncertainties.
"""

from datetime import date

VERIFIED_ON = date(2026, 11, 19)

_PSPA_CONTACT = "+92 42 99231758"
_PSPA_HOME = "https://pspa.punjab.gov.pk"
_BEEF_HOME = "https://beef.org.pk"


def _pspa(slug, name, category, short, description, benefits, criteria, rules, path, *, districts=None,
          documents=None, process=None, note_extra=""):
    return {
        "slug": slug, "name": name, "region": "Punjab", "districts": districts, "category": category,
        "department": "Punjab Social Protection Authority (PSPA)", "short_description": short,
        "description": description, "benefits": benefits, "eligibility_criteria": criteria,
        "eligibility_rules": rules, "required_documents": documents,
        "application_process": process or [
            "Check eligibility on the PSPA online eligibility portal (pep.pspa.gop.pk) or call the Social Protection Helpline 1221.",
            "Register through the 'Register' link on the official PSPA programme page or contact PSPA.",
        ],
        "official_url": f"{_PSPA_HOME}/{path}", "apply_url": "https://pep.pspa.gop.pk/", "helpline": f"1221 / {_PSPA_CONTACT}",
        "program_status": "Active", "application_status": "Unknown", "verified": True,
        "verification_notes": f"Facts read from {_PSPA_HOME}/{path} on {VERIFIED_ON:%d %b %Y}. "
                              f"The page does not publish application dates.{(' ' + note_extra) if note_extra else ''}",
    }


def _pending(slug, name, region, category, department, official_url, note, *, apply_url=None, helpline=None):
    return {
        "slug": slug, "name": name, "region": region, "districts": None, "category": category,
        "department": department,
        "short_description": f"Listed on the official {department} portal. Details are awaiting TrustPK verification.",
        "description": None, "benefits": None, "eligibility_criteria": None, "eligibility_rules": None,
        "required_documents": None, "application_process": None,
        "official_url": official_url, "apply_url": apply_url, "helpline": helpline,
        "program_status": "Verification Pending", "application_status": "Unknown", "verified": False,
        "verification_notes": note,
    }


def _beef(slug, name, path, note=None):
    return _pending(
        slug, name, "Balochistan", "Education & Scholarships",
        "Balochistan Education Endowment Fund (BEEF)", f"{_BEEF_HOME}/{path}/",
        note or f"Scheme listed on {_BEEF_HOME} on {VERIFIED_ON:%d %b %Y}; eligibility, benefits and deadlines were not published on the listing.",
        helpline=None,
    )


def _pbm(slug, name, short):
    record = _pending(
        slug, name, "Federal", "Social Protection", "Pakistan Bait-ul-Mal (PBM)", "https://pbm.gov.pk",
        f"Programme listed on pbm.gov.pk under 'PBM Beneficiaries Last 5 Years' on {VERIFIED_ON:%d %b %Y}. "
        "The listing gives a one-line description only; eligibility, benefits and current intake are not published.",
    )
    record["short_description"] = short
    return record


SCHEMES: list[dict] = [
    # ------------------------------------------------------------------ FEDERAL: BISP
    {
        "slug": "benazir-kafaalat",
        "name": "Benazir Kafaalat Programme",
        "region": "Federal", "districts": None, "category": "Social Protection",
        "department": "Benazir Income Support Programme (BISP)",
        "short_description": "BISP's core unconditional cash transfer for poor families, particularly women, selected through the NSER survey.",
        "description": "Benazir Kafaalat is the core programme of BISP. It began in 2008 as an unconditional cash transfer "
                       "to cushion poor families, particularly women, against economic shocks. Beneficiaries are selected "
                       "through a Proxy Means Test (PMT) score from the National Socio-Economic Registry (NSER) survey.",
        "benefits": [
            "Quarterly cash stipend per beneficiary. The official BISP Kafaalat page states Rs. 8,500 per quarter; confirm the current amount via 8171 or the helpline, as BISP revises it periodically.",
            "Payment after biometric verification through partner banks (HBL in Punjab, Sindh, Balochistan; Bank Alfalah in KP, GB, AJK).",
        ],
        "eligibility_criteria": [
            "Household surveyed in the National Socio-Economic Registry (NSER).",
            "PMT score of 32 or below (37 or below for families with a differently abled person).",
            "Transgender persons whose survey is completed are eligible to apply (CNIC must show gender as transgender).",
        ],
        "eligibility_rules": {"max_pmt_score": 32, "manual": ["NSER survey completed at a Benazir Registration Center (BISP tehsil office)."]},
        "required_documents": ["Original valid CNIC"],
        "application_process": [
            "Visit the Benazir Registration Center at your BISP tehsil office for the NSER survey.",
            "Check eligibility by sending your CNIC number to 8171 or on the 8171 web portal.",
            "Eligible beneficiaries collect payments after biometric verification.",
        ],
        "official_url": "https://www.bisp.gov.pk/Detail/YTgzNjkxM2YtN2ViMC00MjA5LWI0MDMtNzM4ZWJmMGVlNzc5",
        "apply_url": "https://8171.bisp.gov.pk/", "helpline": "0800-26477",
        "program_status": "Active", "application_status": "Rolling", "verified": True,
        "verification_notes": f"Read from the official BISP Kafaalat page on {VERIFIED_ON:%d %b %Y}.",
        "review": [{
            "kind": "data_conflict", "severity": "medium",
            "message": "The official BISP Kafaalat page states the stipend is Rs. 8,500/quarter, but news and aggregator sites report "
                       "higher 2026 amounts. Confirm the current amount from a BISP notification before changing it.",
        }],
    },
    {
        "slug": "benazir-taleemi-wazaif",
        "name": "Benazir Taleemi Wazaif",
        "region": "Federal", "districts": None, "category": "Education & Scholarships",
        "department": "Benazir Income Support Programme (BISP)",
        "short_description": "Conditional cash transfer for the school education of children of active Kafaalat beneficiaries.",
        "description": "A conditional cash transfer for the education of children of active BISP Kafaalat beneficiaries, "
                       "encouraging enrolment, attendance and retention up to higher secondary level.",
        "benefits": [
            "Primary (age 4–12): Rs. 1,500 per quarter for boys, Rs. 2,000 for girls.",
            "Secondary (age 8–18): Rs. 2,500 per quarter for boys, Rs. 3,000 for girls.",
            "Higher secondary (age 13–22): Rs. 3,500 per quarter for boys, Rs. 4,000 for girls.",
            "One-time Rs. 3,000 graduation bonus for girls completing primary education.",
        ],
        "eligibility_criteria": [
            "Child of an active BISP Kafaalat beneficiary.",
            "Child enrolled in school/college within the age band for their level.",
            "At least 70% attendance each quarter; three consecutive non-compliant quarters lead to suspension.",
        ],
        "eligibility_rules": {"requires_bisp_beneficiary": True,
                              "manual": ["Child aged 4–22 and enrolled in school or college.", "Minimum 70% quarterly attendance."]},
        "required_documents": [
            "Beneficiary mother's CNIC",
            "Child's B-Form / CRC issued by NADRA (verified through NADRA)",
            "School/college admission slip showing class and institution, verified by a teacher",
        ],
        "application_process": [
            "Get the child admitted to a school or college.",
            "Visit a Taleemi Wazaif enrolment camp or BISP field office with the documents.",
            "Payments begin from the second quarter after enrolment, subject to attendance compliance.",
        ],
        "official_url": "https://www.bisp.gov.pk/Detail/YzNlY2Q2ZGYtNjIwZS00MjNiLWFhMmEtZGM5NWNkMjZhMjQ3",
        "apply_url": None, "helpline": "0800-26477",
        "program_status": "Active", "application_status": "Rolling", "verified": True,
        "verification_notes": f"Read from the official BISP Taleemi Wazaif page on {VERIFIED_ON:%d %b %Y}.",
    },
    {
        "slug": "benazir-nashonuma",
        "name": "Benazir Nashonuma Programme",
        "region": "Federal", "districts": None, "category": "Health & Nutrition",
        "department": "Benazir Income Support Programme (BISP)",
        "short_description": "Nutrition support and conditional cash for pregnant/lactating Kafaalat women and their children under 2.",
        "description": "An integrated nutrition programme anchored in BISP covering the child's first 1,000 days. It provides "
                       "conditional cash transfers, specialised nutritious food, and maternal and child health services through "
                       "Facilitation Centers in rollout districts.",
        "benefits": [
            "Conditional cash transfers of up to Rs. 42,500 per beneficiary.",
            "Quarterly stipend: Rs. 3,500 for a pregnant woman, Rs. 3,500 for a boy under 2, Rs. 4,000 for a girl under 2.",
            "Specialised nutritious food and health check-ups.",
        ],
        "eligibility_criteria": [
            "Pregnant (any stage) or lactating woman aged 18–59 already enrolled in Kafaalat.",
            "Child under 2 of a Kafaalat beneficiary.",
            "Resident of a district where the programme has been rolled out.",
        ],
        "eligibility_rules": {"requires_bisp_beneficiary": True, "genders": ["female"], "min_age": 18, "max_age": 59,
                              "requires_pregnant_or_child_under_2": True,
                              "manual": ["Your district must be in the Nashonuma rollout list."]},
        "required_documents": [
            "Valid CNIC of the beneficiary",
            "Pregnancy screening from a registered health facility",
            "Family Registration Certificate (FRC) from NADRA for child registration",
            "Valid EPI immunization card",
        ],
        "application_process": [
            "Visit the nearest Nashonuma Facilitation Center with the documents.",
            "Follow health check-ups, nutritious food intake, immunization and growth monitoring to stay compliant.",
        ],
        "official_url": "https://www.bisp.gov.pk/Detail/YjAyMjI5ZDQtMTVkOC00YTNlLWE5NjctMjA1NTYwN2JhOTE3",
        "apply_url": None, "helpline": "0800-26477",
        "program_status": "Active", "application_status": "Rolling", "verified": True,
        "verification_notes": f"Read from the official BISP Nashonuma page on {VERIFIED_ON:%d %b %Y}.",
    },
    {
        "slug": "benazir-hunarmand",
        "name": "Benazir Hunarmand Programme",
        "region": "Federal", "districts": None, "category": "Skills & Employment",
        "department": "Benazir Income Support Programme (BISP)",
        "short_description": "Registration portal for members of BISP households; selected applicants join the Hunarmand programme.",
        "description": "BISP's Hunarmand registration portal. Applications are reviewed and only eligible individuals are selected.",
        "benefits": None,
        "eligibility_criteria": [
            "Registered in the BISP Dynamic Registry.",
            "Minimum education: Matric (10th grade).",
            "Age between 18 and 40 years.",
            "Only one person per family may register.",
        ],
        "eligibility_rules": {"requires_bisp_beneficiary": True, "min_education": "matric", "min_age": 18, "max_age": 40,
                              "manual": ["Only one person per family may register."]},
        "required_documents": ["Original valid CNIC", "Active mobile number"],
        "application_process": [
            "Register on the Benazir Hunarmand portal, or visit the nearest BISP tehsil office in person.",
            "Applications are reviewed and only eligible individuals are selected.",
        ],
        "official_url": "https://hunarmand.bisp.gov.pk/", "apply_url": "https://hunarmand.bisp.gov.pk/", "helpline": "0800-26477",
        "program_status": "Active", "application_status": "Unknown", "verified": True,
        "verification_notes": f"Read from hunarmand.bisp.gov.pk on {VERIFIED_ON:%d %b %Y}. The portal does not state "
                              "benefits or whether registration is currently open.",
    },
    {
        "slug": "benazir-nser-registration",
        "name": "Benazir National Socio-Economic Registry (NSER) Registration",
        "region": "Federal", "districts": None, "category": "Social Protection",
        "department": "Benazir Income Support Programme (BISP)",
        "short_description": "Household survey that assigns the PMT score used to qualify for BISP programmes.",
        "description": "The NSER is the household registry used by BISP to determine eligibility (PMT score) for Kafaalat and "
                       "linked programmes. Registration/updating is done at Benazir Registration Centers.",
        "benefits": ["Gateway to BISP programmes such as Kafaalat, Taleemi Wazaif and Nashonuma."],
        "eligibility_criteria": ["Any household may be surveyed; eligibility for programmes depends on the resulting PMT score."],
        "eligibility_rules": {"manual": ["Visit a Benazir Registration Center for the survey."]},
        "required_documents": ["Original valid CNIC"],
        "application_process": ["Find your nearest NSER registration center (BISP tehsil office) and complete the survey."],
        "official_url": "https://www.bisp.gov.pk/Detail/Y2M0MjU2MDctYzE3My00YTNkLWFlODctMWNmNDM0ODhjZGFj",
        "apply_url": None, "helpline": "0800-26477",
        "program_status": "Active", "application_status": "Rolling", "verified": True,
        "verification_notes": f"NSER programme and registration-centre references read from bisp.gov.pk on {VERIFIED_ON:%d %b %Y}.",
    },
    # ------------------------------------------------------------------ FEDERAL: HEC
    {
        "slug": "hec-need-based-scholarship",
        "name": "HEC Need Based Scholarship",
        "region": "Federal", "districts": None, "category": "Education & Scholarships",
        "department": "Higher Education Commission (HEC)",
        "short_description": "Scholarships for talented but financially deprived students at participating public universities.",
        "description": "The Government of Pakistan tasked HEC with facilitating needy and deserving students to provide "
                       "opportunities to talented but financially deprived students at participating public sector universities.",
        "benefits": None,
        "eligibility_criteria": [
            "Financially disadvantaged student.",
            "Enrolled at a participating public sector university/campus receiving an HEC recurring grant.",
        ],
        "eligibility_rules": {"requires_student": True,
                              "manual": ["Must study at a participating public sector university.", "Financial need assessed by the university/HEC."]},
        "required_documents": None,
        "application_process": ["See the 'How To Apply' section on the official HEC Need Based Scholarship page."],
        "official_url": "https://www.hec.gov.pk/english/scholarshipsgrants/NBS/Pages/default.aspx",
        "apply_url": None, "helpline": None,
        "program_status": "Active", "application_status": "Unknown", "verified": True,
        "verification_notes": f"Introduction read from hec.gov.pk on {VERIFIED_ON:%d %b %Y}. Income limit, benefits and deadlines "
                              "are on sub-pages that were not verified.",
    },
    # ------------------------------------------------------------------ FEDERAL: PMYP (pending)
    _pending("pm-youth-business-agriculture-loan", "Prime Minister's Youth Business & Agriculture Loan Scheme", "Federal",
             "Loans & Business", "Prime Minister's Youth Programme (PMYP)", "https://pmyp.gov.pk/bankloan/",
             f"Official page responded on {VERIFIED_ON:%d %b %Y} but renders via JavaScript; loan tiers, markup and age limits "
             "were not extracted. Verify from the portal before publishing details.",
             apply_url="https://pmyp.gov.pk/bankloan/"),
    _pending("pm-youth-skill-development", "Prime Minister's Youth Skill Development Programme", "Federal",
             "Skills & Employment", "Prime Minister's Youth Programme (PMYP)", "https://pmyp.gov.pk/skill",
             f"Official page responded on {VERIFIED_ON:%d %b %Y} but renders via JavaScript; course and eligibility details "
             "not extracted."),
    _pending("pm-laptop-scheme", "Prime Minister's Laptop Scheme", "Federal", "Education & Scholarships",
             "Prime Minister's Youth Programme (PMYP)", "https://pmyp.gov.pk/",
             f"Programme is part of PMYP. The dedicated laptop portal did not respond on {VERIFIED_ON:%d %b %Y}; current phase "
             "and eligibility unverified."),
    # ------------------------------------------------------------------ FEDERAL: Pakistan Bait-ul-Mal
    _pbm("pbm-medical-assistance", "PBM Medical Assistance", "Medical aid for deserving patients."),
    _pbm("pbm-education-stipend", "PBM Education Stipend", "Stipends for deserving students."),
    _pbm("pbm-shelter-home", "Pakistan Shelter Home (PBM)", "Temporary accommodation for people in need."),
    _pbm("pbm-psh-orphans", "PBM Care for Orphaned Children (PSH)", "Care for orphaned children without parental support."),
    _pbm("pbm-old-home", "PBM Old Home", "Care for elderly people in a family-like setting."),
    _pbm("pbm-cochlear-implant", "PBM Cochlear Implant Programme",
         "Hearing devices for poor children; applications are reviewed by a Medical Board."),
    _pbm("pbm-special-friends", "PBM Assistance for Persons with Disabilities",
         "Assistance and wheelchairs for persons with disabilities."),
    _pbm("pbm-thalassaemia", "PBM Thalassaemia Patients Assistance (PTC)", "Medical assistance for thalassaemia patients."),
    _pbm("pbm-child-labour-schools", "PBM Schools for Rehabilitation of Child Labour (SRCL)",
         "Free education for children engaged in labour."),
    _pbm("pbm-women-empowerment-centres", "PBM Women Empowerment Centres (WEC)",
         "Free skills training for girls, such as computer and sewing courses."),
    _pending("wwf-welfare-schemes", "Workers Welfare Fund Welfare Schemes", "Federal", "Social Protection",
             "Workers Welfare Fund (WWF)", "https://www.wwf.gov.pk/",
             f"Official site responded on {VERIFIED_ON:%d %b %Y}; individual schemes (scholarships, marriage/death grants) "
             "not yet verified."),
    # ------------------------------------------------------------------ PUNJAB: PSPA
    _pspa("pspa-zewar-e-taleem", "Zewar-e-Taleem Programme", "Education & Scholarships",
          "Rs. 1,000/month stipend for girls in grades 6–10 at government schools in low-literacy districts.",
          "A conditional cash transfer to girl students enrolled in public sector schools in low-literacy districts, "
          "to improve enrolment, retention and adolescent nutrition.",
          ["Rs. 1,000 per month, disbursed quarterly.", "Released on receipt of an 80% attendance report from the School Education Department."],
          ["Girl student in grade 6–10.", "Enrolled in a government school in a target district.", "Successful biometric verification."],
          {"genders": ["female"], "requires_student": True,
           "manual": ["Grade 6–10 in a government school.", "Minimum 80% attendance."]},
          "zewar-e-taleem-program",
          districts=["Bahawalnagar", "Bahawalpur", "Bhakkar", "Chiniot", "Dera Ghazi Khan", "Jhang", "Kasur", "Khanewal",
                     "Kot Addu", "Layyah", "Lodhran", "Muzaffargarh", "Okara", "Pakpattan", "Rajanpur", "Rahim Yar Khan", "Vehari"],
          process=["Students enrolled through the School Education Department's annual enrolment drive are registered automatically.",
                   "Complete biometric verification to receive payments."],
          note_extra="The page says 16 districts but lists 17; all 17 listed districts are included."),
    _pspa("pspa-humqadam", "Humqadam Programme", "Disability & Inclusion",
          "Rs. 2,000/month unconditional cash transfer for poor persons with disabilities.",
          "An unconditional cash transfer to improve the socio-economic wellbeing of poor persons with disabilities (PWDs) in Punjab.",
          ["Rs. 2,000 per month through branchless banking."],
          ["Person with disability holding a special CNIC/B-Form from NADRA.", "NSER PMT score of 30 or less."],
          {"requires_disability": True, "max_pmt_score": 30},
          "humqadam-program", documents=["Special CNIC / B-Form issued by NADRA"]),
    _pspa("pspa-aaghosh", "Aaghosh Programme", "Health & Nutrition",
          "Up to Rs. 38,000 in health and nutrition cash for mothers and infants in 13 Punjab districts.",
          "A Punjab Human Capital Investment Project component improving maternal and newborn health for poor and vulnerable "
          "households, run with the Health & Population Department.",
          ["Rs. 2,000 on registration at a BHU/RHC.", "Rs. 12,000 for four antenatal visits (Rs. 3,000 each).",
           "Rs. 10,000 for safe delivery at a government facility.", "Rs. 2,000 for newborn check-up within 15 days.",
           "Rs. 3,000 and Rs. 4,000 for first and second measles vaccinations.", "Rs. 5,000 when the child's CRC is entered in the EMR app."],
          ["Pregnant or lactating woman, or mother of a child under 2.", "Valid CNIC.", "Resident of a target district."],
          {"genders": ["female"], "requires_pregnant_or_child_under_2": True},
          "aaghosh-program",
          districts=["Bahawalpur", "Bahawalnagar", "Bhakkar", "Dera Ghazi Khan", "Taunsa", "Khushab", "Kot Addu", "Layyah",
                     "Lodhran", "Mianwali", "Muzaffargarh", "Rahim Yar Khan", "Rajanpur"],
          documents=["Valid CNIC", "Child's CRC (for final payment)"],
          process=["Register through a Lady Health Visitor (EMR app) at a BHU or RHC.",
                   "Complete check-ups, facility delivery and vaccinations to receive each payment."]),
    _pspa("pspa-sila-e-fun", "Sila-e-Fun Programme", "Social Protection",
          "Rs. 5,000/month pension for elderly, financially vulnerable artists, writers, poets and media workers.",
          "An unconditional cash transfer offering a dignified social pension to elderly and needy artists across all districts of Punjab.",
          ["Rs. 5,000 per month."],
          ["Above 50 years of age.", "Monthly income below Rs. 35,000.", "25 years' experience and notable contribution in the field."],
          {"min_age": 51, "max_monthly_income": 35000, "professions": ["artist", "writer", "poet", "media_worker"],
           "manual": ["25 years' experience and notable contribution in your field."]},
          "sila-e-fun-program"),
    _pspa("pspa-khud-mukhtar", "Khud Mukhtar Programme", "Skills & Employment",
          "Productive assets worth up to Rs. 150,000 plus training for young married BISP couples.",
          "Strengthens human capital and economic self-reliance by giving eligible poor families productive assets and "
          "Labor Market Readiness (LMR) training.",
          ["Productive assets worth up to Rs. 150,000.", "Labor Market Readiness training."],
          ["Married couple aged 18–35.", "Member of a BISP beneficiary household (NSER).", "Complete the LMR training package."],
          {"min_age": 18, "max_age": 35, "marital_statuses": ["married"], "requires_bisp_beneficiary": True,
           "manual": ["Complete the Labor Market Readiness training."]},
          "khudmukhtar-program"),
    _pspa("pspa-masawaat", "Masawaat Programme", "Disability & Inclusion",
          "Monthly cash support and interest-free loans for transgender persons in Punjab.",
          "Under PSPA's Transgender Persons Welfare Policy: unconditional cash transfers for elderly and differently abled "
          "transgender persons, plus interest-free business loans with PSIC.",
          ["Rs. 3,000/month for elderly transgender persons.", "Rs. 2,000/month for differently abled transgender persons.",
           "Interest-free loans up to Rs. 100,000 (with PSIC)."],
          ["Registered transgender person in Punjab."],
          {"genders": ["transgender"]},
          "masawaat-program"),
    _pspa("pspa-income-generation-pwds", "Income Generation Scheme for Persons with Disabilities", "Loans & Business",
          "Interest-free loans of Rs. 25,000–100,000 for persons with disabilities to start a small business.",
          "Interest-free loans for persons with disabilities in Punjab to establish small businesses, run with the "
          "Punjab Small Industries Corporation (PSIC).",
          ["Interest-free loans, typically Rs. 25,000 to Rs. 100,000."],
          ["Person with disability resident in Punjab."],
          {"requires_disability": True},
          "income-generation-pwds"),
    _pspa("pspa-nayee-zindagi", "Nayee Zindagi Programme", "Health & Nutrition",
          "Medical rehabilitation, skills and interest-free livelihood loans for acid-attack victims.",
          "Victims are financially aided and rehabilitated at government expense — skin grafting, skill-building and "
          "interest-free livelihood loans — with the Specialised Healthcare & Medical Education Department.",
          ["Treatment including skin grafting.", "Skill-building.", "Interest-free livelihood loans."],
          ["Eligibility criteria are not published on the official page."],
          {"manual": ["Eligibility is assessed by PSPA; contact PSPA."]},
          "nayee-zindagi-program"),
    _pspa("pspa-bunyad", "Bunyad Programme (Early Childhood Education)", "Education & Scholarships",
          "Early childhood care and education classrooms for children aged 3–5 in 13 target districts.",
          "Run under the Punjab Human Capital Investment Project with the School Education Department, expanding access "
          "to quality early childhood care and education, prioritising vulnerable households.",
          ["Access to ECCE classrooms."],
          ["Child aged 3–5 in a target district; priority to socioeconomically vulnerable households."],
          {"manual": ["Child aged 3–5 in one of the 13 target districts (district list not published on the page)."]},
          "bunyad-program"),
    _pending("pspa-ba-himmat-buzurg", "Ba-Himmat Buzurg Programme", "Punjab", "Social Protection",
             "Punjab Social Protection Authority (PSPA)", _PSPA_HOME,
             f"Named with a beneficiary count on {_PSPA_HOME} on {VERIFIED_ON:%d %b %Y}; no programme page or criteria published.",
             helpline="1221"),
    # ------------------------------------------------------------------ PUNJAB: other
    {
        "slug": "punjab-apni-chhat-apna-ghar",
        "name": "Apni Chhat Apna Ghar",
        "region": "Punjab", "districts": None, "category": "Housing",
        "department": "Government of the Punjab",
        "short_description": "Punjab government housing finance for building a house or an additional floor/room.",
        "description": "Housing programme of the Government of the Punjab. The portal accepts applications for constructing a "
                       "new house and, under 'Apni Chhat Mehfooz Chhat', for an additional floor or room.",
        "benefits": [
            "Financing for construction of a new house, or an additional floor/room.",
            "Early repayment rebate on outstanding principal: 20% if repaid in 1–3 years, 10% if repaid in 4–6 years.",
        ],
        "eligibility_criteria": ["See the 'Eligibility Criteria' page on the official portal."],
        "eligibility_rules": {"manual": ["Eligibility criteria are published on the portal's Eligibility Criteria page."]},
        "required_documents": None,
        "application_process": ["Apply online at acag.punjab.gov.pk (new house or additional floor/room).",
                                "Existing applicants log in to request instalment release or change loan category."],
        "official_url": "https://acag.punjab.gov.pk/", "apply_url": "https://acag.punjab.gov.pk/", "helpline": "0800-09100",
        "program_status": "Active", "application_status": "Unknown", "verified": True,
        "verification_notes": f"Read from acag.punjab.gov.pk on {VERIFIED_ON:%d %b %Y}. Loan amount, tenure and dates are "
                              "not on the landing page.",
    },
    _pending("punjab-asaan-karobar-finance", "CM Punjab Asaan Karobar Finance Scheme", "Punjab", "Loans & Business",
             "Government of the Punjab (PITB portal)", "https://akf.punjab.gov.pk/",
             f"Portal responded on {VERIFIED_ON:%d %b %Y} but renders via JavaScript; loan tiers and criteria not extracted.",
             apply_url="https://akf.punjab.gov.pk/"),
    _pending("punjab-asaan-karobar-card", "CM Punjab Asaan Karobar Card", "Punjab", "Loans & Business",
             "Government of the Punjab (PITB portal)", "https://akc.punjab.gov.pk/",
             f"Portal responded on {VERIFIED_ON:%d %b %Y} but renders via JavaScript; details not extracted.",
             apply_url="https://akc.punjab.gov.pk/"),
    _pending("punjab-kissan-card", "CM Punjab Kissan Card", "Punjab", "Agriculture & Livestock",
             "Agriculture Department, Government of the Punjab", "https://kissancard.punjab.gov.pk/",
             f"Portal responded on {VERIFIED_ON:%d %b %Y} with a login page only; benefits and criteria not published there."),
    _pending("punjab-sehat-sahulat", "Sehat Sahulat Programme Punjab", "Punjab", "Health & Nutrition",
             "Health Department, Government of the Punjab", "https://pshealthpunjab.gov.pk/",
             f"Official site responded on {VERIFIED_ON:%d %b %Y}; current coverage and eligibility not yet verified."),
    _pending("peef-scholarships", "Punjab Educational Endowment Fund (PEEF) Scholarships", "Punjab",
             "Education & Scholarships", "Punjab Educational Endowment Fund (PEEF)", "https://www.peef.org.pk/",
             f"Official site responded on {VERIFIED_ON:%d %b %Y} but its TLS certificate chain could not be verified by the "
             "checker; scholarship list not extracted."),
    # ------------------------------------------------------------------ SINDH
    {
        "slug": "sindh-benazir-hari-card",
        "name": "Benazir Hari Card",
        "region": "Sindh", "districts": None, "category": "Agriculture & Livestock",
        "department": "Agriculture Department, Government of Sindh",
        "short_description": "Sindh farmer card providing input subsidies, interest-free loans and a bank account.",
        "description": "An initiative of the Government of Sindh to empower small farmers across the province, aiming to "
                       "register 1.4 million farmers.",
        "benefits": ["Subsidies on seeds and fertilizers.", "Interest-free loans.", "Bank account and ATM card.",
                     "Biometric identification and beneficiary verification."],
        "eligibility_criteria": ["Farmer in Sindh (land-holding criteria are not published on the official page)."],
        "eligibility_rules": {"employment_statuses": ["farmer"],
                              "manual": ["Land-holding criteria are set by the Agriculture Department."]},
        "required_documents": None,
        "application_process": ["Register online on the BHC registration portal.",
                                "Or use the call center, the mobile app, or contact your District Officer (Agriculture)."],
        "official_url": "https://benazirharicard.gos.pk/",
        "apply_url": "https://cms.benazirharicard.gos.pk/farmers/registrations", "helpline": "0311-1646111",
        "program_status": "Active", "application_status": "Open", "verified": True,
        "verification_notes": f"Read from benazirharicard.gos.pk on {VERIFIED_ON:%d %b %Y}: the page states 'The registration "
                              "process is now live'. Note the page shows 'Updated On 28-6-2024'.",
        "review": [{
            "kind": "status_keyword", "severity": "medium",
            "message": "Registration is marked Open because the official page says it is live, but the page was last updated in "
                       "June 2024. Re-confirm the 2026-27 registration status.",
        }],
    },
    {
        "slug": "sindh-sphf-flood-housing",
        "name": "Sindh People's Housing for Flood Affectees (SPHF)",
        "region": "Sindh", "districts": None, "category": "Housing",
        "department": "Government of Sindh (SPHF public sector company)",
        "short_description": "Resilient housing reconstruction for families whose homes were damaged in the 2022 floods.",
        "description": "A public sector company set up by the Government of Sindh to 'build back better' through resilient "
                       "housing for people affected by the 2022 floods, which damaged about 2 million homes in Sindh.",
        "benefits": ["Support to rebuild flood-damaged homes as resilient housing."],
        "eligibility_criteria": ["Household whose home was damaged in the 2022 Sindh floods (as identified by SPHF)."],
        "eligibility_rules": {"manual": ["Beneficiaries are identified through SPHF damage assessment and revalidation."]},
        "required_documents": None,
        "application_process": ["Beneficiaries are identified through SPHF's damage assessment; use the SPHF Beneficiary Platform."],
        "official_url": "https://www.sphf.gos.pk/", "apply_url": None, "helpline": None,
        "program_status": "Active", "application_status": "Closed", "verified": True,
        "verification_notes": f"Read from sphf.gos.pk on {VERIFIED_ON:%d %b %Y}. There is no open application; beneficiaries "
                              "come from the flood damage assessment.",
    },
    # ------------------------------------------------------------------ KHYBER PAKHTUNKHWA
    {
        "slug": "kp-sehat-card-plus",
        "name": "Sehat Card Plus (Khyber Pakhtunkhwa)",
        "region": "Khyber Pakhtunkhwa", "districts": None, "category": "Health & Nutrition",
        "department": "Government of Khyber Pakhtunkhwa",
        "short_description": "Free inpatient treatment up to Rs. 1 million per family per year for KP families.",
        "description": "A micro-health insurance programme and flagship scheme of the Government of Khyber Pakhtunkhwa. "
                       "Treatment is available at a panel of public and private hospitals across Pakistan.",
        "benefits": ["Free treatment, with no out-of-pocket payment, up to Rs. 1 million per family per year."],
        "eligibility_criteria": ["Family of Khyber Pakhtunkhwa registered with NADRA and holding CNICs."],
        "eligibility_rules": {"manual": ["Family must be registered with NADRA as KP residents."]},
        "required_documents": ["CNIC"],
        "application_process": ["Send your CNIC number by SMS to 9780 to check eligibility.",
                                "Visit an empanelled hospital with your CNIC for treatment."],
        "official_url": "https://sehatcardplus.gov.pk/", "apply_url": None, "helpline": "SMS 9780",
        "program_status": "Active", "application_status": "Rolling", "verified": True,
        "verification_notes": f"Facts read on {VERIFIED_ON:%d %b %Y} from sehatsahulat.com.pk (operated by State Life Health & "
                              "Accident Insurance). sehatcardplus.gov.pk refused automated access (HTTP 403).",
        "review": [{
            "kind": "domain_not_official", "severity": "medium",
            "message": "Scheme facts came from sehatsahulat.com.pk, which is not a government domain. Confirm the content against "
                       "sehatcardplus.gov.pk or a KP Health Department notification.",
            "source_url": "https://sehatsahulat.com.pk/",
        }],
    },
    # ------------------------------------------------------------------ BALOCHISTAN: BEEF
    _beef("beef-out-of-province", "BEEF Out of Province Scholarships Scheme", "out-of-province-new",
          f"Announced as open on the BEEF home page on {VERIFIED_ON:%d %b %Y}. WARNING: the linked page "
          "/out-of-province-scholarships-scheme/ served gambling spam (likely compromised); do not link to it."),
    _beef("beef-partially-funded-within-balochistan", "BEEF Partially Funded Scholarship Schemes (within Balochistan)",
          "partially-funded-annual-scholarship-schemes-within-balochistan"),
    _beef("beef-cadet-excellence", "BEEF Cadet Excellence Program", "cep"),
    _beef("beef-dae", "BEEF Diploma of Associate Engineering (DAE) Program", "dae"),
    _beef("beef-lawyers-endowment", "BEEF Lawyers Endowment Funds", "lawyers-endowment-funds"),
    _beef("beef-associate-degree", "BEEF Associate Degree in Education (2 Years)",
          "associate-degree-program-2-years-ada-ads-ade-or-equivalent"),
    _beef("beef-peef-for-balochistan", "PEEF Scholarship for Balochistan", "peef-scholarship-for-balochistan"),
    _beef("beef-cm-phd-foreign", "Chief Minister Merit Foreign Scholarship for PhD (CMSPP)", "cmspp"),
    _beef("beef-sadiq-public-school", "Sadiq Public School Fully Funded Scholarship Program", "spsscholarship"),
    _beef("beef-sbb-matric-toppers", "Shaheed Benazir Bhutto Scholarships for District Matric Toppers of Balochistan",
          "shaheed-benazir-bhutto-fully-funded-scholarships-for-district-toppers-of-matric-students-of-balochistan"),
    _beef("beef-sbb-transgender", "Shaheed Benazir Bhutto Scholarships for Transgenders",
          "shaheed-benazir-bhutto-scholarships-for-transgenders"),
    _beef("beef-sbb-civil-martyrs", "Shaheed Benazir Bhutto Scholarships for Civil Martyrs of Balochistan",
          "shaheed-benazir-bhutto-fully-funded-scholarships-program-for-civil-martyrs-of-balochistan"),
    _beef("beef-hcm-martyrs-sps", "HCM Martyrs Memorial Fully Funded Scholarship Program (SPS)",
          "chief-ministers-martyrs-memorial-fully-funded-scholarship-program-sps"),
    _beef("beef-oxford-pakistan", "Oxford Pakistan Program (OPP) Scholarship", "opp"),
]

# BEEF Out of Province: do not send users to the compromised sub-page.
for _s in SCHEMES:
    if _s["slug"] == "beef-out-of-province":
        _s["review"] = [{
            "kind": "suspicious_content", "severity": "high",
            "message": "The BEEF page /out-of-province-scholarships-scheme/ served online-gambling content instead of scholarship "
                       "information. Users are linked to /out-of-province-new/ instead. Report the defacement to BEEF.",
            "source_url": "https://beef.org.pk/out-of-province-scholarships-scheme/",
        }]

# Sources the weekly agent scans for programmes TrustPK does not list yet (results go to admin review).
DISCOVERY_SOURCES = [
    {"name": "BISP", "url": "https://www.bisp.gov.pk/", "keywords": ["benazir", "programme", "program"]},
    {"name": "PSPA", "url": "https://pspa.punjab.gov.pk/", "keywords": ["program", "scheme"]},
    {"name": "BEEF", "url": "https://beef.org.pk/", "keywords": ["scholarship", "program"]},
    {"name": "HEC Scholarships", "url": "https://www.hec.gov.pk/english/scholarshipsgrants/Pages/default.aspx",
     "keywords": ["scholarship"]},
]
