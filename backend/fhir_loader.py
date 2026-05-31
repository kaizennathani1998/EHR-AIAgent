import json
from pathlib import Path
from typing import Any

from backend.config import PATIENT_DATA_DIR, Settings
from backend.epic_client import EpicFHIRClient, FHIR_RESOURCES_USED
from backend.models import FHIRBundle, PatientOption


class FHIRLoader:
    def __init__(self, settings: Settings):
        self.settings = settings

    def list_local_patients(self) -> list[PatientOption]:
        options = []
        for path in sorted(PATIENT_DATA_DIR.glob("*.json")):
            data = self._read_json(path)
            patient = data.get("patient", {})
            label = data.get("label") or self._patient_name(patient)
            diagnosis = data.get("diagnosis", "Synthetic oncology patient")
            options.append(
                PatientOption(
                    patient_id=path.stem,
                    label=label,
                    diagnosis=diagnosis,
                )
            )
        return options

    async def load_patient_context(self, patient_id: str) -> FHIRBundle:
        if self.settings.use_local_data:
            return self._load_local_patient(patient_id)
        return await self._load_fhir_api_patient(patient_id)

    def _load_local_patient(self, patient_id: str) -> FHIRBundle:
        path = PATIENT_DATA_DIR / f"{patient_id}.json"
        if not path.exists():
            raise FileNotFoundError(f"No local synthetic patient found for {patient_id}")
        data = self._read_json(path)
        return FHIRBundle(
            patient=data["patient"],
            conditions=data["conditions"],
            observations=data["observations"],
            medications=data["medications"],
            allergies=data["allergies"],
            diagnostic_reports=data["diagnostic_reports"],
            clinical_note=data["clinical_note"],
        )

    async def _load_fhir_api_patient(self, patient_id: str) -> FHIRBundle:
        if not self.settings.fhir_base_url:
            raise ValueError("FHIR_BASE_URL is required when DATA_MODE=fhir_api")

        client = EpicFHIRClient(
            fhir_base_url=self.settings.fhir_base_url,
            access_token=self.settings.fhir_access_token,
        )
        return FHIRBundle(
            patient=await client.patient(patient_id),
            conditions=await client.conditions(patient_id),
            observations=await client.observations(patient_id),
            medications=await client.medications(patient_id),
            allergies={"resourceType": "Bundle", "type": "searchset", "entry": []},
            diagnostic_reports=await client.diagnostic_reports(patient_id),
            clinical_note=await client.document_references(patient_id),
        )

    @staticmethod
    def _read_json(path: Path) -> dict[str, Any]:
        with path.open("r", encoding="utf-8") as f:
            return json.load(f)

    @staticmethod
    def _patient_name(patient: dict[str, Any]) -> str:
        name = patient.get("name", [{}])[0]
        return f"{' '.join(name.get('given', []))} {name.get('family', '')}".strip()


def resources_used() -> list[str]:
    return FHIR_RESOURCES_USED
