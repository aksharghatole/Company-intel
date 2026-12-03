import streamlit as st
import json
from exports import report_to_csv_bytes, report_to_excel_bytes
from intel import run

st.set_page_config(page_title="Company Intel", page_icon="🔎", layout="wide")
st.title("🔎 Company Intelligence Tool")
st.caption("Feed it a company name + website → tech stack, hiring signals, firmographics, and technographic signals (PLM/PDM/CAD/ERP).")

with st.sidebar:
    st.markdown("### Debug")
    st.write(f"Last scan: **{st.session_state.get('last_company', '—')}**")
    if st.button("🔄 Reset"):
        st.session_state.clear()
        st.rerun()

col1, col2 = st.columns(2)
with col1:
    company = st.text_input("Company name", "Siemens")
with col2:
    domain = st.text_input("Website domain", "siemens.com")

if st.button("Run Scan", type="primary"):
    with st.spinner("Scanning... this can take 30–60 seconds"):
        try:
            st.session_state["report"] = run(company, domain)
            st.session_state["last_company"] = company
            st.session_state["last_domain"] = domain
        except ValueError as exc:
            st.session_state.pop("report", None)
            st.error(str(exc))

report = st.session_state.get("report")

if report:
    st.subheader("🧱 Web Tech Stack")
    ts = report["tech_stack"]
    detected = ts.get("detected") or []
    if detected:
        st.write(", ".join(detected))
    else:
        st.write("None detected")
    if ts.get("error"):
        st.warning(f"Website scan failed: {ts['error']}")
    if ts.get("http_status"):
        st.caption(f"HTTP {ts['http_status']} · {ts.get('html_length', 0):,} chars · {ts.get('final_url','')}")

    st.subheader("📢 Hiring Signals")
    hs = report["hiring_signals"]
    st.metric("Remotive matching roles (sample)", hs["open_roles_found"])
    if hs.get("plm_cad_keywords_in_jobs"):
        st.success(f"PLM/CAD keywords in jobs: {', '.join(hs['plm_cad_keywords_in_jobs'])}")
    if hs.get("sample_roles"):
        for j in hs["sample_roles"]:
            st.markdown(f"- [{j['title']}]({j['url']})")
    elif hs.get("careers_page"):
        st.info(f"[Visit careers page →]({hs['careers_page']})")
    else:
        st.write("No matching jobs found on Remotive.")

    st.subheader("🔬 Technographic Signals")
    tg = report.get("technographics", {})
    st.caption(f"ATS detected: **{tg.get('ats_detected') or 'none'}** · Jobs scanned: **{tg.get('jobs_scanned', 0)}**")
    ats_identity = tg.get("ats_identity", "inferred")
    st.caption(f"Board identity: {ats_identity} · Coverage: {tg.get('ats_coverage', 'unknown')}")
    if tg.get("observed_at"):
        st.caption(f"ATS scan observed at (UTC): {tg['observed_at']}")
    if ats_identity == "inferred" and tg.get("ats_detected"):
        st.warning(
            "This ATS board was inferred from the company name or domain, not linked from its website. "
            "Review the employer identity before treating these job matches as company signals."
        )
    if tg.get("ats_source_url"):
        st.write("Board discovery source:", tg["ats_source_url"])
    if tg.get("ats_board_url"):
        st.write("Public careers board:", tg["ats_board_url"])
    access = tg.get("ats_access", "unknown")
    if access not in ("available", "unknown", "not found"):
        st.warning(f"ATS access: {access}. Review the careers board manually; results may be incomplete.")
    if tg.get("ats_total_reported") is not None:
        st.caption(f"Board-reported listings: {tg['ats_total_reported']} (not all scanned)")
    from_jobs = tg.get("from_jobs", {})
    if from_jobs:
        st.markdown("**From job postings (mentions, not confirmed installed software):**")
        st.caption("Verify the employer and the context of each mention; a website link is association evidence, not proof of ownership.")
        for category, vendors in from_jobs.items():
            with st.expander(f"📋 {category} — {len(vendors)} signal(s)"):
                for vendor, evidence in vendors.items():
                    st.markdown(f"**{vendor}**")
                    strength = tg.get("evidence_summary", {}).get(category, {}).get(vendor, {})
                    if strength:
                        st.caption(strength.get("strength", ""))
                    for e in evidence[:5]:
                        st.markdown(f"  - [{e['job_title']}]({e['url']})")
                        mention_context = e.get("mention_context", "ambiguous").replace("_", " ")
                        review = "yes" if e.get("mention_review_required", True) else "no"
                        st.caption(f"Context: {mention_context} · Manual review: {review}")
                        st.caption(f"Posted: {e.get('posted_at') or 'date not supplied'} · Observed (UTC): {tg.get('observed_at') or 'unknown'}")
                        if e.get("snippet"):
                            st.text(e["snippet"])
    else:
        if tg.get("review_needed_from_jobs"):
            st.info("No verified-board mentions are included in the primary signals; possible matches are listed below for review.")
        else:
            st.write("No matching mentions in the jobs successfully scanned." if tg.get("jobs_scanned") else "No job descriptions were scanned; this does not establish an absence of signals.")

    review_jobs = tg.get("review_needed_from_jobs", {})
    if review_jobs:
        st.markdown("**Unverified employer matches — review before use:**")
        st.caption("These postings came from an inferred ATS board and are quarantined until you confirm the employer association.")
        for category, vendors in review_jobs.items():
            with st.expander(f"🕵️ {category} — {len(vendors)} possible signal(s) to review"):
                for vendor, evidence in vendors.items():
                    st.markdown(f"**{vendor}**")
                    strength = tg.get("review_needed_evidence_summary", {}).get(category, {}).get(vendor, {})
                    if strength:
                        st.caption(strength.get("strength", ""))
                    for e in evidence[:5]:
                        st.markdown(f"  - [{e['job_title']}]({e['url']})")
                        mention_context = e.get("mention_context", "ambiguous").replace("_", " ")
                        st.caption(f"Context: {mention_context} · Manual review: yes")
                        st.caption(f"Posted: {e.get('posted_at') or 'date not supplied'} · Observed (UTC): {tg.get('observed_at') or 'unknown'}")
                        if e.get("snippet"):
                            st.text(e["snippet"])

    st.subheader("🏢 Firmographics")
    fg = report["firmographics"]
    st.write(f"Employees mentioned: **{fg.get('employees_mentioned', '—')}**")
    st.write(f"Revenue mentioned: **{fg.get('revenue_mentioned', '—')}**")
    if not fg.get("revenue_mentioned"):
        st.caption(
            f"[Search '{report['company']} revenue' on Google →]"
            f"(https://www.google.com/search?q={report['company'].replace(' ','+')}+annual+revenue)"
        )
    st.markdown(f"[LinkedIn]({fg['linkedin_search']}) · [Crunchbase]({fg['crunchbase_search']}) · [Google employees]({fg['google_employees_search']})")

    st.subheader("⚙️ PLM / PDM / CAD — Manual Search Links")
    st.caption("Backup links if the technographic scan above didn't find anything.")
    for vendor, url in report["plm_pdm_cad_search_links"].items():
        st.markdown(f"- [{vendor}]({url})")

    csv_name = f"{report['company'].replace(' ', '_')}_report.csv"
    st.download_button(
        "⬇️ Download CSV report",
        report_to_csv_bytes(report),
        file_name=csv_name,
        mime="text/csv",
    )
    st.download_button(
        "⬇️ Download Excel report",
        report_to_excel_bytes(report),
        file_name=f"{report['company'].replace(' ', '_')}_report.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    st.download_button(
        "⬇️ Download JSON report",
        json.dumps(report, indent=2, default=str),
        file_name=f"{report['company'].replace(' ', '_')}_report.json",
    )
