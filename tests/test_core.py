import json
import os
import sys
import tempfile
import unittest

os.environ["APPDATA"] = tempfile.mkdtemp()
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from jobbot import core, match, notify, sources, writer  # noqa: E402
from jobbot.cv import chunks, guess_name  # noqa: E402

CV = """KACPER BEISPIEL
Softwareentwickler
• Python, C++, JavaScript, PHP
• Discord-Bots in Python mit über 1000 Nutzern gebaut
• Webseiten mit PHP und MySQL entwickelt
• LLMs, Prompting & RAG; KI-Pipelines gebaut
• Lagerarbeit und Kommissionierung bei einer Spedition
"""

BA = {"stellenangebote": [
    {"titel": "Python Entwickler (m/w/d)", "beruf": "Softwareentwickler/in", "refnr": "10001-1", "arbeitgeber": "Nordcode GmbH",
     "arbeitsort": {"ort": "Hamburg", "plz": "20095"}, "aktuelleVeroeffentlichungsdatum": "2026-12-05"},
    {"titel": "Fachkraft Lagerlogistik", "beruf": "Fachkraft - Lagerlogistik", "refnr": "10001-2", "arbeitgeber": "Hafen AG",
     "arbeitsort": {"ort": "Hamburg"}},
    {"titel": "Werkstudent Softwareentwicklung", "beruf": "Softwareentwickler/in", "refnr": "10001-3", "arbeitgeber": "X"},
    {"titel": "Junior KI-Engineer RAG & LLM", "beruf": "Informatiker/in", "refnr": "10001-4", "arbeitgeber": "AI Hamburg"},
]}

ALERT = """<html><body>
<a href="https://www.linkedin.com/comm/jobs/view/4012345678/?trackingId=abc">Junior Python Developer</a>
<a href="https://www.linkedin.com/comm/jobs/view/4012345678/?trackingId=xyz">View job</a>
<a href="https://de.indeed.com/rc/clk?jk=9f8e7d&from=ja">Softwareentwickler C++ (m/w/d)</a>
<a href="https://www.linkedin.com/settings">Unsubscribe from alerts</a>
</body></html>"""


class T(unittest.TestCase):
    def settings(self, **kw):
        s = {"use_ba": True, "use_mail": False, "wishes": "Python Entwickler, KI", "where": "Hamburg", "radius": 25, "days": 7,
             "homeoffice": False, "must": "", "exclude": "Werkstudent", "min_score": 0, "max_results": 30}
        s.update(kw)
        return s

    def test_ba_url_and_parse(self):
        calls = []
        def fake(url, headers):
            calls.append((url, headers))
            return BA
        jobs = sources.search_ba(["Python"], "Hamburg", 25, 7, True, fetch=fake)
        self.assertIn("was=Python", calls[0][0])
        self.assertIn("arbeitszeit=ho", calls[0][0])
        self.assertEqual(calls[0][1]["X-API-Key"], "jobboerse-jobsuche")
        self.assertEqual(jobs[0].url, "https://www.arbeitsagentur.de/jobsuche/jobdetail/10001-1")
        self.assertEqual(jobs[0].place, "20095 Hamburg")

    def test_rank_and_filter(self):
        jobs, err = core.run(self.settings(), cv_text=CV, fetch=lambda u, h: BA, show_seen=True)
        titles = [j.title for j in jobs]
        self.assertFalse(err)
        self.assertNotIn("Werkstudent Softwareentwicklung", titles)        # excluded
        self.assertEqual(len(titles), len(set(j.key for j in jobs)))         # deduplicated across both queries
        self.assertEqual(titles[-1], "Fachkraft Lagerlogistik")              # worst fit last
        self.assertEqual(jobs[0].score, 100)
        self.assertTrue(jobs[0].why)

    def test_must_contain(self):
        jobs, _ = core.run(self.settings(must="RAG"), cv_text=CV, fetch=lambda u, h: BA, show_seen=True)
        self.assertEqual([j.title for j in jobs], ["Junior KI-Engineer RAG & LLM"])

    def test_alert_mail(self):
        jobs = sources.jobs_from_mail_html(ALERT, "LinkedIn Job Alerts <jobalerts-noreply@linkedin.com>")
        self.assertEqual([j.title for j in jobs], ["Junior Python Developer", "Softwareentwickler C++ (m/w/d)"])
        self.assertEqual(jobs[0].source, "Linkedin")
        self.assertEqual(jobs[0].key, "linkedin:4012345678")
        self.assertEqual(jobs[1].key, "indeed:9f8e7d")

    def test_mail_reader_in_run(self):
        mails = lambda: sources.jobs_from_mail_html(ALERT, "x@indeed.com")
        jobs, _ = core.run(self.settings(use_ba=False, use_mail=True, mail_user="a@b.de"), cv_text=CV, mail_reader=mails, show_seen=True)
        self.assertEqual(len(jobs), 2)

    def test_cv_chunks(self):
        c = chunks(CV)
        self.assertIn("Discord-Bots in Python mit über 1000 Nutzern gebaut", c)
        self.assertEqual(guess_name(CV), "Kacper Beispiel")

    def test_builtin_writer_uses_cv_facts(self):
        job = sources.parse_ba(BA)[3]
        for lang in ("de", "en"):
            for tone in ("formal", "friendly", "short"):
                text = writer.write(job, CV, "Kacper Beispiel", lang, tone, "medium")
                self.assertIn("RAG", text)
                self.assertIn("Kacper Beispiel", text)
                self.assertNotIn("Lagerarbeit", text.split("\n")[0])
        self.assertIn("Sehr geehrte", writer.write(job, CV, "K", "de"))

    def test_ai_prompt_has_only_retrieved_facts(self):
        job = sources.parse_ba(BA)[3]
        p = writer.prompt(job, CV, "K", "en", "formal", "short")
        self.assertIn("LLMs, Prompting & RAG", p)
        self.assertIn("English", p)

    def test_ai_payloads(self):
        seen = {}
        def fake_post(url, headers, body, timeout=60):
            seen[url.split("/")[2]] = (headers, body)
            if "openai" in url:
                return {"choices": [{"message": {"content": "hi"}}]}
            if "googleapis" in url:
                return {"candidates": [{"content": {"parts": [{"text": "hi"}]}}]}
            return {"content": [{"type": "text", "text": "hi"}]}
        writer._post, old = fake_post, writer._post
        try:
            for p, m in (("openai", "gpt-5.4-mini"), ("gemini", "gemini-3.5-flash-lite"), ("claude", "claude-haiku-5-5")):
                self.assertEqual(writer.ask_ai(p, m, "KEY", "x"), "hi")
        finally:
            writer._post = old
        self.assertEqual(seen["api.anthropic.com"][0]["anthropic-version"], "2023-06-01")
        self.assertEqual(seen["generativelanguage.googleapis.com"][0]["x-goog-api-key"], "KEY")
        self.assertEqual(seen["api.openai.com"][1]["model"], "gpt-5.4-mini")

    def test_mail_body(self):
        jobs = sources.parse_ba(BA)[:2]
        subj, text, html = notify.build_mail(jobs, "de")
        self.assertIn("(2)", subj)
        self.assertIn("jobdetail/10001-1", html)

    def test_seen_skips(self):
        jobs = sources.parse_ba(BA)
        out = match.apply_filters(jobs, seen={jobs[0].key})
        self.assertNotIn(jobs[0], out)


if __name__ == "__main__":
    unittest.main()
