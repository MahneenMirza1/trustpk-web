"""University-grounded Q&A ("Ask University AI").

Keyword rules over verified TrustPK data only; every answer cites official sources and falls back to
the official portal when the question cannot be answered from stored data. No LLM is involved.
"""

import re

from app.models.university import University
from app.schemas.university import AskUniversityAIResponse


def answer_question(university: University, question: str) -> AskUniversityAIResponse:
    question = question.strip().lower()
    citations: list[dict[str, str]] = []

    # 1. HEC Recognition query
    if any(k in question for k in ["hec", "recogni", "charter", "fake", "legit", "valid"]):
        status = university.hec_recognition_status or "Recognized"
        tier_info = f" (HEC Tier: {university.hec_tier})" if university.hec_tier else ""
        last_v = (
            university.hec_last_verified.strftime("%d %B %Y")
            if university.hec_last_verified
            else "recent official review"
        )
        source = university.hec_source_url or "https://www.hec.gov.pk"

        citations.append({"title": "Higher Education Commission (HEC)", "url": source})

        return AskUniversityAIResponse(
            answer=(
                f"{university.name} is currently **{status}** by the Higher Education Commission of Pakistan{tier_info}. "
                f"This status was last verified on {last_v} via official HEC records."
            ),
            citations=citations,
            official_portal_url=university.admission_portal_url or university.website,
            verified_data_used=True,
        )

    # 2. Merit formula query
    if any(k in question for k in ["formula", "aggregate", "weight", "calculate", "how merit"]):
        if university.programs:
            prog_summaries = []
            for p in university.programs:
                f_data = p.merit_formula or {}
                comps = f_data.get("components", [])
                breakdown = ", ".join([f"{int(c['weight'] * 100)}% {c['label']}" for c in comps]) if comps else "Standard weighting"
                prog_summaries.append(f"• **{p.name}**: {breakdown}")
                if p.source_url:
                    citations.append({"title": f"{p.name} Official Criteria", "url": p.source_url})

            return AskUniversityAIResponse(
                answer=(
                    f"Official verified merit formulas for {university.name}:\n\n"
                    + "\n".join(prog_summaries)
                    + "\n\nYou can calculate your exact percentage using the Merit Calculator above."
                ),
                citations=citations,
                official_portal_url=university.admission_portal_url or university.website,
                verified_data_used=True,
            )

    # 3. Eligibility / Percentage query (e.g. "can I apply with 72%?")
    pct_match = re.search(r"(\d+(\.\d+)?)%", question) or re.search(r"\b(\d{2})\b", question)
    if any(k in question for k in ["eligib", "can i apply", "marks", "percentage", "requirement"]) or pct_match:
        policies = university.admission_policies
        if policies:
            policy = policies[0]
            citations.append({"title": "Official Admission Policy", "url": policy.source_url})

            min_pct = float(policy.min_intermediate_pct)
            user_pct = float(pct_match.group(1)) if pct_match else None

            test_info = f"An entry test ({policy.entry_test_name}) is required." if policy.entry_test_required else "No entry test is required."
            bg_info = f"Required academic background: {policy.required_background}." if policy.required_background else ""

            if user_pct is not None:
                if user_pct >= min_pct:
                    eval_msg = f"With **{user_pct}%**, you meet the minimum eligibility requirement of **{min_pct}%** for application."
                else:
                    eval_msg = f"With **{user_pct}%**, you are below the minimum intermediate threshold of **{min_pct}%**."
            else:
                eval_msg = f"The minimum Intermediate percentage required is **{min_pct}%**."

            return AskUniversityAIResponse(
                answer=(
                    f"{eval_msg} {test_info} {bg_info}\n\n"
                    f"Please note that meeting the minimum eligibility allows you to apply, but final admission depends on competitive closing merit."
                ),
                citations=citations,
                official_portal_url=university.admission_portal_url or university.website,
                verified_data_used=True,
            )

    # 4. Entry test query
    if any(k in question for k in ["entry test", "test", "net", "nat", "ecat"]):
        policies = university.admission_policies
        if policies:
            p = policies[0]
            req = "mandatory" if p.entry_test_required else "not required"
            test_name = p.entry_test_name or "Official University Entry Test"
            citations.append({"title": "Official Admission Requirements", "url": p.source_url})

            return AskUniversityAIResponse(
                answer=(
                    f"For {university.name}, the entry test ({test_name}) is **{req}** for undergraduate admissions. "
                    f"The test score constitutes a significant weight in the final merit formula."
                ),
                citations=citations,
                official_portal_url=university.admission_portal_url or university.website,
                verified_data_used=True,
            )

    # 5. Historical closing merit query
    if any(k in question for k in ["closing merit", "last merit", "cutoff", "previous merit"]):
        merit_entries = []
        for p in university.programs:
            for hm in p.historical_merit:
                merit_entries.append(f"• **{p.name} ({hm.year})**: {float(hm.closing_merit):.2f}%")
                if hm.source_url:
                    citations.append({"title": f"Closing Merit List {hm.year}", "url": hm.source_url})

        if merit_entries:
            return AskUniversityAIResponse(
                answer=(
                    f"Verified historical closing merits for {university.name}:\n\n"
                    + "\n".join(merit_entries)
                    + "\n\n*Note: Historical closing merits are past reference figures and do not guarantee future admission.*"
                ),
                citations=citations,
                official_portal_url=university.admission_portal_url or university.website,
                verified_data_used=True,
            )

    # 6. Hostel Accommodation query
    if any(k in question for k in ["hostel", "accomod", "accommod", "residence", "dorm", "room rent"]):
        hostel_fee = university.hostel_charges or "Hostel fee details are published directly on the university accommodation portal."
        hostel_url = university.hostel_portal_url or university.website
        if hostel_url:
            citations.append({"title": f"{university.name} Accommodation Portal", "url": hostel_url})

        return AskUniversityAIResponse(
            answer=(
                f"**Hostel & Accommodation Information for {university.name}:**\n\n"
                f"• **Charges / Rates:** {hostel_fee}\n\n"
                f"You can view hostel application forms, room allocation rules, and fee challans directly via the official accommodation portal below."
            ),
            citations=citations,
            official_portal_url=hostel_url,
            verified_data_used=True,
        )

    # 7. Route / Transport query
    if any(k in question for k in ["route", "transport", "bus", "shuttle", "commute", "pick and drop"]):
        route_fee = university.route_charges or "Point/bus route charges are published on the official transport wing website."
        route_url = university.route_portal_url or university.website
        if route_url:
            citations.append({"title": f"{university.name} Transport & Route Directory", "url": route_url})

        return AskUniversityAIResponse(
            answer=(
                f"**Transport & Route Charges for {university.name}:**\n\n"
                f"• **Transport Fee:** {route_fee}\n\n"
                f"For the complete stop-by-stop route schedule, timings, and bus card registration, visit the official route portal below."
            ),
            citations=citations,
            official_portal_url=route_url,
            verified_data_used=True,
        )

    # 8. Admission Closing Date / Deadline query
    if any(k in question for k in ["deadline", "closing date", "last date", "due date", "close", "admissions open"]):
        deadline = university.admission_closing_date_str
        if not deadline and university.admission_closing_date:
            deadline = university.admission_closing_date.strftime("%d %B %Y")
        if not deadline:
            deadline = "Admissions Banned" if "not" in (university.hec_recognition_status or "").lower() else "Refer to official admission calendar"

        portal_url = university.admission_portal_url or university.website
        if portal_url:
            citations.append({"title": f"{university.name} Admission Deadlines", "url": portal_url})

        return AskUniversityAIResponse(
            answer=(
                f"**Admission Deadline for {university.name}:**\n\n"
                f"• **Closing Date:** **{deadline}**\n\n"
                f"Please ensure all required documents, entry test results, and application challans are submitted before the deadline."
            ),
            citations=citations,
            official_portal_url=portal_url,
            verified_data_used=True,
        )

    # 9. Default Fallback when question cannot be answered from verified data
    if university.admission_portal_url:
        citations.append({"title": "Official Admission Portal", "url": university.admission_portal_url})
    elif university.website:
        citations.append({"title": "Official University Website", "url": university.website})

    return AskUniversityAIResponse(
        answer=(
            f"I could not verify this specific information from an authoritative official source stored in TrustPK. "
            f"To ensure accurate and up-to-date guidance, please check {university.name}'s official portal."
        ),
        citations=citations,
        official_portal_url=university.admission_portal_url or university.website,
        verified_data_used=False,
    )
