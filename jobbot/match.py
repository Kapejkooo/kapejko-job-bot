"""Score every job against the CV and the user's filters. Highest score = best fit."""
from .textutil import BM25, tokens


def apply_filters(jobs, must=(), exclude=(), seen=()):
    must = [m.lower() for m in must if m.strip()]
    exclude = [x.lower() for x in exclude if x.strip()]
    out, keys = [], set(seen)
    for j in jobs:
        if j.key in keys:
            continue
        hay = (j.title + " " + j.text + " " + j.company).lower()
        if exclude and any(x in hay for x in exclude):
            continue
        if must and not any(m in hay for m in must):
            continue
        keys.add(j.key)
        out.append(j)
    return out


def rank(jobs, cv_text, wishes=(), min_score=0.0):
    """CV words and wished job titles are the query; each job is a document.
    Wishes count three times as much as the CV, so 'Softwareentwickler' beats a random CV word."""
    if not jobs:
        return []
    bm = BM25([j.title + " " + j.title + " " + j.text for j in jobs])
    cv_q = tokens(cv_text)
    wish_q = tokens(" ".join(wishes))
    raw = []
    for i, j in enumerate(jobs):
        s = bm.score(cv_q, i) + 3 * bm.score(wish_q, i)
        jt = set(tokens(j.title + " " + j.text))
        j.why = [w for w in dict.fromkeys(wish_q + cv_q) if w in jt][:6]
        raw.append(s)
    top = max(raw) or 1.0
    for j, s in zip(jobs, raw):
        j.score = round(100 * s / top)
    return sorted([j for j in jobs if j.score >= min_score], key=lambda j: -j.score)
