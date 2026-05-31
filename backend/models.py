from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


class PatientDemographics(BaseModel):
    name: Optional[str] = None
    age: Optional[int] = None
    birth_date: Optional[str] = None
    sex: Optional[str] = None
    mrn: Optional[str] = None


class Diagnosis(BaseModel):
    condition: str
    status: Optional[str] = None
    onset_date: Optional[str] = None
    evidence: Optional[str] = None


class Medication(BaseModel):
    name: str
    dose: Optional[str] = None
    route: Optional[str] = None
    frequency: Optional[str] = None
    status: Optional[str] = None


class Allergy(BaseModel):
    substance: str
    reaction: Optional[str] = None
    severity: Optional[str] = None


class AbnormalLab(BaseModel):
    test: str
    value: str
    reference_range: Optional[str] = None
    interpretation: Optional[str] = None


class DiagnosticReportSummary(BaseModel):
    name: str
    date: Optional[str] = None
    conclusion: Optional[str] = None


class OncologyFinding(BaseModel):
    finding: str
    significance: Optional[str] = None


class BiomarkerFinding(BaseModel):
    biomarker: str
    result: str
    method: Optional[str] = None
    significance: Optional[str] = None


class TrialEligibilityFlags(BaseModel):
    has_confirmed_cancer_diagnosis: bool = False
    has_actionable_biomarker: bool = False
    has_adequate_performance_status: Optional[bool] = None
    has_active_infection: Optional[bool] = None
    needs_manual_review: bool = True
    rationale: list[str] = Field(default_factory=list)


class ClinicalExtraction(BaseModel):
    patient_demographics: PatientDemographics
    active_diagnoses: list[Diagnosis] = Field(default_factory=list)
    medications: list[Medication] = Field(default_factory=list)
    allergies: list[Allergy] = Field(default_factory=list)
    abnormal_labs: list[AbnormalLab] = Field(default_factory=list)
    diagnostic_reports: list[DiagnosticReportSummary] = Field(default_factory=list)
    oncology_relevant_findings: list[OncologyFinding] = Field(default_factory=list)
    biomarker_molecular_findings: list[BiomarkerFinding] = Field(default_factory=list)
    clinical_trial_eligibility_flags: TrialEligibilityFlags = Field(
        default_factory=TrialEligibilityFlags
    )
    missing_information: list[str] = Field(default_factory=list)


class ParsedPatientData(BaseModel):
    patient_demographics: PatientDemographics
    diagnoses: list[Diagnosis] = Field(default_factory=list)
    medications: list[Medication] = Field(default_factory=list)
    allergies: list[Allergy] = Field(default_factory=list)
    observations: list[dict[str, Any]] = Field(default_factory=list)
    diagnostic_reports: list[DiagnosticReportSummary] = Field(default_factory=list)
    clinical_note: str = ""


class FHIRBundle(BaseModel):
    patient: dict[str, Any]
    conditions: dict[str, Any]
    observations: dict[str, Any]
    medications: dict[str, Any]
    allergies: dict[str, Any]
    diagnostic_reports: dict[str, Any]
    clinical_note: dict[str, Any]


class PatientOption(BaseModel):
    patient_id: str
    label: str
    diagnosis: str


class ExtractionRequest(BaseModel):
    patient_id: str = "patient-aml-001"


class ExtractionResponse(BaseModel):
    status: str
    patient_id: str
    source_mode: str
    resources_used: list[str]
    raw_fhir: FHIRBundle
    parsed_data: ParsedPatientData
    normalized_text: str
    extraction: ClinicalExtraction
    clinician_summary: str
    used_mock_extraction: bool = False


class ChatRequest(BaseModel):
    patient_id: str
    question: str
    extraction: Optional[ClinicalExtraction] = None
    normalized_text: Optional[str] = None


class ChatResponse(BaseModel):
    answer: str
    used_mock_response: bool = False


class EpicConnectionRequest(BaseModel):
    fhir_base_url: str
    patient_id: Optional[str] = None
    access_token: Optional[str] = None


class AuditLogEntry(BaseModel):
    timestamp: datetime
    source_mode: str
    patient_id: Optional[str] = None
    resources_used: list[str]
    extraction_status: str
    error: Optional[str] = None
