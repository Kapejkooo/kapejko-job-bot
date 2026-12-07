"""Where jobs come from: the Bundesagentur für Arbeit job API, and job-alert e-mails in your inbox
(LinkedIn, Indeed, StepStone, XING, Arbeitsagentur alerts). No website is scraped."""
import email
import imaplib
import json
import re
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from email.header import decode_header, make_header
from html.parser import HTMLParser

UA = "KapejkoJobBot/1.0 (+https://kapejkostudio.de)"


@dataclass
class Job:
    title: str
    company: str = ""
    place: str = ""
    url: str = ""
    source: str = ""
    text: str = ""          # whatever text we know about the job (title, profession, snippet)
    date: str = ""
    score: float = 0.0
    why: list = field(default_factory=list)

    @property
    def key(self):
        return normalize_url(self.url) or (self.title + "|" + self.company).lower()


def normalize_url(url):
    """Same job, different tracking parameters -> same key."""
    if not url:
        return ""
    u = urllib.parse.urlsplit(url)
    host = u.netloc.lower().replace("www.", "")
    m = re.search(r"/jobs/view/(\d+)", u.path)                      # LinkedIn
    if m:
        return "linkedin:" + m.group(1)
    q = urllib.parse.parse_qs(u.query)
    for k in ("jk", "vjk"):                                         # Indeed
        if k in q:
            return "indeed:" + q[k][0]
    return host + u.path.rstrip("/")


# ------------------------------------------------------------------------------------------ Arbeitsagentur
BA_URL = "https://rest.arbeitsagentur.de/jobboerse/jobsuche-service/pc/v4/jobs"
BA_KEY = "jobboerse-jobsuche"        # public client id used by arbeitsagentur.de itself


def ba_params(what, where, radius_km, days, homeoffice, page, size=50):
    p = {"was": what, "angebotsart": 1, "page": page, "size": size, "pav": "false", "veroeffentlichtseit": days}
    if where:
        p["wo"] = where
        p["umkreis"] = radius_km
    if homeoffice:
        p["arbeitszeit"] = "ho"
    return p


def parse_ba(data):
    jobs = []
    for a in data.get("stellenangebote", []) or []:
        ort = a.get("arbeitsort") or {}
        refnr = a.get("refnr", "")
        url = a.get("externeUrl") or ("https://www.arbeitsagentur.de/jobsuche/jobdetail/" + refnr if refnr else "")
        title = a.get("titel") or a.get("beruf") or ""
        jobs.append(Job(title=title, company=a.get("arbeitgeber", ""), place=" ".join(x for x in (ort.get("plz", ""), ort.get("ort", "")) if x),
                        url=url, source="Arbeitsagentur", text=" ".join([title, a.get("beruf", "")]),
                        date=a.get("aktuelleVeroeffentlichungsdatum", "")))
    return jobs


def search_ba(queries, where="", radius_km=25, days=7, homeoffice=False, pages=2, fetch=None):
    """One request per search word (e.g. 'Softwareentwickler', 'Python'), up to `pages` pages each."""
    fetch = fetch or _get_json
    out = []
    for q in [q.strip() for q in queries if q.strip()]:
        for page in range(1, pages + 1):
            url = BA_URL + "?" + urllib.parse.urlencode(ba_params(q, where, radius_km, days, homeoffice, page))
            data = fetch(url, {"X-API-Key": BA_KEY, "User-Agent": UA})
            got = parse_ba(data)
            out += got
            if len(got) < 50:
                break
    return out


def _get_json(url, headers, timeout=20):
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


# ------------------------------------------------------------------------------------------ job-alert e-mails
ALERT_SENDERS = ["linkedin.com", "indeed.com", "indeed.de", "stepstone.de", "xing.com", "arbeitsagentur.de", "glassdoor"]
JOB_LINK = re.compile(r"(linkedin\.com/(comm/)?jobs/view/|indeed\.[a-z.]+/(rc/clk|viewjob|pagead/clk|m/viewjob)|stepstone\.de/(stellenangebote|job)|"
                      r"xing\.com/jobs/|arbeitsagentur\.de/jobsuche/jobdetail/|glassdoor\.[a-z.]+/(job-listing|partner/jobListing))", re.I)


class _Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links, self._href, self._text = [], None, []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self._href, self._text = dict(attrs).get("href"), []

    def handle_data(self, data):
        if self._href is not None:
            self._text.append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self._href:
            self.links.append((self._href, " ".join(" ".join(self._text).split())))
        if tag == "a":
            self._href = None


def jobs_from_mail_html(html, sender=""):
    """Pull job links + titles out of one alert e-mail."""
    p = _Links()
    p.feed(html or "")
    source = next((s.split(".")[0].capitalize() for s in ALERT_SENDERS if s in sender.lower()), "E-Mail")
    jobs, seen = [], set()
    for href, text in p.links:
        if not JOB_LINK.search(href or "") or len(text) < 6 or text.lower() in ("view job", "job ansehen", "jetzt bewerben", "apply", "mehr erfahren"):
            continue
        k = normalize_url(href)
        if k in seen:
            continue
        seen.add(k)
        jobs.append(Job(title=text[:140], url=href, source=source, text=text))
    return jobs


def _header(msg, name):
    try:
        return str(make_header(decode_header(msg.get(name, ""))))
    except Exception:
        return msg.get(name, "")


def search_mail(host, user, app_password, days=7, folder="INBOX", port=993):
    """Read job-alert e-mails of the last `days` days (read-only, nothing is moved or deleted)."""
    jobs = []
    box = imaplib.IMAP4_SSL(host, port)
    try:
        box.login(user, app_password)
        box.select(folder, readonly=True)
        since = (datetime.now() - timedelta(days=days)).strftime("%d-%b-%Y")
        for s in ALERT_SENDERS:
            typ, data = box.search(None, "SINCE", since, "FROM", s)
            if typ != "OK":
                continue
            for num in data[0].split()[-60:]:                     # the newest 60 per sender is plenty
                typ, msg_data = box.fetch(num, "(BODY.PEEK[])")
                if typ != "OK":
                    continue
                msg = email.message_from_bytes(msg_data[0][1])
                sender = _header(msg, "From")
                for part in msg.walk():
                    if part.get_content_type() == "text/html":
                        html = part.get_payload(decode=True).decode(part.get_content_charset() or "utf-8", errors="ignore")
                        for j in jobs_from_mail_html(html, sender):
                            j.date = _header(msg, "Date")
                            jobs.append(j)
    finally:
        try:
            box.logout()
        except Exception:
            pass
    return jobs


IMAP_HOSTS = {"gmail.com": "imap.gmail.com", "googlemail.com": "imap.gmail.com", "outlook.com": "outlook.office365.com",
              "hotmail.com": "outlook.office365.com", "live.com": "outlook.office365.com", "gmx.de": "imap.gmx.net", "gmx.net": "imap.gmx.net",
              "web.de": "imap.web.de", "t-online.de": "secureimap.t-online.de", "yahoo.com": "imap.mail.yahoo.com", "icloud.com": "imap.mail.me.com"}
SMTP_HOSTS = {"imap.gmail.com": ("smtp.gmail.com", 465), "outlook.office365.com": ("smtp.office365.com", 587), "imap.gmx.net": ("mail.gmx.net", 465),
              "imap.web.de": ("smtp.web.de", 587), "secureimap.t-online.de": ("securesmtp.t-online.de", 465),
              "imap.mail.yahoo.com": ("smtp.mail.yahoo.com", 465), "imap.mail.me.com": ("smtp.mail.me.com", 587)}


def guess_imap(address):
    return IMAP_HOSTS.get(address.split("@")[-1].lower(), "")
