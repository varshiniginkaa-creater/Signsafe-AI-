import os
import fitz  # PyMuPDF
import streamlit as st
from filter import prefilter_clauses
from ai_engine import extract_text_from_image, analyze_flagged_clauses

st.set_page_config(page_title="SignSafe AI", page_icon="🛡️", layout="centered")

st.title("🛡️ SignSafe")
st.caption("Pre-Signature Contract, Offer-Letter & Rental Trap Analyzer")

# Load API key from Streamlit Secrets or user sidebar input
api_key = st.secrets.get("GEMINI_API_KEY", "") if hasattr(st, "secrets") else ""
if not api_key:
    api_key = st.sidebar.text_input("Enter Free Gemini API Key", type="password")

language = st.selectbox(
    "Explanation Language",
    ["Simple English", "Telugu", "Hindi", "Hungarian"]
)

input_mode = st.radio(
    "Choose Input Method",
    ["Upload PDF", "Camera Photo / Image", "Paste Text"],
    horizontal=True
)

extracted_text = ""

if input_mode == "Upload PDF":
    pdf_file = st.file_uploader("Upload Offer Letter or Rental Agreement (PDF)", type=["pdf"])
    if pdf_file:
        doc = fitz.open(stream=pdf_file.read(), filetype="pdf")
        extracted_text = "\n".join(page.get_text() for page in doc)

elif input_mode == "Camera Photo / Image":
    img_source = st.camera_input("Snap a photo of the printed page") or st.file_uploader(
        "Or upload a clear photo", type=["png", "jpg", "jpeg"]
    )
    if img_source and api_key:
        with st.spinner("Reading text from photo..."):
            extracted_text = extract_text_from_image(
                api_key, img_source.getvalue(), img_source.type or "image/jpeg"
            )
    elif img_source and not api_key:
        st.warning("Please enter your Gemini API key in the sidebar first.")

else:
    extracted_text = st.text_area("Paste contract or offer letter text here", height=180)

# Editable verification step to prevent OCR/photo errors
if extracted_text:
    verified_text = st.text_area(
        "Step 1: Verify Extracted Text (Edit if any word looks unclear)",
        value=extracted_text,
        height=160
    )

    if st.button("🔍 Scan for Hidden Traps", type="primary"):
        if not api_key:
            st.error("Please add your Gemini API key in the sidebar.")
        else:
            with st.spinner("Running Python rule pre-filter & AI legal awareness audit..."):
                filter_stats = prefilter_clauses(verified_text)
                audit = analyze_flagged_clauses(api_key, filter_stats["flagged_clauses"], language)

            st.divider()
            score = audit.get("fairness_score", 50)
            st.metric("Overall Fairness Score", f"{score} / 100")
            st.info(audit.get("overall_verdict", ""))

            st.caption(
                f"⚡ Efficiency: Scanned {filter_stats['total_clauses']} clauses locally; "
                f"filtered out {filter_stats['filtered_out_count']} standard boilerplate clauses before AI check."
            )

            for item in audit.get("clauses", []):
                risk = item.get("risk_level", "Caution")
                badge = "🔴" if risk == "High Risk" else ("🟡" if risk == "Caution" else "🟢")
                with st.expander(f"{badge} {risk}: {item.get('exact_quote', '')[:75]}...", expanded=(risk != "Standard")):
                    st.markdown(f"**Exact Quote:** *\"{item.get('exact_quote', '')}\"*")
                    st.markdown(f"**What This Means ({language}):** {item.get('simple_explanation', '')}")
                    st.markdown(f"**⚖️ Protective Law / Right:** `{item.get('protective_law', '')}`")
                    if item.get("polite_counter_message") and item["polite_counter_message"] != "No change needed":
                        st.markdown("**✉️ Polite Reply to HR / Landlord:**")
                        st.code(item["polite_counter_message"], language="text")

st.divider()
st.caption("⚠️ Educational & awareness tool only — not a substitute for professional legal advice.")
