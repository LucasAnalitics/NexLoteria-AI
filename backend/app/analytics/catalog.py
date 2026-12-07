"""Explicit capability registry: unsupported draw families never use the wrong model."""
from app.analytics.probability import MODALITIES

PLANNED = {
    "duplasena": ("Dupla Sena", "dois sorteios por concurso"),
    "supersete": ("Super Sete", "colunas posicionais"),
    "maismilionaria": ("+Milionária", "dezenas e trevos"),
    "federal": ("Federal", "bilhetes e derivações de prêmio"),
    "loteca": ("Loteca", "resultados esportivos"),
}


def catalog() -> list[dict]:
    data = [
        {
            "id": key, "label": rules.label,
            "status": "partial" if rules.scope != "dezenas" else "supported",
            "scope": rules.scope,
            "history": "numeric_only",
        }
        for key, rules in MODALITIES.items()
    ]
    data.extend({"id": key, "label": label, "status": "planned", "scope": scope, "history": "not_supported"}
                for key, (label, scope) in PLANNED.items())
    return data
