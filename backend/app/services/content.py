"""Shared helpers for the content pipeline: automated checks, critic pass and chunking."""
import json
import re

from sqlalchemy.orm import Session

from . import llm

MAX_GRADE_LEVEL = 10.0

BANNED_PATTERNS = {
    "cure/treat claim": r"\b(cures?|treats?|heals?)\b[^.]{0,40}\b(disease|diabetes|cancer|injur\w+|depression)\b",
    "guaranteed result": r"\bguarantee[sd]?\b",
    "spot reduction": r"\bspot[- ]reduc\w+",
    "detox claim": r"\bdetox\w*",
    "push through pain": r"\b(push|power) through (the )?pain\b|\bno pain,? no gain\b",
    "crash diet": r"\b(crash|starvation) diet",
    "specific weight-loss promise": r"\blose \d+\s?(kg|lbs?|pounds)\b",
}


def _syllables(word: str) -> int:
    word = re.sub(r"[^a-z]", "", word.lower())
    if not word:
        return 0
    groups = re.findall(r"[aeiouy]+", word)
    count = len(groups) - (1 if word.endswith("e") and len(groups) > 1 else 0)
    return max(count, 1)


def reading_grade(text: str) -> float:
    """Flesch-Kincaid grade level."""
    sentences = [s for s in re.split(r"[.!?]+\s", text) if s.strip()]
    words = re.findall(r"[A-Za-z']+", text)
    if not sentences or not words:
        return 0.0
    syllables = sum(_syllables(w) for w in words)
    return 0.39 * len(words) / len(sentences) + 11.8 * syllables / len(words) - 15.59


def check_text(text: str, *, max_grade: float = MAX_GRADE_LEVEL) -> dict:
    banned = [name for name, pat in BANNED_PATTERNS.items() if re.search(pat, text, re.I)]
    grade = round(reading_grade(text), 1)
    issues = [f"banned claim: {b}" for b in banned]
    if grade > max_grade:
        issues.append(f"reading grade {grade} exceeds {max_grade}")
    return {"grade": grade, "banned": banned, "issues": issues}


def critic(db: Session, *, kind: str, draft: str, reference: str) -> dict:
    """LLM review of a draft against its reference text. Returns {"ok": bool, "issues": [...]}."""
    prompt = (
        f"You are a strict reviewer of beginner fitness {kind} content. Compare the DRAFT to the REFERENCE. "
        "Flag: claims not supported by the reference, medical or diagnostic advice, unsafe guidance, "
        "encouraging users to push through pain, and jargon unexplained for a beginner. "
        'Reply as JSON: {"ok": true|false, "issues": ["..."]}. ok is false if any issue is serious.'
    )
    out = llm.chat(
        db,
        [
            {"role": "system", "content": prompt},
            {"role": "user", "content": f"REFERENCE:\n{reference[:6000]}\n\nDRAFT:\n{draft}"},
        ],
        purpose="content_critic",
        json_mode=True,
        temperature=0,
    )
    data = json.loads(out)
    return {"ok": bool(data.get("ok")), "issues": [str(i) for i in data.get("issues", [])]}


def chunk_text(text: str, max_chars: int = 900) -> list[str]:
    """Paragraph-based chunks; long paragraphs are split on sentence boundaries."""
    chunks: list[str] = []
    current = ""
    for para in (p.strip() for p in text.split("\n\n")):
        if not para:
            continue
        pieces = [para] if len(para) <= max_chars else re.split(r"(?<=[.!?])\s+", para)
        for piece in pieces:
            if current and len(current) + len(piece) + 2 > max_chars:
                chunks.append(current)
                current = piece
            else:
                current = f"{current}\n\n{piece}" if current else piece
    if current:
        chunks.append(current)
    return chunks
