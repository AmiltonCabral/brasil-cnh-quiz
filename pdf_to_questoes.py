#!/usr/bin/env python3
"""Extrai questões do PDF 'Banco Nacional de Questões' para questoes.json."""
import json
import re
import sys
from pathlib import Path

from pypdf import PdfReader

BASE = Path(__file__).resolve().parent
OUT = BASE / "questoes.json"


def find_pdf() -> Path:
    for p in BASE.iterdir():
        if p.suffix.lower() == ".pdf" and "Banco" in p.name and "Quest" in p.name:
            return p
    for p in BASE.iterdir():
        if p.suffix.lower() == ".pdf":
            return p
    raise FileNotFoundError(f"Nenhum PDF encontrado em {BASE}")


def pdf_to_text(path: Path) -> str:
    reader = PdfReader(str(path))
    parts: list[str] = []
    for i, page in enumerate(reader.pages):
        t = page.extract_text() or ""
        parts.append(f"\n--- PAGE {i + 1} ---\n{t}")
    return "".join(parts)

SKIP_LINE_PREFIXES = (
    "--- PAGE ",
    "CNH do Brasil",
    "MÓDULO ",
    "PARTE ",
    "BANCO NACIONAL DE",
    " QUESTÕES",
    " Versão ",
)

BULLET_RE = re.compile(
    r"^\s*●\s*\((Fácil|Intermediário|Difícil)\)\s*\d+\.\s*(.*)$"
)
CODIGO_RE = re.compile(r"^Código da placa:\s*(.+)\s*$")
CORRETA_START = "Alternativa correta:"
COMENT_START = "Comentário:"
INCORRETAS_HEADER = "Respostas incorretas:"


def clean_lines(raw: str) -> list[str]:
    lines = raw.splitlines()
    out = []
    for line in lines:
        s = line.rstrip()
        if not s.strip():
            continue
        if s.strip().startswith("--- PAGE ") and s.strip().endswith(" ---"):
            continue
        if any(s.startswith(p) for p in SKIP_LINE_PREFIXES):
            continue
        out.append(s)
    return out


def join_space(parts: list[str]) -> str:
    return re.sub(r"\s+", " ", " ".join(p.strip() for p in parts if p.strip())).strip()


def parse_questions(lines: list[str]) -> list[dict]:
    questions: list[dict] = []
    i = 0
    n = len(lines)

    while i < n:
        m = BULLET_RE.match(lines[i])
        if not m:
            i += 1
            continue

        dificuldade = m.group(1)
        pergunta_parts = [m.group(2)]
        i += 1
        codigo_placa = None

        while i < n:
            line = lines[i]
            if BULLET_RE.match(line):
                break
            if line.startswith(CORRETA_START):
                break
            if line.startswith("Código da placa:"):
                cm = CODIGO_RE.match(line)
                codigo_placa = cm.group(1).strip() if cm else line.split(":", 1)[1].strip()
                i += 1
                continue
            pergunta_parts.append(line)
            i += 1

        pergunta = join_space(pergunta_parts)

        if i >= n or not lines[i].startswith(CORRETA_START):
            # PDF quebrou entre pergunta e correta; consumir até achar
            while i < n and not lines[i].startswith(CORRETA_START):
                if BULLET_RE.match(lines[i]):
                    break
                i += 1
            if i >= n or not lines[i].startswith(CORRETA_START):
                i += 1
                continue

        correta_parts = [lines[i][len(CORRETA_START) :].strip()]
        i += 1
        while i < n:
            if "✓" in correta_parts[-1] or (
                len(correta_parts) > 1 and "✓" in "".join(correta_parts)
            ):
                break
            nxt = lines[i]
            if BULLET_RE.match(nxt) or nxt.startswith(COMENT_START) or nxt.startswith(INCORRETAS_HEADER):
                break
            if nxt.startswith(CORRETA_START):
                break
            if nxt.startswith("Código da placa:"):
                break
            correta_parts.append(nxt.strip())
            i += 1

        correta = join_space(correta_parts)
        correta = correta.replace("✓", "").strip()

        if i >= n or not lines[i].startswith(COMENT_START):
            while i < n and not lines[i].startswith(COMENT_START):
                if BULLET_RE.match(lines[i]):
                    break
                i += 1

        if i >= n:
            break

        comentario_parts = [lines[i][len(COMENT_START) :].strip()]
        i += 1
        while i < n:
            nxt = lines[i]
            if nxt.startswith(INCORRETAS_HEADER):
                break
            if BULLET_RE.match(nxt):
                break
            if nxt.startswith(CORRETA_START) or nxt.startswith("Código da placa:"):
                break
            comentario_parts.append(nxt.strip())
            i += 1

        comentario = join_space(comentario_parts)

        incorretas: list[str] = []
        if i < n and lines[i].startswith(INCORRETAS_HEADER):
            i += 1
        while i < n:
            nxt = lines[i]
            if BULLET_RE.match(nxt):
                break
            if nxt.startswith(CORRETA_START) or nxt.startswith(COMENT_START) or nxt.startswith("Código da placa:"):
                break
            if nxt.startswith(INCORRETAS_HEADER):
                break
            im = re.match(r"^\s*✗\s*(.*)$", nxt)
            if im:
                incorretas.append(im.group(1).strip())
            elif incorretas:
                incorretas[-1] = join_space([incorretas[-1], nxt.strip()])
            i += 1

        questions.append(
            {
                "dificuldade": dificuldade,
                "pergunta": pergunta,
                "codigo_placa": codigo_placa,
                "correta": correta,
                "comentario": comentario,
                "incorretas": incorretas,
            }
        )

    return questions


def main() -> None:
    pdf_path = find_pdf()
    raw = pdf_to_text(pdf_path)
    lines = clean_lines(raw)
    qs = parse_questions(lines)

    bad = [q for q in qs if len(q["incorretas"]) != 3]
    if bad:
        print(f"Aviso: {len(bad)} questões sem exatamente 3 incorretas", file=sys.stderr)

    out_list = []
    for idx, q in enumerate(qs, start=1):
        out_list.append(
            {
                "id": idx,
                "dificuldade": q["dificuldade"],
                "pergunta": q["pergunta"],
                "codigo_placa": q["codigo_placa"],
                "correta": q["correta"],
                "incorretas": q["incorretas"],
                "comentario": q["comentario"],
            }
        )

    OUT.write_text(json.dumps(out_list, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Escrito {len(out_list)} questões em {OUT}")


if __name__ == "__main__":
    main()
