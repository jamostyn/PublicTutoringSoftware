"""Problem-file importers (scaffold).

When you upload a problem file, the app always copies it into the data folder
and creates a problem set for it. Then it tries to pull individual problems out
of the file with ``parse_problem_file``.

Understood formats:
  * Outline CSV (an assignment tracking sheet): first column lists a SECTION in caps
    (MATH, READING), then topic names, each followed by assignments such as
    "Easy 1", "Medium 2", "Hard 3". Only the first column is read -- any score
    columns in the sheet are ignored, so no student results are imported.
  * Table CSV with a header row (Number, Question, Answer, Topic, Difficulty...).
  * TXT, one problem per line.
To support another format, add a parser and register it in ``PARSERS``.

Every parser returns a list of dicts with any of these keys:
    section, topic, number, difficulty, prompt, answer
"""

from __future__ import annotations

import csv
import re
from pathlib import Path
from typing import Callable

FIELDS = ("section", "topic", "number", "difficulty", "prompt", "answer")

ASSIGNMENT_RE = re.compile(r"^(easy|medium|hard)\b\s*\d*", re.IGNORECASE)


def _is_section(cell: str) -> bool:
    letters = [c for c in cell if c.isalpha()]
    return bool(letters) and cell.upper() == cell and len(cell.split()) <= 3


def parse_outline_csv(path: Path) -> list[dict] | None:
    """Parse the section/topic/assignment outline. Returns None if it isn't one."""
    with open(path, newline="", encoding="utf-8-sig") as f:
        first_col = [(row[0] if row else "").strip() for row in csv.reader(f)]
    if sum(1 for c in first_col if ASSIGNMENT_RE.match(c)) < 3:
        return None
    section = topic = ""
    rows = []
    for cell in first_col:
        if not cell:
            continue
        m = ASSIGNMENT_RE.match(cell)
        if m:
            rows.append({"section": section, "topic": topic, "number": cell,
                         "difficulty": m.group(1).title()})
        elif _is_section(cell):
            section, topic = cell.title(), ""
        else:
            topic = cell
    return rows

# Column names we'll accept in a CSV header, mapped to our field names.
_ALIASES = {
    "number": "number", "no": "number", "#": "number", "problem": "number",
    "problem number": "number", "question number": "number", "question #": "number", "problem #": "number", "id": "number",
    "prompt": "prompt", "question": "prompt", "text": "prompt", "problem text": "prompt",
    "answer": "answer", "solution": "answer", "correct answer": "answer", "key": "answer",
    "topic": "topic", "skill": "topic", "category": "topic", "section": "topic",
    "difficulty": "difficulty", "level": "difficulty",
}


def parse_csv(path: Path) -> list[dict]:
    outline = parse_outline_csv(path)
    if outline is not None:
        return outline
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames:
            return []
        mapping = {}
        for col in reader.fieldnames:
            key = _ALIASES.get((col or "").strip().lower())
            if key and key not in mapping.values():
                mapping[col] = key
        rows = []
        for i, raw in enumerate(reader, start=1):
            row = {field: "" for field in FIELDS}
            for col, field in mapping.items():
                row[field] = (raw.get(col) or "").strip()
            if not row["number"]:
                row["number"] = str(i)
            if any(row[f] for f in ("prompt", "answer", "topic")) or mapping:
                rows.append(row)
        return rows


def parse_txt(path: Path) -> list[dict]:
    """One problem per non-blank line. Very basic placeholder."""
    text = Path(path).read_text(encoding="utf-8", errors="replace")
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    return [{"number": str(i), "prompt": ln} for i, ln in enumerate(lines, start=1)]


PARSERS: dict[str, Callable[[Path], list[dict]]] = {
    ".csv": parse_csv,
    ".txt": parse_txt,
}


def parse_problem_file(path: Path) -> tuple[list[dict], str]:
    """Return (problems, message). Unknown formats return no problems, not an error."""
    path = Path(path)
    parser = PARSERS.get(path.suffix.lower())
    if parser is None:
        return [], (f"The file was saved, but '{path.suffix}' files can't be read into "
                    "individual problems yet. You can add problems by hand for now.")
    try:
        rows = parser(path)
    except Exception as exc:  # keep the upload even if parsing fails
        return [], f"The file was saved, but reading problems from it failed: {exc}"
    topics = {(r.get("section", ""), r.get("topic", "")) for r in rows if r.get("topic")}
    extra = f" across {len(topics)} topic(s)" if topics else ""
    return rows, f"Imported {len(rows)} assignment(s)/problem(s){extra} from the file."
