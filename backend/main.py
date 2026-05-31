import json
from datetime import datetime, timezone
from typing import Any, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from backend.chat import answer_patient_question
from backend.config import OUTPUTS_DIR, get_settings
from backend.epic_client import EpicFHIRClient
from backend.extractor import extract_structured_clinical_info, generate_clinician_summary
from backend.fhir_loader import FHIRLoader, resources_used
from backend.models import (
    AuditLogEntry,
    ChatRequest,
    ChatResponse,
    EpicConnectionRequest,
    ExtractionRequest,
    ExtractionResponse,
    PatientOption,
)
from backend.normalizer import normalize_fhir_to_clinical_text, parse_fhir_bundle


app = FastAPI(
    title="FHIR Clinical Extraction Agent",
    description="Synthetic FHIR R4 clinical extraction demo. Not for clinical use.",
    version="0.2.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict[str, Any]:
    settings = get_settings()
    return {
        "status": "ok",
        "data_mode": settings.data_mode,
        "ai_enabled": settings.ai_enabled,
    }


@app.get("/patients", response_model=list[PatientOption])
def patients() -> list[PatientOption]:
    return FHIRLoader(get_settings()).list_local_patients()


@app.post("/extract", response_model=ExtractionResponse)
async def extract(request: ExtractionRequest) -> ExtractionResponse:
    settings = get_settings()
    loader = FHIRLoader(settings)
    used_resources = resources_used()

    try:
        bundle = await loader.load_patient_context(request.patient_id)
        parsed_data = parse_fhir_bundle(bundle)
        normalized_text = normalize_fhir_to_clinical_text(bundle)
        extraction, used_mock_extraction = extract_structured_clinical_info(
            normalized_text=normalized_text,
            api_key=settings.openai_api_key,
        )
        clinician_summary, used_mock_summary = generate_clinician_summary(
            normalized_text=normalized_text,
            extraction=extraction,
            api_key=settings.openai_api_key,
        )
        response = ExtractionResponse(
            status="success",
            patient_id=request.patient_id,
            source_mode=settings.data_mode,
            resources_used=used_resources,
            raw_fhir=bundle,
            parsed_data=parsed_data,
            normalized_text=normalized_text,
            extraction=extraction,
            clinician_summary=clinician_summary,
            used_mock_extraction=used_mock_extraction or used_mock_summary,
        )
        _write_sample_output(response)
        _write_audit_log(
            AuditLogEntry(
                timestamp=datetime.now(timezone.utc),
                source_mode=settings.data_mode,
                patient_id=request.patient_id,
                resources_used=used_resources,
                extraction_status="success",
            )
        )
        return response
    except Exception as exc:
        _write_audit_log(
            AuditLogEntry(
                timestamp=datetime.now(timezone.utc),
                source_mode=settings.data_mode,
                patient_id=request.patient_id,
                resources_used=used_resources,
                extraction_status="error",
                error=type(exc).__name__,
            )
        )
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    settings = get_settings()
    normalized_text = request.normalized_text
    extraction = request.extraction

    if not normalized_text or extraction is None:
        bundle = await FHIRLoader(settings).load_patient_context(request.patient_id)
        normalized_text = normalize_fhir_to_clinical_text(bundle)
        extraction, _ = extract_structured_clinical_info(
            normalized_text=normalized_text,
            api_key=settings.openai_api_key,
        )

    answer, used_mock = answer_patient_question(
        question=request.question,
        normalized_text=normalized_text,
        extraction=extraction,
        api_key=settings.openai_api_key,
    )
    return ChatResponse(answer=answer, used_mock_response=used_mock)


@app.post("/fhir/test")
async def test_fhir_connection(request: EpicConnectionRequest) -> dict[str, Any]:
    return await _fhir_client(request).capability_statement()


@app.post("/fhir/patient")
async def fetch_patient(request: EpicConnectionRequest) -> dict[str, Any]:
    _require_patient_id(request)
    return await _fhir_client(request).patient(request.patient_id)


@app.post("/fhir/conditions")
async def fetch_conditions(request: EpicConnectionRequest) -> dict[str, Any]:
    _require_patient_id(request)
    return await _fhir_client(request).conditions(request.patient_id)


@app.post("/fhir/observations")
async def fetch_observations(request: EpicConnectionRequest) -> dict[str, Any]:
    _require_patient_id(request)
    return await _fhir_client(request).observations(request.patient_id)


@app.post("/fhir/medications")
async def fetch_medications(request: EpicConnectionRequest) -> dict[str, Any]:
    _require_patient_id(request)
    return await _fhir_client(request).medications(request.patient_id)


@app.post("/fhir/diagnostic-reports")
async def fetch_diagnostic_reports(request: EpicConnectionRequest) -> dict[str, Any]:
    _require_patient_id(request)
    return await _fhir_client(request).diagnostic_reports(request.patient_id)


@app.post("/fhir/document-references")
async def fetch_document_references(request: EpicConnectionRequest) -> dict[str, Any]:
    _require_patient_id(request)
    return await _fhir_client(request).document_references(request.patient_id)


@app.get("/callback")
def oauth_callback_placeholder(
    code: Optional[str] = None,
    state: Optional[str] = None,
) -> dict[str, Any]:
    return {
        "status": "placeholder",
        "message": (
            "Future SMART-on-FHIR callback endpoint. Exchange auth code for token "
            "and store token only in session state."
        ),
        "received_code": bool(code),
        "received_state": bool(state),
    }


@app.get("/audit-log", response_model=list[AuditLogEntry])
def audit_log() -> list[AuditLogEntry]:
    path = OUTPUTS_DIR / "audit_log.jsonl"
    if not path.exists():
        return []
    entries = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            entries.append(AuditLogEntry.model_validate_json(line))
    return entries[-50:]


def _fhir_client(request: EpicConnectionRequest) -> EpicFHIRClient:
    if not request.fhir_base_url:
        raise HTTPException(status_code=400, detail="FHIR Base URL is required")
    return EpicFHIRClient(
        fhir_base_url=request.fhir_base_url,
        access_token=request.access_token,
    )


def _require_patient_id(request: EpicConnectionRequest) -> None:
    if not request.patient_id:
        raise HTTPException(status_code=400, detail="Patient ID is required")


def _write_sample_output(response: ExtractionResponse) -> None:
    OUTPUTS_DIR.mkdir(exist_ok=True)
    path = OUTPUTS_DIR / "sample_extraction_output.json"
    path.write_text(
        json.dumps(response.model_dump(mode="json"), indent=2),
        encoding="utf-8",
    )


def _write_audit_log(entry: AuditLogEntry) -> None:
    OUTPUTS_DIR.mkdir(exist_ok=True)
    path = OUTPUTS_DIR / "audit_log.jsonl"
    with path.open("a", encoding="utf-8") as f:
        f.write(entry.model_dump_json() + "\n")
