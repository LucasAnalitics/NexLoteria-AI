"""Read-only reconciliation; uploaded source identity is not authenticated."""


def compare_reference(records, stored):
    matches = 0
    missing = []
    divergent = []
    for record in records:
        key = (record.modality, record.contest)
        row = stored.get(key)
        identity = {"modality": record.modality, "contest": record.contest}
        if row is None:
            missing.append(identity)
            continue
        fields = []
        if row.drawn_on != record.drawn_on:
            fields.append("data")
        if sorted(row.numbers) != sorted(record.numbers):
            fields.append("dezenas")
        if fields:
            divergent.append({**identity, "fields": fields})
        else:
            matches += 1
    return {"reference_count": len(records), "matched": matches,
            "missing": missing, "divergent": divergent,
            "officially_verified": False}
