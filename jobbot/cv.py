"""Read the CV (PDF, DOCX or TXT) and cut it into small pieces that can be searched."""
import re
from pathlib import Path


def read_cv(path):
    p = Path(path)
    ext = p.suffix.lower()
    if ext == ".pdf":
        from pypdf import PdfReader
        return "\n".join((page.extract_text() or "") for page in PdfReader(str(p)).pages)
    if ext == ".docx":
        import docx
        d = docx.Document(str(p))
        return "\n".join(par.text for par in d.paragraphs)
    return p.read_text(encoding="utf-8", errors="ignore")


def chunks(text, min_len=25):
    """One chunk per bullet / line / sentence – these are the facts the writer can pick from."""
    parts = []
    for line in re.split(r"[\n•▪●◦•]+", text or ""):
        line = " ".join(line.split())
        if len(line) < min_len:
            continue
        if len(line) > 260:                                   # long paragraph: split into sentences
            parts += [s.strip() for s in re.split(r"(?<=[.!?])\s+", line) if len(s.strip()) >= min_len]
        else:
            parts.append(line)
    seen, out = set(), []
    for c in parts:
        if c.lower() not in seen:
            seen.add(c.lower())
            out.append(c)
    return out


def guess_name(text):
    for line in (text or "").splitlines()[:6]:
        line = line.strip()
        if 2 <= len(line.split()) <= 4 and all(w[:1].isupper() for w in line.split() if w.isalpha()) and not any(ch.isdigit() for ch in line):
            return line.title() if line.isupper() else line
    return ""
