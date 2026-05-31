# Clinical Intelligence Agent

Recruiter-demo healthcare AI product that shows how synthetic oncology FHIR R4 data flows from EHR-style resources into normalized clinical text, then into AI-generated structured clinical intelligence.

**Synthetic demo only. Not for clinical use.**

This project uses a HIPAA-aware design for synthetic demo data. It does not store real PHI, does not claim HIPAA compliance, and does not persist API keys or live FHIR tokens.

## Features

- Multi-patient synthetic oncology dataset
- Patient selector in Streamlit
- FastAPI backend with modular FHIR loading, normalization, extraction, chat, and Epic/FHIR client code
- Data Transformation Pipeline view:
  - Step 1: raw FHIR JSON
  - Step 2: parsed/normalized patient data
  - Step 3: generated clinical text
  - Step 4: structured extraction JSON
  - Step 5: clinician-facing summary
- OpenAI structured output with Pydantic models
- Mock/rule-based fallback when `OPENAI_API_KEY` is missing
- Patient-specific chat constrained to the selected record
- Epic/FHIR bearer-token test page with SMART-on-FHIR OAuth placeholders
- JSON and summary download buttons
- Audit log without PHI

## Project Structure

```text
backend/
  main.py
  fhir_loader.py
  normalizer.py
  extractor.py
  chat.py
  epic_client.py
  models.py
  config.py
frontend/
  app.py
sample_data/
  patients/
    patient-aml-001.json
    patient-crc-002.json
    patient-mdsaml-003.json
outputs/
  sample_extraction_output.json
.env.example
requirements.txt
README.md
```

## Setup

```bash
cd /Users/kaizennathani/Bash/EHR-AIAgent
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

## Environment Variables

Add secrets only through `.env`. Do not hardcode them in source code.

```bash
OPENAI_API_KEY=
DATA_MODE=local
FHIR_BASE_URL=
FHIR_ACCESS_TOKEN=
EPIC_CLIENT_ID=
EPIC_CLIENT_SECRET=
EPIC_REDIRECT_URI=http://localhost:8000/callback
BACKEND_URL=http://localhost:8000
```

If `OPENAI_API_KEY` is empty, the app still runs in mock/rule-based fallback mode and displays a warning.

## Run Backend

```bash
cd EHR-AIAgent
source .venv/bin/activate
uvicorn backend.main:app --reload --port 8000
```

Useful endpoints:

```text
GET  /health
GET  /patients
POST /extract
POST /chat
GET  /audit-log
```

## Run Frontend

In another terminal:

```bash
cd EHR-AIAgent
source .venv/bin/activate
streamlit run frontend/app.py
```

Then open:

```text
http://localhost:8501
```

## Local Synthetic Mode

Default mode:

```bash
DATA_MODE=local
```

The backend loads selected synthetic patient bundles from:

```text
sample_data/patients/
```

Included patients:

- AML with `FLT3-ITD` and `NPM1`
- Metastatic colorectal cancer with `KRAS`, `BRAF`, and `MSI`
- MDS/AML-like disease with `TP53`

## Data Transformation Pipeline

The Streamlit app includes a “Data Transformation Pipeline” tab showing:

1. Raw FHIR JSON exactly as loaded from the selected synthetic bundle.
2. Parsed patient data after extracting demographics, conditions, observations, medications, allergies, reports, and notes.
3. Normalized clinical text created from those FHIR resources.
4. AI-transformed structured JSON matching the Pydantic extraction model.
5. AI-generated clinician-facing summary.

This makes the AI workflow auditable for a demo: users can see the source data, the intermediate representation, and the final structured output.

## AI Usage

AI is used for:

- structured clinical extraction
- clinician-facing summary generation
- patient-specific chat over the selected record

The chat endpoint receives only the selected patient’s normalized text and extracted JSON. If information is not present in that context, it should say the information is missing from the extracted record.

## Epic / FHIR Connection

The “Epic / FHIR Connection” tab supports bearer-token testing fields:

- FHIR Base URL
- Access Token
- Epic Client ID
- Redirect URI
- Patient ID

Available buttons:

- Test FHIR Connection
- Fetch Patient
- Fetch Conditions
- Fetch Observations
- Fetch Medications
- Fetch Diagnostic Reports
- Fetch Document References

Access tokens entered in the UI are used for the request only. The app does not persist them.

## Future Epic SMART-on-FHIR OAuth Integration

Phase 1 does not require Epic app registration.

Future upgrade path:

1. Register an Epic app.
2. Obtain an Epic client ID.
3. Configure `EPIC_REDIRECT_URI`, for example `http://localhost:8000/callback`.
4. Add an authorization endpoint that redirects to Epic’s OAuth authorization URL.
5. Implement `/callback` to receive the authorization code.
6. Exchange the authorization code for an access token.
7. Store the token only in session state or secure server-side session storage.
8. Use the token for patient-scoped Epic FHIR R4 requests.

Current placeholder locations:

```text
backend/main.py
backend/epic_client.py
```


## Disclaimer

Synthetic demo only. Not for clinical use.
