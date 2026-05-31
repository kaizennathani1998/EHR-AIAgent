import re
from datetime import date
from typing import Optional

from openai import OpenAI, OpenAIError

from backend.models import (
    AbnormalLab,
    Allergy,
    BiomarkerFinding,
    ClinicalExtraction,
    Diagnosis,
    DiagnosticReportSummary,
    Medication,
    OncologyFinding,
    PatientDemographics,
    TrialEligibilityFlags,
)


def extract_structured_clinical_info(
    normalized_text: str,
    api_key: Optional[str],
) -> tuple[ClinicalExtraction, bool]:
    if not api_key:
        return mock_extract(normalized_text), True

    try:
        client = OpenAI(api_key=api_key)
        response = client.beta.chat.completions.parse(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Extract structured oncology intelligence from synthetic FHIR-derived text. "
                        "Use only facts present in the record. Include missing information explicitly. "
                        "This is not for clinical use."
                    ),
                },
                {"role": "user", "content": normalized_text},
            ],
            response_format=ClinicalExtraction,
            temperature=0,
        )
        parsed = response.choices[0].message.parsed
        if parsed is None:
            raise ValueError("OpenAI returned no parsed extraction")
        return parsed, False
    except (OpenAIError, ValueError):
        return mock_extract(normalized_text), True


def generate_clinician_summary(
    normalized_text: str,
    extraction: ClinicalExtraction,
    api_key: Optional[str],
) -> tuple[str, bool]:
    if not api_key:
        return mock_summary(extraction), True

    try:
        client = OpenAI(api_key=api_key)
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Write a concise clinician-facing oncology summary from the supplied synthetic "
                        "record and extracted JSON. Do not invent facts. If information is absent, say so."
                    ),
                },
                {
                    "role": "user",
                    "content": (
                        f"Clinical text:\n{normalized_text}\n\n"
                        f"Extracted JSON:\n{extraction.model_dump_json(indent=2)}"
                    ),
                },
            ],
            temperature=0.2,
        )
        return response.choices[0].message.content or "", False
    except OpenAIError:
        return mock_summary(extraction), True


def mock_extract(text: str) -> ClinicalExtraction:
    demographics = PatientDemographics(
        name=_regex_or_none(r"Patient: ([^;]+)", text),
        birth_date=_regex_or_none(r"DOB: ([^;]+)", text),
        sex=_regex_or_none(r"Sex: ([^;]+)", text),
        mrn=_regex_or_none(r"MRN: ([^\n;]+)", text),
        age=_age_from_birth_date(_regex_or_none(r"DOB: ([^;]+)", text)),
    )
    lower = text.lower()

    if "colorectal" in lower:
        return _mock_colorectal(demographics)
    if "myelodysplastic" in lower or "tp53" in lower and "mds" in lower:
        return _mock_mds_aml(demographics)
    return _mock_aml(demographics)


def mock_summary(extraction: ClinicalExtraction) -> str:
    dx = "; ".join(item.condition for item in extraction.active_diagnoses) or "No diagnosis extracted"
    meds = ", ".join(item.name for item in extraction.medications) or "No medications extracted"
    biomarkers = ", ".join(
        f"{item.biomarker} {item.result}" for item in extraction.biomarker_molecular_findings
    ) or "No biomarkers extracted"
    labs = ", ".join(f"{item.test} {item.value}" for item in extraction.abnormal_labs)
    missing = "; ".join(extraction.missing_information) or "No missing information listed"
    flags = extraction.clinical_trial_eligibility_flags
    return (
        f"{extraction.patient_demographics.name} has {dx}. Disease/treatment context is summarized "
        f"from synthetic FHIR-derived data. Abnormal or treatment-relevant labs: {labs}. Current "
        f"medications include {meds}. Molecular findings: {biomarkers}. Trial-screen flags: "
        f"confirmed cancer diagnosis={flags.has_confirmed_cancer_diagnosis}, actionable biomarker="
        f"{flags.has_actionable_biomarker}, needs manual review={flags.needs_manual_review}. "
        f"Missing information: {missing}."
    )


def _mock_aml(demographics: PatientDemographics) -> ClinicalExtraction:
    return ClinicalExtraction(
        patient_demographics=demographics,
        active_diagnoses=[
            Diagnosis(
                condition="Acute myeloid leukemia",
                status="active",
                onset_date="2025-11-18",
                evidence="Confirmed in synthetic FHIR Condition and diagnostic report",
            )
        ],
        medications=[
            Medication(name="Azacitidine", dose="75 mg/m2", route="subcutaneous", frequency="days 1-7", status="active"),
            Medication(name="Venetoclax", dose="100 mg", route="oral", frequency="daily", status="active"),
            Medication(name="Levofloxacin", dose="500 mg", route="oral", frequency="daily prophylaxis", status="active"),
        ],
        allergies=[Allergy(substance="Penicillin", reaction="urticaria", severity="moderate")],
        abnormal_labs=[
            AbnormalLab(test="WBC", value="1.2 10*3/uL", reference_range="4.0-11.0", interpretation="Low"),
            AbnormalLab(test="Hemoglobin", value="8.4 g/dL", reference_range="12.0-16.0", interpretation="Low"),
            AbnormalLab(test="Platelets", value="42 10*3/uL", reference_range="150-450", interpretation="Low"),
            AbnormalLab(test="Absolute neutrophil count", value="0.3 10*3/uL", reference_range="1.8-7.8", interpretation="Critical low"),
        ],
        diagnostic_reports=[
            DiagnosticReportSummary(
                name="Bone marrow biopsy with molecular panel",
                date="2025-11-20",
                conclusion="AML with 62% blasts; FLT3-ITD and NPM1 detected; TP53 not detected.",
            )
        ],
        oncology_relevant_findings=[
            OncologyFinding(finding="AML with 62% marrow blasts", significance="Active hematologic malignancy"),
            OncologyFinding(finding="ECOG performance status 1", significance="Potential trial-screen criterion"),
        ],
        biomarker_molecular_findings=[
            BiomarkerFinding(biomarker="FLT3-ITD", result="detected", method="NGS", significance="Actionable AML biomarker"),
            BiomarkerFinding(biomarker="NPM1", result="detected", method="NGS", significance="AML risk stratification marker"),
            BiomarkerFinding(biomarker="TP53", result="not detected", method="NGS"),
        ],
        clinical_trial_eligibility_flags=TrialEligibilityFlags(
            has_confirmed_cancer_diagnosis=True,
            has_actionable_biomarker=True,
            has_adequate_performance_status=True,
            has_active_infection=False,
            needs_manual_review=True,
            rationale=["FLT3-directed trial may be relevant.", "Cytogenetics and prior therapy need review."],
        ),
        missing_information=["Full cytogenetics", "Transplant eligibility", "Prior therapy documentation"],
    )


def _mock_colorectal(demographics: PatientDemographics) -> ClinicalExtraction:
    return ClinicalExtraction(
        patient_demographics=demographics,
        active_diagnoses=[
            Diagnosis(
                condition="Metastatic colorectal adenocarcinoma",
                status="active",
                onset_date="2024-07-03",
                evidence="Synthetic pathology and imaging report",
            )
        ],
        medications=[
            Medication(name="FOLFOX", dose="standard regimen", route="intravenous", frequency="q14 days", status="active"),
            Medication(name="Bevacizumab", dose="5 mg/kg", route="intravenous", frequency="q14 days", status="active"),
            Medication(name="Ondansetron", dose="8 mg", route="oral", frequency="as needed", status="active"),
        ],
        allergies=[Allergy(substance="Sulfonamide antibiotics", reaction="rash", severity="mild")],
        abnormal_labs=[
            AbnormalLab(test="CEA", value="148 ng/mL", reference_range="<5", interpretation="High"),
            AbnormalLab(test="Alkaline phosphatase", value="186 U/L", reference_range="44-147", interpretation="High"),
            AbnormalLab(test="Hemoglobin", value="10.2 g/dL", reference_range="12.0-16.0", interpretation="Low"),
        ],
        diagnostic_reports=[
            DiagnosticReportSummary(
                name="CT chest abdomen pelvis",
                date="2026-02-11",
                conclusion="Liver and lung metastases with partial response to therapy.",
            )
        ],
        oncology_relevant_findings=[
            OncologyFinding(finding="Metastatic disease involving liver and lung", significance="Stage IV disease"),
            OncologyFinding(finding="Partial radiographic response", significance="Treatment response marker"),
        ],
        biomarker_molecular_findings=[
            BiomarkerFinding(biomarker="KRAS", result="G12D detected", method="NGS", significance="Predicts lack of benefit from anti-EGFR therapy"),
            BiomarkerFinding(biomarker="BRAF", result="not detected", method="NGS"),
            BiomarkerFinding(biomarker="MSI", result="stable", method="PCR/IHC", significance="Lower likelihood of MSI-H immunotherapy indication"),
        ],
        clinical_trial_eligibility_flags=TrialEligibilityFlags(
            has_confirmed_cancer_diagnosis=True,
            has_actionable_biomarker=True,
            has_adequate_performance_status=True,
            has_active_infection=False,
            needs_manual_review=True,
            rationale=["KRAS-mutant colorectal cancer trials may be relevant.", "Prior line details need confirmation."],
        ),
        missing_information=["Full staging report", "Prior chemotherapy dates", "Germline testing status"],
    )


def _mock_mds_aml(demographics: PatientDemographics) -> ClinicalExtraction:
    return ClinicalExtraction(
        patient_demographics=demographics,
        active_diagnoses=[
            Diagnosis(
                condition="MDS/AML overlap with TP53 mutation",
                status="active",
                onset_date="2025-09-09",
                evidence="Synthetic marrow report with 18% blasts",
            )
        ],
        medications=[
            Medication(name="Decitabine", dose="20 mg/m2", route="intravenous", frequency="days 1-5", status="active"),
            Medication(name="Posaconazole", dose="300 mg", route="oral", frequency="daily prophylaxis", status="active"),
        ],
        allergies=[Allergy(substance="No known drug allergies", reaction=None, severity=None)],
        abnormal_labs=[
            AbnormalLab(test="Hemoglobin", value="7.9 g/dL", reference_range="13.5-17.5", interpretation="Low"),
            AbnormalLab(test="Platelets", value="28 10*3/uL", reference_range="150-450", interpretation="Low"),
            AbnormalLab(test="Absolute neutrophil count", value="0.6 10*3/uL", reference_range="1.8-7.8", interpretation="Low"),
        ],
        diagnostic_reports=[
            DiagnosticReportSummary(
                name="Bone marrow biopsy and myeloid NGS panel",
                date="2025-09-09",
                conclusion="MDS/AML with 18% blasts and TP53 mutation; complex karyotype reported.",
            )
        ],
        oncology_relevant_findings=[
            OncologyFinding(finding="TP53-mutated myeloid neoplasm", significance="High-risk molecular feature"),
            OncologyFinding(finding="Transfusion dependence", significance="Disease burden marker"),
        ],
        biomarker_molecular_findings=[
            BiomarkerFinding(biomarker="TP53", result="R248Q detected", method="NGS", significance="High-risk myeloid marker"),
            BiomarkerFinding(biomarker="FLT3-ITD", result="not detected", method="NGS"),
            BiomarkerFinding(biomarker="NPM1", result="not detected", method="NGS"),
        ],
        clinical_trial_eligibility_flags=TrialEligibilityFlags(
            has_confirmed_cancer_diagnosis=True,
            has_actionable_biomarker=True,
            has_adequate_performance_status=False,
            has_active_infection=False,
            needs_manual_review=True,
            rationale=["TP53-mutated myeloid neoplasm trial screen may be relevant.", "ECOG 2 may limit eligibility."],
        ),
        missing_information=["Donor availability", "Comorbidity index", "Complete transfusion history"],
    )


def _regex_or_none(pattern: str, text: str) -> Optional[str]:
    match = re.search(pattern, text)
    return match.group(1).strip() if match else None


def _age_from_birth_date(birth_date: Optional[str]) -> Optional[int]:
    if not birth_date:
        return None
    try:
        born = date.fromisoformat(birth_date)
        today = date.today()
        return today.year - born.year - ((today.month, today.day) < (born.month, born.day))
    except ValueError:
        return None
