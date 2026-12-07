"""Validate canonical historical contest records before persistence."""
import csv
import hashlib
import io
from dataclasses import dataclass
from datetime import date
from urllib.parse import urlparse

from app.analytics.probability import MODALITIES


@dataclass(frozen=True)
class DrawRecord:
    modality: str
    contest: int
    drawn_on: date
    numbers: tuple[int, ...]
    source_url: str
    source_sha256: str


def parse_history(raw: bytes, source_url: str) -> list[DrawRecord]:
    """Canonical CSV: modalidade,concurso,data,dezenas; dates ISO, numbers spaces."""
    source = urlparse(source_url)
    if (source.scheme != "https" or not source.hostname or source.username
            or source.password or len(source_url) > 2048):
        raise ValueError("Informe uma URL HTTPS de origem, sem credenciais")
    digest = hashlib.sha256(raw).hexdigest()
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")), strict=True)
    if reader.fieldnames != ["modalidade", "concurso", "data", "dezenas"]:
        raise ValueError("Cabeçalho CSV inválido")
    records: dict[tuple[str, int], DrawRecord] = {}
    for row in reader:
        try:
            if None in row or any(value is None for value in row.values()):
                raise ValueError("colunas inválidas")
            modality = row["modalidade"].strip().lower()
            rules = MODALITIES[modality]
            contest = int(row["concurso"])
            drawn_on = date.fromisoformat(row["data"])
            if not 0 < contest <= 2_147_483_647 or drawn_on > date.today():
                raise ValueError("concurso ou data inválida")
            numbers = tuple(sorted(map(int, row["dezenas"].split())))
            if len(numbers) != rules.draw or len(set(numbers)) != rules.draw:
                raise ValueError("quantidade incorreta ou dezenas repetidas")
            if not all(n in rules.number_range for n in numbers):
                raise ValueError("dezena fora do intervalo")
            record = DrawRecord(modality, contest, drawn_on, numbers, source_url, digest)
            key = (modality, contest)
            if key in records and records[key] != record:
                raise ValueError("concurso duplicado com dados divergentes")
            records[key] = record
        except (ValueError, KeyError, TypeError) as exc:
            raise ValueError(f"Linha {reader.line_num}: {exc}") from exc
    if not records:
        raise ValueError("Arquivo sem concursos")
    return list(records.values())
