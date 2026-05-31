from datetime import date
from typing import Any, Optional

from backend.models import (
    Allergy,
    Diagnosis,
    DiagnosticReportSummary,
    FHIRBundle,
    Medication,
    ParsedPatientData,
    PatientDemographics,
)


def parse_fhir_bundle(bundle: FHIRBundle) -> ParsedPatientData:
    patient = bundle.patient
    demographics = PatientDemographics(
        name=_human_name(patient.get("name", [])),
        birth_date=patient.get("birthDate"),
        sex=patient.get("gender"),
        mrn=_identifier_value(patient.get("identifier", []), "MR"),
        age=_age_from_birth_date(patient.get("birthDate")),
    )

    return ParsedPatientData(
        patient_demographics=demographics,
        diagnoses=[_parse_condition(e["resource"]) for e in _entries(bundle.conditions)],
        medications=[_parse_medication(e["resource"]) for e in _entries(bundle.medications)],
        allergies=[_parse_allergy(e["resource"]) for e in _entries(bundle.allergies)],
        observations=[_parse_observation(e["resource"]) for e in _entries(bundle.observations)],
        diagnostic_reports=[
            _parse_diagnostic_report(e["resource"]) for e in _entries(bundle.diagnostic_reports)
        ],
        clinical_note=_clinical_note_text(bundle.clinical_note),
    )


def normalize_fhir_to_clinical_text(bundle: FHIRBundle) -> str:
    parsed = parse_fhir_bundle(bundle)
    demographics = parsed.patient_demographics

    sections = [
        "Synthetic demo only. Not for clinical use.",
        (
            f"Patient: {demographics.name}; DOB: {demographics.birth_date}; "
            f"Age: {demographics.age}; Sex: {demographics.sex}; MRN: {demographics.mrn}"
        ),
        _lines("Conditions", [_diagnosis_line(item) for item in parsed.diagnoses]),
        _lines("Observations", [_observation_line(item) for item in parsed.observations]),
        _lines("Medications", [_medication_line(item) for item in parsed.medications]),
        _lines("Allergies", [_allergy_line(item) for item in parsed.allergies]),
        _lines("Diagnostic Reports", [_report_line(item) for item in parsed.diagnostic_reports]),
        f"Clinical Note:\n{parsed.clinical_note}",
    ]
    return "\n\n".join(section for section in sections if section)


def _entries(bundle: dict[str, Any]) -> list[dict[str, Any]]:
    return bundle.get("entry", [])


def _parse_condition(resource: dict[str, Any]) -> Diagnosis:
    return Diagnosis(
        condition=_code_text(resource.get("code", {})),
        status=resource.get("clinicalStatus", {}).get("coding", [{}])[0].get("code"),
        onset_date=resource.get("onsetDateTime") or resource.get("recordedDate"),
        evidence=resource.get("verificationStatus", {}).get("coding", [{}])[0].get("display"),
    )


def _parse_medication(resource: dict[str, Any]) -> Medication:
    dosage = resource.get("dosageInstruction", [{}])[0]
    dose = dosage.get("doseAndRate", [{}])[0].get("doseQuantity", {})
    dose_text = f"{dose.get('value', '')} {dose.get('unit', '')}".strip() or None
    return Medication(
        name=_code_text(resource.get("medicationCodeableConcept", {})),
        dose=dose_text,
        route=_code_text(dosage.get("route", {})),
        frequency=dosage.get("timing", {}).get("code", {}).get("text") or dosage.get("text"),
        status=resource.get("status"),
    )


def _parse_allergy(resource: dict[str, Any]) -> Allergy:
    reactions = resource.get("reaction") or [{}]
    reaction = reactions[0]
    return Allergy(
        substance=_code_text(resource.get("code", {})),
        reaction=_code_text(reaction.get("manifestation", [{}])[0]),
        severity=reaction.get("severity"),
    )


def _parse_observation(resource: dict[str, Any]) -> dict[str, Any]:
    reference = resource.get("referenceRange", [{}])[0]
    low = reference.get("low", {}).get("value")
    high = reference.get("high", {}).get("value")
    unit = reference.get("high", {}).get("unit") or resource.get("valueQuantity", {}).get("unit")
    ref_text = f"{low}-{high} {unit}".strip() if low is not None or high is not None else None
    return {
        "test": _code_text(resource.get("code", {})),
        "value": _value_text(resource),
        "date": resource.get("effectiveDateTime"),
        "reference_range": ref_text,
        "interpretation": resource.get("interpretation", [{}])[0]
        .get("coding", [{}])[0]
        .get("display")
        or resource.get("interpretation", [{}])[0].get("coding", [{}])[0].get("code"),
    }


def _parse_diagnostic_report(resource: dict[str, Any]) -> DiagnosticReportSummary:
    return DiagnosticReportSummary(
        name=_code_text(resource.get("code", {})),
        date=resource.get("effectiveDateTime"),
        conclusion=resource.get("conclusion"),
    )


def _diagnosis_line(item: Diagnosis) -> str:
    return f"{item.condition}; status={item.status}; onset={item.onset_date}; evidence={item.evidence}"


def _medication_line(item: Medication) -> str:
    return (
        f"{item.name}; dose={item.dose}; route={item.route}; "
        f"frequency={item.frequency}; status={item.status}"
    )


def _allergy_line(item: Allergy) -> str:
    return f"{item.substance}; reaction={item.reaction}; severity={item.severity}"


def _observation_line(item: dict[str, Any]) -> str:
    return (
        f"{item['test']}: {item['value']}; date={item.get('date')}; "
        f"reference={item.get('reference_range')}; interpretation={item.get('interpretation')}"
    )


def _report_line(item: DiagnosticReportSummary) -> str:
    return f"{item.name}; date={item.date}; conclusion={item.conclusion}"


def _lines(title: str, values: list[str]) -> str:
    clean = [value for value in values if value]
    return f"{title}:\n" + "\n".join(f"- {value}" for value in clean) if clean else ""


def _clinical_note_text(note: dict[str, Any]) -> str:
    if note.get("resourceType") == "DocumentReference":
        attachment = note.get("content", [{}])[0].get("attachment", {})
        return attachment.get("data") or attachment.get("text") or ""
    return note.get("text", "")


def _human_name(names: list[dict[str, Any]]) -> str:
    if not names:
        return "Unknown"
    name = names[0]
    return f"{' '.join(name.get('given', []))} {name.get('family', '')}".strip()


def _identifier_value(identifiers: list[dict[str, Any]], code: str) -> Optional[str]:
    for identifier in identifiers:
        coding = identifier.get("type", {}).get("coding", [{}])[0]
        if coding.get("code") == code:
            return identifier.get("value")
    return identifiers[0].get("value") if identifiers else None


def _code_text(codeable: dict[str, Any]) -> str:
    return codeable.get("text") or codeable.get("coding", [{}])[0].get("display") or "Unknown"


def _value_text(resource: dict[str, Any]) -> str:
    if "valueQuantity" in resource:
        value = resource["valueQuantity"]
        return f"{value.get('value')} {value.get('unit')}".strip()
    if "valueCodeableConcept" in resource:
        return _code_text(resource["valueCodeableConcept"])
    if "valueString" in resource:
        return resource["valueString"]
    return "not provided"


def _age_from_birth_date(birth_date: Optional[str]) -> Optional[int]:
    if not birth_date:
        return None
    try:
        born = date.fromisoformat(birth_date)
        today = date.today()
        return today.year - born.year - ((today.month, today.day) < (born.month, born.day))
    except ValueError:
        return None
