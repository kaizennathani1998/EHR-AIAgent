from typing import Optional

from openai import OpenAI, OpenAIError

from backend.models import ClinicalExtraction


def answer_patient_question(
    question: str,
    normalized_text: str,
    extraction: ClinicalExtraction,
    api_key: Optional[str],
) -> tuple[str, bool]:
    if not api_key:
        return mock_chat_answer(question, extraction), True

    try:
        client = OpenAI(api_key=api_key)
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Answer questions only about the selected synthetic patient record. "
                        "Use the supplied clinical text and extracted JSON only. If the information "
                        "is missing, say it is missing from the extracted record."
                    ),
                },
                {
                    "role": "user",
                    "content": (
                        f"Clinical text:\n{normalized_text}\n\n"
                        f"Extracted JSON:\n{extraction.model_dump_json(indent=2)}\n\n"
                        f"Question: {question}"
                    ),
                },
            ],
            temperature=0,
        )
        return response.choices[0].message.content or "", False
    except OpenAIError:
        return mock_chat_answer(question, extraction), True


def mock_chat_answer(question: str, extraction: ClinicalExtraction) -> str:
    q = question.lower()
    if "mutation" in q or "biomarker" in q or "molecular" in q:
        values = [
            f"{item.biomarker}: {item.result}"
            for item in extraction.biomarker_molecular_findings
        ]
        return "Actionable/molecular findings in the extracted record: " + "; ".join(values)
    if "medication" in q or "meds" in q:
        values = [f"{item.name} ({item.status})" for item in extraction.medications]
        return "Medications in the extracted record: " + "; ".join(values)
    if "lab" in q or "abnormal" in q:
        values = [f"{item.test}: {item.value} ({item.interpretation})" for item in extraction.abnormal_labs]
        return "Abnormal labs in the extracted record: " + "; ".join(values)
    if "trial" in q or "eligibility" in q:
        flags = extraction.clinical_trial_eligibility_flags
        return (
            "Trial flags: "
            f"confirmed cancer diagnosis={flags.has_confirmed_cancer_diagnosis}; "
            f"actionable biomarker={flags.has_actionable_biomarker}; "
            f"adequate performance status={flags.has_adequate_performance_status}; "
            f"active infection={flags.has_active_infection}; "
            f"manual review={flags.needs_manual_review}. "
            f"Rationale: {'; '.join(flags.rationale)}"
        )
    if "missing" in q:
        return "Missing information: " + "; ".join(extraction.missing_information)
    return "That information is missing from the extracted record or is not covered by the mock chat rules."
