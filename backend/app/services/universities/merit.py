"""Admission merit from a programme's official weighted formula."""

from typing import Any

from app.models.program import Program
from app.schemas.university import MeritCalculationResponse


def calculate_merit(program: Program, scores: dict[str, float]) -> MeritCalculationResponse:
    formula_data = program.merit_formula or {}
    components = formula_data.get("components", [])

    if not components:
        # Default baseline if formula is empty
        components = [
            {"key": "matric", "label": "Matric / O-Level", "weight": 0.10},
            {"key": "intermediate", "label": "Intermediate / FSc", "weight": 0.40},
            {"key": "entry_test", "label": "Entry Test", "weight": 0.50},
        ]

    calculated_merit = 0.0
    formula_used: list[dict[str, Any]] = []

    for comp in components:
        key = comp.get("key", "")
        label = comp.get("label", key)
        weight = float(comp.get("weight", 0.0))
        score = float(scores.get(key, 0.0))

        # Clamp score between 0 and 100
        score = max(0.0, min(100.0, score))
        contribution = score * weight
        calculated_merit += contribution

        formula_used.append(
            {
                "key": key,
                "label": label,
                "weight": weight,
                "weight_percent": f"{int(weight * 100)}%",
                "score_entered": score,
            }
        )

    return MeritCalculationResponse(
        program_id=program.id,
        program_name=program.name,
        calculated_merit=round(calculated_merit, 2),
        formula_used=formula_used,
        notes=formula_data.get("notes"),
        source_url=program.source_url,
    )
