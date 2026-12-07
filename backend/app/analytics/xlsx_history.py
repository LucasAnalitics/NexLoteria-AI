"""Convert a reviewed XLSX to canonical CSV; operator supplies exact column names.

Requires openpyxl. Does not download files, execute macros or trust formula cells.
"""
import argparse
import csv
import hashlib
import io
from datetime import date, datetime
from pathlib import Path
from zipfile import BadZipFile, ZipFile
import unicodedata

from app.analytics.history import parse_history
from app.analytics.probability import MODALITIES


MAX_UPLOAD_BYTES = 5_000_000
MAX_EXPANDED_BYTES = 60_000_000


def _normalize(value: object) -> str:
    return "".join(ch for ch in unicodedata.normalize("NFKD", str(value).casefold())
                   if ch.isascii() and ch.isalnum())


def _caixa_headers(headers: tuple, draw: int) -> list[str]:
    aliases = [{"concurso"}, {"data", "datasorteio", "datadosorteio"}]
    aliases += [{f"bola{i}", f"dezena{i}", f"b{i}"} for i in range(1, draw + 1)]
    numbered = [
        _normalize(h) for h in headers if isinstance(h, str)
        and any(_normalize(h).startswith(prefix) and _normalize(h)[len(prefix):].isdigit()
                for prefix in ("bola", "dezena", "b"))
    ]
    if len(numbered) != draw:
        raise ValueError("Número de colunas de dezenas incompatível com a modalidade")
    selected = []
    for options in aliases:
        matches = [h for h in headers if isinstance(h, str) and _normalize(h) in options]
        if len(matches) != 1:
            raise ValueError("Cabeçalhos Caixa ausentes ou ambíguos na primeira linha")
        selected.append(matches[0])
    return selected


def convert_caixa(raw: bytes, modality: str, source_url: str) -> bytes:
    """Convert a bounded, user-supplied XLSX; never download or persist."""
    if len(raw) > MAX_UPLOAD_BYTES:
        raise ValueError("Planilha excede 5 MB")
    try:
        with ZipFile(io.BytesIO(raw)) as archive:
            members = archive.infolist()
            names = [m.filename for m in members]
            if (len(members) > 2000 or len(set(names)) != len(names)
                    or sum(m.file_size for m in members) > MAX_EXPANDED_BYTES
                    or any(m.flag_bits & 1 or "vbaproject" in m.filename.lower() for m in members)
                    or "[Content_Types].xml" not in names):
                raise ValueError("Estrutura XLSX não aceita")
        return convert(raw, modality, source_url, None, None, [])
    except BadZipFile as exc:
        raise ValueError("Arquivo XLSX inválido") from exc


def convert(raw: bytes, modality: str, source_url: str, contest_header: str | None,
            date_header: str | None, number_headers: list[str], sheet: str | None = None) -> bytes:
    from openpyxl import load_workbook

    rules = MODALITIES[modality]
    selected = [contest_header, date_header, *number_headers]
    auto = contest_header is None and date_header is None and not number_headers
    if not auto and (len(number_headers) != rules.draw or len(set(selected)) != len(selected)):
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
        width = ws.max_column
        ws.reset_dimensions()
        rows = ws.iter_rows(max_col=width, values_only=True)
        headers = next(rows, ())
        if auto:
            selected = _caixa_headers(headers, rules.draw)
        if any(headers.count(h) != 1 for h in selected):
            raise ValueError("Cabeçalhos não encontrados ou duplicados")
        indexes = [headers.index(h) for h in selected]
        seen = set()
        for n, row in enumerate(rows, 2):
            if n > 10001:
                raise ValueError("Planilha excede 10.000 concursos")
            if all(v is None for v in row):
                continue
            cells = [row[i] for i in indexes]
            if any(isinstance(v, str) and v.startswith("=") for v in cells):
                raise ValueError(f"Linha {n}: fórmulas não aceitas")
            contest, drawn, *numbers = cells
            if auto:
                key = int(str(contest))
                if key in seen:
                    raise ValueError(f"Linha {n}: concurso duplicado")
                seen.add(key)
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
