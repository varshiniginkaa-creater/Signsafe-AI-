import json
import fitz  # PyMuPDF
import streamlit as st
from filter import prefilter_clauses
from ai_engine import extract_text_from_image, analyze_flagged_clauses

st.set_page_config(page_title="SignSafe — Contract & Offer-Letter Shield", page_icon="🛡️", layout="wide")

# Custom CSS for a clean, modern startup look
st.markdown("""
<style>
    .hero-box {
        background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 60%, #0d9488 100%);
        padding: 2rem 2.2rem;
        border-radius: 16px;
        color: white;
        margin-bottom: 1.5rem;
    }
    .hero-title { font-size: 2.2rem; font-weight: 800; margin: 0; }
    .hero-sub { font-size: 1.05rem; opacity: 0.92; margin-top: 0.4rem; }
    .badge-pill {
        display: inline-block;
        background: rgba(255,255,255,0.16);
        padding: 4px 12px;
        border-radius: 999px;
        font-size: 0.82rem;
        margin-right: 8px;
        margin-top: 10px;
    }
    .stat-card {
        background: #f8fafc;
        border: 1px solid #e2e8f0;
        border-radius: 12px;
        padding: 1rem;
        text-align: center;
    }
</style>
""", unsafe_allow_html=True)

# Hero Banner
st.markdown("""
<div class="hero-box">
    <div class="hero-title">🛡️ SignSafe</div>
    <div class="hero-sub">Spot hidden bonds, deposit traps & unfair clauses before you sign anything.</div>
    <div>
        <span class="badge-pill">⚡ Hybrid Rule + AI Engine</span>
        <span class="badge-pill">📷 Camera & PDF Ready</span>
        <span class="badge-pill">⚖️ Indian Legal Awareness</span>
        <span class="badge-pill">🌍 4 Languages</span>
    </div>
</div>
""", unsafe_allow_html=True)

# Sidebar Settings
with st.sidebar:
    st.header("⚙️ Settings")
    api_key = st.secrets.get("GEMINI_API_KEY", "") if hasattr(st, "secrets") else ""
    if not api_key:
        api_key = st.text_input("Free Gemini API Key", type="password")
    else:
        st.success("✅ Cloud API Connected")

    language = st.selectbox(
        "Explanation Language",
        ["Simple English", "Telugu", "Hindi", "Hungarian"]
    )
    st.divider()
    st.markdown("**How SignSafe Works:**")
    st.caption("1. Extracts text from PDF or camera photo.\n2. Python regex pre-filter drops safe boilerplate (~60% fewer tokens).\n3. AI audits risky clauses, cites protective laws & drafts polite replies.")

# Navigation Tabs
tab_scan, tab_laws, tab_about = st.tabs(["🔍 Scan Document", "⚖️ Know Your Rights (Laws)", "📊 About & Architecture"])

SAMPLE_TRAP_CONTRACT = """OFFER OF EMPLOYMENT & SERVICE AGREEMENT
1. Compensation: The Employee shall receive a monthly stipend of INR 18,000 during the 6-month probation period.
2. Minimum Service Bond: The Employee agrees to serve the Company for a mandatory lock-in period of 24 months. If the Employee resigns before 24 months for any reason, the Employee must pay liquidated damages of INR 2,00,000 in full (non-pro-rata), and the Company reserves the right to withhold the relieving letter until payment.
3. Non-Compete: Upon termination or resignation, the Employee shall not join any competing IT or software organization anywhere in India for a period of 2 years.
4. Termination & Notice: The Company may terminate employment with 24 hours notice at its sole discretion without cause, whereas the Employee must serve a mandatory 90-day notice period.
5. Original Documents: The Employee must submit original 10th and Diploma/Degree certificates at the time of joining for safekeeping."""

with tab_scan:
    col_left, col_right = st.columns([1.15, 1], gap="large")

    with col_left:
        st.subheader("1. Provide Your Agreement")
        input_mode = st.radio(
            "Input source",
            ["Upload PDF", "Camera Photo / Image", "Paste Text", "Try Sample Trap Offer"],
            horizontal=True,
            label_visibility="collapsed"
        )

        extracted_text = ""

        if input_mode == "Upload PDF":
            pdf_file = st.file_uploader("Upload Offer Letter, PG Lease, or Agreement (PDF)", type=["pdf"])
            if pdf_file:
                doc = fitz.open(stream=pdf_file.read(), filetype="pdf")
                extracted_text = "\n".join(page.get_text() for page in doc)

        elif input_mode == "Camera Photo / Image":
            img_source = st.camera_input("Snap a clear photo of the printed page") or st.file_uploader(
                "Or choose an image from gallery", type=["png", "jpg", "jpeg"]
            )
            if img_source and api_key:
                with st.spinner("Reading text from photo..."):
                    extracted_text = extract_text_from_image(
                        api_key, img_source.getvalue(), img_source.type or "image/jpeg"
                    )
            elif img_source and not api_key:
                st.warning("Add your Gemini API key in the left sidebar first.")

        elif input_mode == "Try Sample Trap Offer":
            st.info("Loaded a realistic fresher offer letter containing a ₹2L bond, 2-year non-compete & certificate holding clause.")
            extracted_text = SAMPLE_TRAP_CONTRACT

        else:
            extracted_text = st.text_area("Paste the contract or offer letter paragraphs here", height=200)

        verified_text = ""
        if extracted_text:
            verified_text = st.text_area(
                "Verify Extracted Text (Edit if any word looks unclear)",
                value=extracted_text,
                height=180
            )
            scan_clicked = st.button("🛡️ Run SignSafe Risk Audit", type="primary", use_container_width=True)
        else:
            scan_clicked = False

    with col_right:
        st.subheader("2. Risk Audit & Legal Awareness")
        if scan_clicked and verified_text:
            if not api_key:
                st.error("Missing Gemini API key in sidebar.")
            else:
                with st.spinner("Filtering boilerplate & auditing clauses..."):
                    filter_stats = prefilter_clauses(verified_text)
                    audit = analyze_flagged_clauses(api_key, filter_stats["flagged_clauses"], language)

                score = audit.get("fairness_score", 50)
                clauses = audit.get("clauses", [])
                high_count = sum(1 for c in clauses if c.get("risk_level") == "High Risk")
                caution_count = sum(1 for c in clauses if c.get("risk_level") == "Caution")
                safe_count = sum(1 for c in clauses if c.get("risk_level") == "Standard")

                m1, m2, m3, m4 = st.columns(4)
                m1.metric("Fairness Score", f"{score}/100")
                m2.metric("🔴 High Risk", high_count)
                m3.metric("🟡 Caution", caution_count)
                m4.metric("🟢 Standard", safe_count)

                st.progress(max(0, min(100, int(score))) / 100)
                st.info(f"**Verdict:** {audit.get('overall_verdict', '')}")

                st.caption(
                    f"⚡ Pre-Filter Efficiency: Checked {filter_stats['total_clauses']} clauses locally; "
                    f"skipped {filter_stats['filtered_out_count']} safe boilerplate clauses."
                )

                report_lines = [
                    f"SIGNSAFE AUDIT REPORT — Fairness Score: {score}/100",
                    f"Verdict: {audit.get('overall_verdict', '')}\n"
                ]

                for item in clauses:
                    risk = item.get("risk_level", "Caution")
                    badge = "🔴" if risk == "High Risk" else ("🟡" if risk == "Caution" else "🟢")
                    with st.expander(f"{badge} {risk}: {item.get('exact_quote', '')[:65]}...", expanded=(risk != "Standard")):
                        st.markdown(f"**Exact Quote:** *\"{item.get('exact_quote', '')}\"*")
                        st.markdown(f"**Plain Meaning ({language}):** {item.get('simple_explanation', '')}")
                        st.markdown(f"**⚖️ Protective Law / Right:** `{item.get('protective_law', '')}`")
                        if item.get("polite_counter_message") and item["polite_counter_message"] != "No change needed":
                            st.markdown("**✉️ Polite Reply to HR / Landlord:**")
                            st.code(item["polite_counter_message"], language="text")

                    report_lines.append(
                        f"[{risk}] {item.get('exact_quote', '')}\n"
                        f"Meaning: {item.get('simple_explanation', '')}\n"
                        f"Law: {item.get('protective_law', '')}\n"
                    )

                st.download_button(
                    "📥 Download Audit Report (.txt)",
                    data="\n".join(report_lines),
                    file_name="SignSafe_Audit_Report.txt",
                    mime="text/plain"
                )
        else:
            st.markdown("""
            <div class="stat-card">
                <h4>👈 Select an input on the left to start</h4>
                <p style="color:#475569; font-size:0.92rem;">
                    Tip: Click <b>"Try Sample Trap Offer"</b> to test how SignSafe catches hidden bonds, non-compete clauses, and certificate-holding demands in seconds.
                </p>
            </div>
            """, unsafe_allow_html=True)

with tab_laws:
    st.subheader("⚖️ 5 Indian Laws & Rights Every Student & Fresher Should Know")
    st.write("Most young people sign unfair agreements simply because these protections are never taught in college:")
    st.info("**1. Indian Contract Act, 1872 — Section 74 (Inflated Bond Penalties):** Employers cannot demand arbitrary ₹2L+ fines; they can only claim reasonable compensation for proven actual training costs.")
    st.info("**2. Indian Contract Act, 1872 — Section 27 (Right to Work):** Post-employment non-compete clauses stopping you from joining another company after leaving are legally void in India.")
