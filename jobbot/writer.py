"""Anschreiben / cover letter writer.

builtin  = offline RAG: the job text is the query, BM25 picks the best-fitting CV facts, a template turns
           them into a letter. No internet, no key, free.
openai / gemini / claude = the same retrieved facts + the job go to the AI you chose, with your own API key.
           The AI is told to use ONLY those facts, so it does not invent experience."""
import json
import urllib.request
from datetime import date

from .cv import chunks
from .textutil import BM25

TONES = {"formal": ("sachlich und professionell", "formal and professional"),
         "friendly": ("freundlich und motiviert", "friendly and motivated"),
         "short": ("knapp und direkt", "short and direct")}
LENGTHS = {"short": 180, "medium": 280, "long": 380}


def retrieve(cv_text, job_text, k=5):
    parts = chunks(cv_text)
    if not parts:
        return []
    bm = BM25(parts)
    hits = [parts[i] for i, s in bm.top(job_text, k) if s > 0]
    return hits or parts[:k]


def _sentence(fact):
    f = fact.strip().rstrip(".;,")
    return f[0].upper() + f[1:] + "." if f else ""


def builtin(job, cv_text, name="", lang="de", tone="formal", length="medium"):
    facts = retrieve(cv_text, job.title + " " + job.text, k={"short": 3, "medium": 4, "long": 6}[length])
    today = date.today().strftime("%d.%m.%Y")
    company = job.company or ("Ihr Unternehmen" if lang == "de" else "your company")
    if lang == "de":
        opener = {"formal": f"mit großem Interesse habe ich Ihre Stellenanzeige „{job.title}“ gelesen und bewerbe mich hiermit bei {company}.",
                  "friendly": f"Ihre Stelle „{job.title}“ hat mich sofort angesprochen – deshalb bewerbe ich mich sehr gern bei {company}.",
                  "short": f"hiermit bewerbe ich mich als „{job.title}“ bei {company}."}[tone]
        mid = "Was ich mitbringe:"
        close = ("Ich arbeite mich schnell in neue Themen ein und freue mich darauf, mein Wissen bei Ihnen einzubringen. "
                 "Über eine Einladung zu einem persönlichen Gespräch freue ich mich sehr.")
        return (f"{today}\n\nBewerbung als {job.title}\n\nSehr geehrte Damen und Herren,\n\n{opener}\n\n{mid}\n"
                + "\n".join("• " + _sentence(f) for f in facts)
                + f"\n\n{close}\n\nMit freundlichen Grüßen\n{name}")
    opener = {"formal": f"I read your job posting “{job.title}” with great interest and would like to apply at {company}.",
              "friendly": f"Your opening “{job.title}” caught my eye right away, so I am happy to apply at {company}.",
              "short": f"I am applying for the position “{job.title}” at {company}."}[tone]
    return (f"{today}\n\nApplication: {job.title}\n\nDear Hiring Team,\n\n{opener}\n\nWhat I bring:\n"
            + "\n".join("• " + _sentence(f) for f in facts)
            + "\n\nI learn new topics quickly and would love to bring my skills to your team. I look forward to hearing from you."
            + f"\n\nKind regards\n{name}")


def prompt(job, cv_text, name, lang, tone, length):
    facts = retrieve(cv_text, job.title + " " + job.text, k=8)
    l = 0 if lang == "de" else 1
    return (("Schreibe ein Anschreiben auf Deutsch." if lang == "de" else "Write a cover letter in English.")
            + f" Ton: {TONES[tone][l]}. Länge: etwa {LENGTHS[length]} Wörter."
            + " Verwende NUR die folgenden Fakten aus dem Lebenslauf, erfinde nichts dazu. Keine Platzhalter in eckigen Klammern."
            + f"\n\nStelle: {job.title}\nFirma: {job.company}\nOrt: {job.place}\nInfos: {job.text}\n\nFakten aus dem Lebenslauf:\n- "
            + "\n- ".join(facts) + f"\n\nName des Bewerbers: {name}\nNur den Brieftext ausgeben.")


def _post(url, headers, body, timeout=60):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json", **headers})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def ask_ai(provider, model, key, text):
    if provider == "openai":
        d = _post("https://api.openai.com/v1/chat/completions", {"Authorization": "Bearer " + key},
                  {"model": model, "messages": [{"role": "user", "content": text}]})
        return d["choices"][0]["message"]["content"].strip()
    if provider == "gemini":
        d = _post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent", {"x-goog-api-key": key},
                  {"contents": [{"role": "user", "parts": [{"text": text}]}]})
        return "".join(p.get("text", "") for p in d["candidates"][0]["content"]["parts"]).strip()
    if provider == "claude":
        d = _post("https://api.anthropic.com/v1/messages", {"x-api-key": key, "anthropic-version": "2023-06-01"},
                  {"model": model, "max_tokens": 1500, "messages": [{"role": "user", "content": text}]})
        return "".join(b.get("text", "") for b in d["content"] if b.get("type") == "text").strip()
    raise ValueError(provider)


def write(job, cv_text, name="", lang="de", tone="formal", length="medium", provider="builtin", model="", key=""):
    if provider == "builtin" or not key:
        return builtin(job, cv_text, name, lang, tone, length)
    return ask_ai(provider, model, key, prompt(job, cv_text, name, lang, tone, length))


def save_docx(text, path):
    import docx
    d = docx.Document()
    for para in text.split("\n"):
        d.add_paragraph(para)
    d.save(path)
