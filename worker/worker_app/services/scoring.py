from app.models.enums import UrgencyEnum

KEYWORD_WEIGHTS = {
    "abus": 25,
    "violence": 20,
    "agression": 20,
    "harcelement": 15,
    "suicide": 35,
    "menace": 20,
    "maltraitance": 30,
    "negligence": 15,
}

URGENCY_BASE = {
    UrgencyEnum.LOW: 10,
    UrgencyEnum.MEDIUM: 30,
    UrgencyEnum.HIGH: 50,
    UrgencyEnum.CRITICAL: 70,
}


def compute_severity(incident_type: str, urgency: UrgencyEnum, redacted_text: str, historical_count: int) -> int:
    score = URGENCY_BASE.get(urgency, 0)
    normalized = f"{incident_type} {redacted_text}".lower()
    for keyword, weight in KEYWORD_WEIGHTS.items():
        if keyword in normalized:
            score += weight

    if historical_count >= 3:
        score += 15
    elif historical_count >= 1:
        score += 8

    return min(score, 100)


def priority_label(score: int) -> str:
    if score >= 85:
        return "CRITICAL"
    if score >= 65:
        return "HIGH"
    if score >= 35:
        return "MEDIUM"
    return "LOW"


def suggested_actions(score: int) -> list[str]:
    if score >= 85:
        return [
            "Escalade immediate au safeguarding et directeur village",
            "Evaluation clinique urgente < 2h",
            "Surveillance renforcee de l'enfant",
        ]
    if score >= 65:
        return [
            "Assignation prioritaire psychologue",
            "Fiche initiale + DPE brouillon en moins de 12h",
            "Informer directeur village",
        ]
    if score >= 35:
        return [
            "Triage sous 24h",
            "Planifier evaluation sociale",
        ]
    return ["Suivi standard", "Reevaluation si nouveaux signaux"]
