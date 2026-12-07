"""One search run, without any window – used by the app and by the tests."""
from . import config, match, sources
from .cv import read_cv


def split(s):
    return [x.strip() for x in (s or "").split(",") if x.strip()]


def run(s, cv_text=None, fetch=None, mail_reader=None, show_seen=False):
    cv_text = cv_text if cv_text is not None else read_cv(s["cv_path"])
    jobs, errors = [], []
    if s.get("use_ba"):
        try:
            jobs += sources.search_ba(split(s["wishes"]) or ["Mitarbeiter"], s.get("where", ""), int(s.get("radius", 25)),
                                      int(s.get("days", 7)), bool(s.get("homeoffice")), fetch=fetch)
        except Exception as e:
            errors.append("Arbeitsagentur: " + str(e))
    if s.get("use_mail") and s.get("mail_user"):
        try:
            reader = mail_reader or (lambda: sources.search_mail(s["imap_host"] or sources.guess_imap(s["mail_user"]), s["mail_user"],
                                                                 config.get_secret("mail_password"), int(s.get("days", 7))))
            jobs += reader()
        except Exception as e:
            errors.append("E-Mail: " + str(e))
    seen = set() if show_seen else config.load_seen()
    jobs = match.apply_filters(jobs, split(s.get("must")), split(s.get("exclude")), seen)
    jobs = match.rank(jobs, cv_text, split(s.get("wishes")), float(s.get("min_score", 0)))[: int(s.get("max_results", 30))]
    return jobs, errors
