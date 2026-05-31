import json
import os
from typing import Any, Optional

import requests
import streamlit as st
from dotenv import load_dotenv


load_dotenv()

BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")
DISCLAIMER = "Synthetic demo only. Not for clinical use."
PRODUCT_NAME = "Clinical Intelligence Agent"
PRODUCT_SUBTITLE = (
    "AI-powered clinical data abstraction and summarization from FHIR-based electronic health records."
)


st.set_page_config(page_title=PRODUCT_NAME, layout="wide")


def inject_styles() -> None:
    st.markdown(
        """
        <style>
        :root {
            --navy: #06233f;
            --navy-2: #0b3558;
            --teal: #0f8f8c;
            --cyan: #14b8c4;
            --slate: #334155;
            --muted: #64748b;
            --line: #dbe5ef;
            --soft: #f7fafc;
            --soft-blue: #eef8fb;
            --amber: #b45309;
            --green: #047857;
            --red: #b91c1c;
        }
        .block-container {
            padding-top: 1.1rem;
            padding-bottom: 3rem;
            max-width: 1500px;
        }
        section[data-testid="stSidebar"] {
            background: linear-gradient(180deg, #06233f 0%, #082f4f 58%, #061b31 100%);
        }
        section[data-testid="stSidebar"] * {
            color: #f8fafc;
        }
        section[data-testid="stSidebar"] [data-testid="stSelectbox"] label,
        section[data-testid="stSidebar"] [data-testid="stRadio"] label {
            color: #d8e8f6;
            font-weight: 650;
        }
        section[data-testid="stSidebar"] div[role="radiogroup"] label {
            border-radius: 8px;
            padding: 0.28rem 0.38rem;
        }
        .hero {
            border: 1px solid #d9e7f2;
            background:
                linear-gradient(135deg, rgba(6,35,63,0.98), rgba(11,76,105,0.95)),
                radial-gradient(circle at 85% 15%, rgba(20,184,196,0.30), transparent 30%);
            color: white;
            padding: 30px 34px;
            border-radius: 8px;
            margin-bottom: 18px;
        }
        .hero h1 {
            margin: 0 0 10px 0;
            font-size: 2.35rem;
            line-height: 1.05;
            letter-spacing: 0;
        }
        .hero p {
            color: #d9edf7;
            font-size: 1.02rem;
            max-width: 760px;
            margin: 0;
        }
        .demo-note {
            display: inline-flex;
            margin-top: 18px;
            color: #fef3c7;
            border: 1px solid rgba(252, 211, 77, 0.45);
            background: rgba(180, 83, 9, 0.22);
            padding: 8px 11px;
            border-radius: 6px;
            font-size: 0.86rem;
        }
        .workflow {
            display: grid;
            grid-template-columns: repeat(6, minmax(120px, 1fr));
            gap: 10px;
            margin: 14px 0 18px 0;
        }
        .workflow-card {
            position: relative;
            min-height: 108px;
            padding: 15px;
            border: 1px solid #d9e7f2;
            border-radius: 8px;
            background: white;
            box-shadow: 0 8px 22px rgba(15, 23, 42, 0.04);
        }
        .workflow-card:after {
            content: "";
            position: absolute;
            right: -10px;
            top: 50%;
            width: 10px;
            height: 2px;
            background: #0f8f8c;
        }
        .workflow-card:last-child:after {
            display: none;
        }
        .step-number {
            width: 28px;
            height: 28px;
            border-radius: 50%;
            background: linear-gradient(135deg, #0f8f8c, #14b8c4);
            color: white;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            font-weight: 800;
            margin-bottom: 10px;
        }
        .workflow-title {
            color: #082f4f;
            font-weight: 800;
            line-height: 1.2;
            font-size: 0.9rem;
        }
        .workflow-status {
            color: #047857;
            font-size: 0.8rem;
            margin-top: 7px;
            font-weight: 700;
        }
        .metric-grid {
            display: grid;
            grid-template-columns: repeat(6, minmax(120px, 1fr));
            gap: 12px;
            margin: 12px 0 20px 0;
        }
        .metric-card {
            border: 1px solid #dbe5ef;
            background: white;
            border-radius: 8px;
            padding: 17px 16px;
            box-shadow: 0 8px 24px rgba(15, 23, 42, 0.045);
        }
        .metric-label {
            color: #476173;
            font-size: 0.76rem;
            font-weight: 800;
            text-transform: uppercase;
            letter-spacing: 0;
        }
        .metric-value {
            color: #06233f;
            font-size: 1.65rem;
            line-height: 1.1;
            margin-top: 8px;
            font-weight: 850;
        }
        .metric-subtext {
            color: #64748b;
            font-size: 0.82rem;
            margin-top: 3px;
        }
        .panel {
            border: 1px solid #dbe5ef;
            background: white;
            border-radius: 8px;
            padding: 19px;
            box-shadow: 0 10px 28px rgba(15, 23, 42, 0.045);
            margin-bottom: 14px;
        }
        .panel h3 {
            margin-top: 0;
            color: #082f4f;
            font-size: 1.08rem;
        }
        .subtle {
            color: #64748b;
            font-size: 0.92rem;
        }
        .report-section {
            border-left: 4px solid #0f8f8c;
            background: #f8fbfd;
            padding: 15px 17px;
            border-radius: 0 8px 8px 0;
            margin-bottom: 13px;
        }
        .report-section h4 {
            margin: 0 0 7px 0;
            color: #082f4f;
        }
        .risk-high {
            color: #b91c1c;
            font-weight: 800;
        }
        .risk-mod {
            color: #b45309;
            font-weight: 800;
        }
        .risk-low {
            color: #047857;
            font-weight: 800;
        }
        .citation {
            border: 1px solid #dbe5ef;
            background: #f8fafc;
            padding: 10px 12px;
            border-radius: 8px;
            margin-top: 8px;
            color: #334155;
            font-size: 0.9rem;
        }
        .architecture {
            display: grid;
            grid-template-columns: repeat(5, minmax(130px, 1fr));
            gap: 12px;
            align-items: stretch;
        }
        .arch-card {
            border: 1px solid #dbe5ef;
            background: #ffffff;
            border-radius: 8px;
            padding: 16px;
            min-height: 118px;
        }
        .arch-title {
            color: #082f4f;
            font-weight: 850;
            margin-bottom: 8px;
        }
        .arch-copy {
            color: #64748b;
            font-size: 0.9rem;
        }
        .small-label {
            color: #476173;
            font-size: 0.78rem;
            font-weight: 800;
            text-transform: uppercase;
            letter-spacing: 0;
        }
        div[data-testid="stDataFrame"] {
            border: 1px solid #dbe5ef;
            border-radius: 8px;
        }
        @media (max-width: 1100px) {
            .workflow, .metric-grid, .architecture {
                grid-template-columns: repeat(2, minmax(120px, 1fr));
            }
            .workflow-card:after {
                display: none;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def api_get(path: str) -> Any:
    response = requests.get(f"{BACKEND_URL}{path}", timeout=30)
    response.raise_for_status()
    return response.json()


def api_post(path: str, payload: dict[str, Any], timeout: int = 120) -> Any:
    response = requests.post(f"{BACKEND_URL}{path}", json=payload, timeout=timeout)
    response.raise_for_status()
    return response.json()


def load_patients() -> list[dict[str, Any]]:
    try:
        return api_get("/patients")
    except requests.RequestException:
        return []


def current_result() -> Optional[dict[str, Any]]:
    return st.session_state.get("result")


def run_extraction(patient_id: str) -> None:
    with st.spinner("Creating clinical intelligence profile..."):
        result = api_post("/extract", {"patient_id": patient_id})
        st.session_state["result"] = result
        st.session_state["chat_messages"] = []


def html_card(title: str, body: str, subtext: str = "") -> None:
    st.markdown(
        f"""
        <div class="panel">
            <h3>{title}</h3>
            <div>{body}</div>
            {f'<div class="subtle">{subtext}</div>' if subtext else ''}
        </div>
        """,
        unsafe_allow_html=True,
    )


def workflow_ribbon() -> None:
    steps = [
        ("1", "Patient Data Source", "Synthetic FHIR bundle selected"),
        ("2", "FHIR Data Extraction", "Resources parsed"),
        ("3", "Clinical Data Normalization", "Clinical text created"),
        ("4", "AI Clinical Intelligence Engine", "Extraction generated"),
        ("5", "Structured Clinical Summary", "Report assembled"),
        ("6", "Clinician Insights & Q&A", "Copilot ready"),
    ]
    markup = "<div class='workflow'>"
    for number, title, status in steps:
        markup += (
            "<div class='workflow-card'>"
            f"<div class='step-number'>{number}</div>"
            f"<div class='workflow-title'>{title}</div>"
            f"<div class='workflow-status'>{status}</div>"
            "</div>"
        )
    markup += "</div>"
    st.markdown(markup, unsafe_allow_html=True)


def metric_grid(result: Optional[dict[str, Any]]) -> None:
    if not result:
        values = [
            ("FHIR Resources Parsed", "0", "Awaiting patient selection"),
            ("Active Diagnoses", "0", "No profile generated"),
            ("Medications", "0", "No profile generated"),
            ("Abnormal Labs", "0", "No profile generated"),
            ("Biomarkers Identified", "0", "No profile generated"),
            ("AI Confidence Score", "--", "Awaiting extraction"),
        ]
    else:
        extraction = result["extraction"]
        confidence = confidence_score(extraction)
        values = [
            ("FHIR Resources Parsed", str(len(result["resources_used"])), "R4 resource categories"),
            ("Active Diagnoses", str(len(extraction["active_diagnoses"])), "Condition resources"),
            ("Medications", str(len(extraction["medications"])), "MedicationRequest"),
            ("Abnormal Labs", str(len(extraction["abnormal_labs"])), "Observation flags"),
            ("Biomarkers Identified", str(len(extraction["biomarker_molecular_findings"])), "Molecular results"),
            ("AI Confidence Score", f"{confidence}%", "Completeness heuristic"),
        ]

    markup = "<div class='metric-grid'>"
    for label, value, subtext in values:
        markup += (
            "<div class='metric-card'>"
            f"<div class='metric-label'>{label}</div>"
            f"<div class='metric-value'>{value}</div>"
            f"<div class='metric-subtext'>{subtext}</div>"
            "</div>"
        )
    markup += "</div>"
    st.markdown(markup, unsafe_allow_html=True)


def confidence_score(extraction: dict[str, Any]) -> int:
    components = [
        bool(extraction.get("patient_demographics")),
        bool(extraction.get("active_diagnoses")),
        bool(extraction.get("medications")),
        bool(extraction.get("abnormal_labs")),
        bool(extraction.get("biomarker_molecular_findings")),
        bool(extraction.get("diagnostic_reports")),
        bool(extraction.get("clinical_trial_eligibility_flags", {}).get("rationale")),
    ]
    return int(74 + (sum(components) / len(components)) * 20)


def data_table(rows: list[dict[str, Any]], empty: str) -> None:
    if rows:
        st.dataframe(rows, use_container_width=True, hide_index=True)
    else:
        st.info(empty)


def patient_snapshot(result: dict[str, Any]) -> None:
    extraction = result["extraction"]
    demographics = extraction["patient_demographics"]
    left, right = st.columns([1, 1])
    with left:
        html_card(
            "Patient Snapshot",
            (
                f"<div><span class='small-label'>Name</span><br>{demographics.get('name') or 'Unknown'}</div>"
                f"<br><div><span class='small-label'>Age / Sex</span><br>{demographics.get('age') or 'Unknown'} / {demographics.get('sex') or 'Unknown'}</div>"
                f"<br><div><span class='small-label'>Synthetic MRN</span><br>{demographics.get('mrn') or 'Not available'}</div>"
            ),
            "Record assembled from synthetic FHIR R4 oncology data.",
        )
    with right:
        html_card(
            "AI Generated Summary",
            result["clinician_summary"],
            "Clinician-facing abstraction generated from the selected record.",
        )


def overview_page(result: Optional[dict[str, Any]]) -> None:
    st.markdown(
        f"""
        <div class="hero">
            <h1>{PRODUCT_NAME}</h1>
            <p>Transforms FHIR-based EHR data into actionable clinical intelligence using large language models.</p>
            <div class="demo-note">{DISCLAIMER}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    workflow_ribbon()
    metric_grid(result)

    if not result:
        st.info("Choose a synthetic patient and generate a clinical intelligence profile.")
        return

    patient_snapshot(result)
    extraction = result["extraction"]
    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown("### Diagnoses")
        data_table(extraction["active_diagnoses"], "No diagnoses extracted.")
    with col2:
        st.markdown("### Biomarkers")
        data_table(extraction["biomarker_molecular_findings"], "No biomarkers extracted.")
    with col3:
        st.markdown("### Clinical Risks")
        risks = risk_rows(extraction)
        data_table(risks, "No clinical risks identified.")


def patient_overview_page(result: Optional[dict[str, Any]]) -> None:
    st.header("Patient Overview")
    st.caption("Clinician dashboard view of the selected synthetic oncology record.")
    if not result:
        st.info("Generate a profile to view patient overview.")
        return

    extraction = result["extraction"]
    patient_snapshot(result)
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Diagnoses")
        data_table(extraction["active_diagnoses"], "No diagnoses extracted.")
        st.subheader("Current Medications")
        data_table(extraction["medications"], "No medications extracted.")
        st.subheader("Allergies")
        data_table(extraction["allergies"], "No allergies extracted.")
    with c2:
        st.subheader("Abnormal Labs")
        data_table(extraction["abnormal_labs"], "No abnormal labs extracted.")
        st.subheader("Biomarkers")
        data_table(extraction["biomarker_molecular_findings"], "No biomarkers extracted.")
        st.subheader("Clinical Risks")
        data_table(risk_rows(extraction), "No risk flags extracted.")


def clinical_summary_page(result: Optional[dict[str, Any]]) -> None:
    st.header("AI Clinical Summary")
    st.caption("Professional clinical abstraction report generated from the selected record.")
    if not result:
        st.info("Generate a profile to view the AI clinical summary.")
        return

    extraction = result["extraction"]
    sections = build_report_sections(result)
    for title, body in sections:
        st.markdown(
            f"""
            <div class="report-section">
                <h4>{title}</h4>
                <div>{body}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    download_col1, download_col2 = st.columns([1, 1])
    with download_col1:
        st.download_button(
            "Download Clinical Summary",
            data=report_markdown(sections),
            file_name=f"{result['patient_id']}_clinical_summary.md",
            mime="text/markdown",
            use_container_width=True,
        )
    with download_col2:
        st.download_button(
            "Download Structured JSON",
            data=json.dumps(extraction, indent=2),
            file_name=f"{result['patient_id']}_structured_intelligence.json",
            mime="application/json",
            use_container_width=True,
        )


def how_ai_works_page(result: Optional[dict[str, Any]]) -> None:
    st.header("How the AI Works")
    st.caption("Data lineage and explainability for technical reviewers.")
    workflow_ribbon()
    st.markdown(
        """
        <div class="architecture">
          <div class="arch-card"><div class="arch-title">Raw FHIR JSON</div><div class="arch-copy">Synthetic Patient, Condition, Observation, MedicationRequest, AllergyIntolerance, DiagnosticReport and DocumentReference resources.</div></div>
          <div class="arch-card"><div class="arch-title">Parsed Data</div><div class="arch-copy">FHIR fields are converted into consistent demographics, diagnoses, labs, medications, biomarkers and notes.</div></div>
          <div class="arch-card"><div class="arch-title">Normalized Text</div><div class="arch-copy">Clinical context is assembled into a readable abstraction prompt.</div></div>
          <div class="arch-card"><div class="arch-title">AI Extraction</div><div class="arch-copy">OpenAI structured output maps the record to Pydantic clinical intelligence models.</div></div>
          <div class="arch-card"><div class="arch-title">Final Output</div><div class="arch-copy">The dashboard presents clinician summary, structured JSON, flags and Q&A.</div></div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if not result:
        st.info("Generate a profile to inspect lineage artifacts.")
        return

    with st.expander("Raw FHIR JSON", expanded=False):
        st.json(result["raw_fhir"])
    with st.expander("Parsed Data", expanded=False):
        st.json(result["parsed_data"])
    with st.expander("Normalized Clinical Text", expanded=True):
        st.text(result["normalized_text"])
    with st.expander("AI Extraction", expanded=False):
        st.json(result["extraction"])
    with st.expander("Final Structured Output", expanded=False):
        st.json(
            {
                "patient_id": result["patient_id"],
                "clinician_summary": result["clinician_summary"],
                "extraction": result["extraction"],
            }
        )


def chat_page(result: Optional[dict[str, Any]]) -> None:
    st.header("Healthcare Copilot")
    st.caption("Ask questions constrained to the selected patient record.")
    if not result:
        st.info("Generate a profile to use the healthcare copilot.")
        return

    suggestions = [
        "Summarize this patient",
        "What biomarkers are present?",
        "What medications is the patient taking?",
        "What findings are clinically important?",
        "What information is missing?",
    ]
    cols = st.columns(len(suggestions))
    for index, question in enumerate(suggestions):
        with cols[index]:
            if st.button(question, use_container_width=True):
                st.session_state["pending_question"] = question

    for message in st.session_state.get("chat_messages", []):
        with st.chat_message(message["role"]):
            st.write(message["content"])
            if message["role"] == "assistant" and message.get("citations"):
                render_citations(message["citations"])

    typed_question = st.chat_input("Ask the copilot about this patient's extracted record")
    question = typed_question or st.session_state.pop("pending_question", None)
    if question:
        st.session_state.setdefault("chat_messages", []).append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.write(question)
        with st.chat_message("assistant"):
            try:
                answer = api_post(
                    "/chat",
                    {
                        "patient_id": result["patient_id"],
                        "question": question,
                        "normalized_text": result["normalized_text"],
                        "extraction": result["extraction"],
                    },
                )
                citations = citation_snippets(question, result)
                st.write(answer["answer"])
                render_citations(citations)
                st.session_state["chat_messages"].append(
                    {"role": "assistant", "content": answer["answer"], "citations": citations}
                )
            except requests.RequestException as exc:
                st.error(f"Copilot request failed: {exc}")


def future_integrations_page() -> None:
    st.header("Future Integration Capabilities")
    st.caption("Current demo uses synthetic FHIR oncology data. The platform is architected for future live EHR integrations.")
    st.markdown(
        """
        <div class="architecture">
          <div class="arch-card"><div class="arch-title">Epic SMART-on-FHIR</div><div class="arch-copy">OAuth launch, authorization callback, token exchange and patient-scoped FHIR access.</div></div>
          <div class="arch-card"><div class="arch-title">Cerner</div><div class="arch-copy">FHIR R4 endpoint support with bearer-token request patterns.</div></div>
          <div class="arch-card"><div class="arch-title">FHIR R4 APIs</div><div class="arch-copy">Patient, Condition, Observation, MedicationRequest, DiagnosticReport and DocumentReference resources.</div></div>
          <div class="arch-card"><div class="arch-title">Bulk FHIR</div><div class="arch-copy">Future population-scale abstraction for cohorts and registry workflows.</div></div>
          <div class="arch-card"><div class="arch-title">Clinical Notes</div><div class="arch-copy">DocumentReference and Binary resources for narrative context.</div></div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.divider()
    st.subheader("Live FHIR Test Harness")
    st.info("Use synthetic data for demos. Do not paste real PHI or production tokens into this app.")

    fhir_base_url = st.text_input("FHIR Base URL", value=os.getenv("FHIR_BASE_URL", ""))
    access_token = st.text_input("Access Token", value="", type="password")
    epic_client_id = st.text_input("Epic Client ID", value=os.getenv("EPIC_CLIENT_ID", ""))
    redirect_uri = st.text_input(
        "Redirect URI",
        value=os.getenv("EPIC_REDIRECT_URI", "http://localhost:8000/callback"),
    )
    live_patient_id = st.text_input("Patient ID", value="")
    st.caption(f"OAuth planning fields: client={epic_client_id or 'not configured'}, redirect={redirect_uri}")

    request_payload = {
        "fhir_base_url": fhir_base_url,
        "access_token": access_token or None,
        "patient_id": live_patient_id or None,
    }
    endpoints = [
        ("Test FHIR Connection", "/fhir/test"),
        ("Fetch Patient", "/fhir/patient"),
        ("Fetch Conditions", "/fhir/conditions"),
        ("Fetch Observations", "/fhir/observations"),
        ("Fetch Medications", "/fhir/medications"),
        ("Fetch Diagnostic Reports", "/fhir/diagnostic-reports"),
        ("Fetch Document References", "/fhir/document-references"),
    ]
    cols = st.columns(2)
    for index, (label, endpoint) in enumerate(endpoints):
        with cols[index % 2]:
            if st.button(label, use_container_width=True):
                try:
                    live_result = api_post(endpoint, request_payload, timeout=45)
                    st.session_state["live_fhir_result"] = {"label": label, "data": live_result}
                except requests.RequestException as exc:
                    st.error(f"{label} failed: {exc}")

    if "live_fhir_result" in st.session_state:
        st.subheader(st.session_state["live_fhir_result"]["label"])
        st.json(st.session_state["live_fhir_result"]["data"])


def about_page() -> None:
    st.header("About This Project")
    st.caption("Presentation-ready overview for recruiters and hiring managers.")
    sections = [
        (
            "Problem Statement",
            "Oncology records contain diagnoses, labs, molecular findings, medications and narrative notes spread across many EHR resources. Manual abstraction is slow, inconsistent and difficult to scale.",
        ),
        (
            "Why Clinical Abstraction Is Difficult",
            "Important facts are distributed across structured FHIR resources and unstructured notes. Recruiters should see that this demo handles both the data engineering and clinical interpretation layers.",
        ),
        (
            "How AI Helps",
            "The AI layer converts normalized clinical context into structured clinical intelligence, summary language, treatment-relevant flags and patient-specific Q&A.",
        ),
        (
            "Architecture Overview",
            "FastAPI loads synthetic FHIR R4 bundles, normalizes clinical context, validates Pydantic extraction models, and serves Streamlit product views.",
        ),
        (
            "Technology Stack",
            "FHIR R4, FastAPI, Streamlit, OpenAI structured outputs, Pydantic, Python, httpx/requests and local synthetic JSON data.",
        ),
        (
            "Future Epic Integration",
            "The codebase includes bearer-token FHIR calls and SMART-on-FHIR OAuth placeholders for authorization, callback and session-only token storage.",
        ),
        (
            "Expected Business Impact",
            "Faster chart review, cleaner registry abstraction, better trial screening, improved data quality review and more transparent clinical AI workflows.",
        ),
    ]
    for title, body in sections:
        html_card(title, body)


def risk_rows(extraction: dict[str, Any]) -> list[dict[str, str]]:
    flags = extraction.get("clinical_trial_eligibility_flags", {})
    risks = []
    if flags.get("needs_manual_review"):
        risks.append({"Risk": "Manual eligibility review required", "Level": "Moderate", "Source": "Trial flags"})
    if extraction.get("missing_information"):
        risks.append({"Risk": "Missing decision-critical information", "Level": "Moderate", "Source": "Missing information"})
    if any("infection" in item.lower() for item in flags.get("rationale", [])):
        risks.append({"Risk": "Infection status requires review", "Level": "Low", "Source": "Trial rationale"})
    if not risks:
        risks.append({"Risk": "No major risk flags surfaced", "Level": "Low", "Source": "Extraction"})
    return risks


def build_report_sections(result: dict[str, Any]) -> list[tuple[str, str]]:
    extraction = result["extraction"]
    dx = "; ".join(item["condition"] for item in extraction["active_diagnoses"]) or "No diagnosis extracted."
    biomarkers = "; ".join(
        f"{item['biomarker']}: {item['result']}" for item in extraction["biomarker_molecular_findings"]
    ) or "No molecular findings extracted."
    meds = "; ".join(item["name"] for item in extraction["medications"]) or "No medications extracted."
    trial_flags = extraction["clinical_trial_eligibility_flags"]
    missing = "; ".join(extraction["missing_information"]) or "No missing information listed."
    questions = recommended_questions(extraction)
    return [
        ("Clinical Summary", result["clinician_summary"]),
        ("Disease Assessment", dx),
        ("Molecular Findings", biomarkers),
        ("Medication Review", meds),
        (
            "Potential Trial Flags",
            "Confirmed cancer diagnosis: "
            f"{trial_flags.get('has_confirmed_cancer_diagnosis')}; actionable biomarker: "
            f"{trial_flags.get('has_actionable_biomarker')}; manual review needed: "
            f"{trial_flags.get('needs_manual_review')}. Rationale: {'; '.join(trial_flags.get('rationale', []))}",
        ),
        ("Missing Information", missing),
        ("Recommended Follow-up Questions", "<br>".join(f"- {item}" for item in questions)),
    ]


def recommended_questions(extraction: dict[str, Any]) -> list[str]:
    questions = [
        "Confirm prior lines of therapy and dates.",
        "Confirm whether complete molecular and cytogenetic testing is available.",
        "Clarify performance status and active infection status before trial matching.",
    ]
    if extraction.get("missing_information"):
        questions.append("Resolve missing information listed in the abstraction report.")
    return questions


def report_markdown(sections: list[tuple[str, str]]) -> str:
    return "\n\n".join(f"## {title}\n{body}" for title, body in sections)


def citation_snippets(question: str, result: dict[str, Any]) -> list[str]:
    q = question.lower()
    extraction = result["extraction"]
    snippets = []
    if "biomarker" in q or "mutation" in q or "molecular" in q:
        snippets.extend(
            f"Biomarker extraction: {item['biomarker']} = {item['result']}"
            for item in extraction["biomarker_molecular_findings"]
        )
    elif "medication" in q or "taking" in q:
        snippets.extend(
            f"Medication extraction: {item['name']} {item.get('dose') or ''} {item.get('frequency') or ''}".strip()
            for item in extraction["medications"]
        )
    elif "missing" in q:
        snippets.extend(f"Missing information: {item}" for item in extraction["missing_information"])
    elif "important" in q or "summary" in q:
        snippets.extend(
            f"Oncology finding: {item['finding']} ({item.get('significance') or 'significance not specified'})"
            for item in extraction["oncology_relevant_findings"]
        )
    else:
        snippets.append("Context source: selected patient's normalized clinical text and structured extraction.")
    return snippets[:5]


def render_citations(citations: list[str]) -> None:
    if not citations:
        return
    with st.expander("Sources from extracted patient record"):
        for citation in citations:
            st.markdown(f"<div class='citation'>{citation}</div>", unsafe_allow_html=True)


inject_styles()
patients = load_patients()

with st.sidebar:
    st.markdown("## Clinical Intelligence Agent")
    st.caption("FHIR-based EHR abstraction")
    st.warning(DISCLAIMER)
    st.divider()

    if not patients:
        st.error("Backend unavailable or no local patients found.")
        selected_patient_id = "patient-aml-001"
    else:
        labels = {p["label"]: p["patient_id"] for p in patients}
        selected_label = st.selectbox("Select Patient", list(labels.keys()))
        selected_patient_id = labels[selected_label]

    if st.button("Generate Clinical Intelligence", type="primary", use_container_width=True):
        try:
            run_extraction(selected_patient_id)
        except requests.RequestException as exc:
            st.error(f"Extraction failed: {exc}")

    st.divider()
    page = st.selectbox(
        "Navigation",
        [
            "Executive Dashboard",
            "Patient Overview",
            "AI Clinical Summary",
            "How the AI Works",
            "Healthcare Copilot",
            "Future Integrations",
            "About This Project",
        ],
    )
    st.divider()
    st.caption("Recruiter View: read-only synthetic demo")
    st.caption(f"Backend: {BACKEND_URL}")

try:
    health = api_get("/health")
except requests.RequestException:
    health = {"status": "offline", "data_mode": "unknown", "ai_enabled": False}

result = current_result()
if result is None and patients:
    try:
        run_extraction(selected_patient_id)
        result = current_result()
    except requests.RequestException:
        result = None

st.markdown(f"### {PRODUCT_NAME}")
st.caption(PRODUCT_SUBTITLE)

top_cols = st.columns([1, 1, 1, 1])
top_cols[0].metric("Backend", health.get("status", "offline"))
top_cols[1].metric("Data Source", "Synthetic FHIR")
top_cols[2].metric("AI Mode", "Enabled" if health.get("ai_enabled") else "Demo fallback")
top_cols[3].metric("Patient", selected_patient_id)

if not health.get("ai_enabled"):
    st.info("OpenAI key not configured. The product demo is running with mock/rule-based AI fallback.")

if page == "Executive Dashboard":
    overview_page(result)
elif page == "Patient Overview":
    patient_overview_page(result)
elif page == "AI Clinical Summary":
    clinical_summary_page(result)
elif page == "How the AI Works":
    how_ai_works_page(result)
elif page == "Healthcare Copilot":
    chat_page(result)
elif page == "Future Integrations":
    future_integrations_page()
elif page == "About This Project":
    about_page()
