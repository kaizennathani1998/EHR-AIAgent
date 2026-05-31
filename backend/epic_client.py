from typing import Any, Optional

import httpx


FHIR_RESOURCES_USED = [
    "Patient",
    "Condition",
    "Observation",
    "MedicationRequest",
    "AllergyIntolerance",
    "DiagnosticReport",
    "DocumentReference",
    "Binary",
]


class EpicFHIRClient:
    """Bearer-token FHIR R4 client with SMART-on-FHIR extension points.

    Future OAuth work belongs around authorization redirect, callback handling,
    authorization-code token exchange, and session-only token storage. Do not
    write Epic tokens or client secrets to source code.
    """

    def __init__(self, fhir_base_url: str, access_token: Optional[str] = None):
        self.fhir_base_url = fhir_base_url.rstrip("/")
        self.access_token = access_token

    async def request(
        self,
        path: str,
        params: Optional[dict[str, str]] = None,
    ) -> dict[str, Any]:
        headers = {"Accept": "application/fhir+json"}
        if self.access_token:
            headers["Authorization"] = f"Bearer {self.access_token}"

        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.get(
                f"{self.fhir_base_url}/{path.lstrip('/')}",
                headers=headers,
                params=params,
            )
            response.raise_for_status()
            return response.json()

    async def capability_statement(self) -> dict[str, Any]:
        return await self.request("metadata")

    async def patient(self, patient_id: str) -> dict[str, Any]:
        return await self.request(f"Patient/{patient_id}")

    async def conditions(self, patient_id: str) -> dict[str, Any]:
        return await self.request("Condition", {"patient": patient_id})

    async def observations(self, patient_id: str) -> dict[str, Any]:
        return await self.request("Observation", {"patient": patient_id})

    async def medications(self, patient_id: str) -> dict[str, Any]:
        return await self.request("MedicationRequest", {"patient": patient_id})

    async def diagnostic_reports(self, patient_id: str) -> dict[str, Any]:
        return await self.request("DiagnosticReport", {"patient": patient_id})

    async def document_references(self, patient_id: str) -> dict[str, Any]:
        return await self.request("DocumentReference", {"patient": patient_id})


# SMART-on-FHIR OAuth placeholders for a future upgrade:
# 1. GET /authorize redirects to Epic authorization endpoint.
# 2. GET /callback receives the authorization code.
# 3. POST token exchange sends code, client ID, redirect URI, and PKCE verifier.
# 4. Store access token in encrypted server-side/session state only.
# 5. Use session token for patient-scoped FHIR requests.
