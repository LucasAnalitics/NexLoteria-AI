"""Convert a reviewed XLSX to canonical CSV; operator supplies exact column names.

Requires openpyxl. Does not download files, execute macros or trust formula cells.
"""
import argparse
import csv
import hashlib
import io
from datetime import date, datetime
from pathlib import Path

from app.analytics.history import parse_history
from app.analytics.probability import MODALITIES


def convert(raw: bytes, modality: str, source_url: str, contest_header: str,
            date_header: str, number_headers: list[str], sheet: str | None = None) -> bytes:
    from openpyxl import load_workbook

    rules = MODALITIES[modality]
    selected = [contest_header, date_header, *number_headers]
    if len(number_headers) != rules.draw or len(set(selected)) != len(selected):
        raise ValueError("Mapeamento de colunas inválido")
    if len(raw) > 30_000_000:
        raise ValueError("Planilha excede 30 MB")
    book = load_workbook(io.BytesIO(raw), read_only=True, data_only=False, keep_links=False)
    out = io.StringIO(newline="")
    writer = csv.writer(out)
    writer.writerow(["modalidade", "concurso", "data", "dezenas"])
    try:
        ws = book[sheet] if sheet else book.active
        if ws is None or ws.max_row is None or ws.max_column is None or ws.max_row > 10001 or ws.max_column > 200:
            raise ValueError("Dimensões da planilha inválidas")
        rows = ws.iter_rows(values_only=True)
        headers = next(rows, ())
        if any(headers.count(h) != 1 for h in selected):
            raise ValueError("Cabeçalhos não encontrados ou duplicados")
        indexes = [headers.index(h) for h in selected]
        for n, row in enumerate(rows, 2):
            if all(v is None for v in row):
                continue
            cells = [row[i] for i in indexes]
            if any(isinstance(v, str) and v.startswith("=") for v in cells):
                raise ValueError(f"Linha {n}: fórmulas não aceitas")
            contest, drawn, *numbers = cells
            if isinstance(drawn, datetime):
                drawn = drawn.date()
            if isinstance(drawn, str):
                try:
                    drawn = datetime.strptime(drawn, "%d/%m/%Y").date()
                except ValueError:
                    drawn = date.fromisoformat(drawn)
            if not isinstance(drawn, date):
                raise ValueError(f"Linha {n}: data inválida")
            writer.writerow([modality, contest, drawn.isoformat(), " ".join(map(str, numbers))])
    finally:
        book.close()
    data = out.getvalue().encode("utf-8")
    parse_history(data, source_url)
    return data


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("xlsx", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--modality", choices=MODALITIES, required=True)
    parser.add_argument("--source-url", required=True)
    parser.add_argument("--contest-header", required=True)
    parser.add_argument("--date-header", required=True)
    parser.add_argument("--numbers", nargs="+", required=True)
    parser.add_argument("--sheet")
    args = parser.parse_args()
    raw = args.xlsx.read_bytes()
    data = convert(raw, args.modality, args.source_url, args.contest_header,
                   args.date_header, args.numbers, args.sheet)
    with args.output.open("xb") as f:
        f.write(data)
    print("SHA-256 XLSX:", hashlib.sha256(raw).hexdigest())
    print("SHA-256 CSV:", hashlib.sha256(data).hexdigest())


if __name__ == "__main__":
    main()
