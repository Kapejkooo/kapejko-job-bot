"""Send the found jobs as one tidy e-mail to yourself."""
import smtplib
import ssl
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from html import escape


def build_mail(jobs, lang="de"):
    head = "Neue passende Jobs" if lang == "de" else "New matching jobs"
    rows = []
    for j in jobs:
        meta = " · ".join(x for x in (j.company, j.place, j.source) if x)
        why = ", ".join(j.why)
        rows.append(f'<tr><td style="padding:10px 0;border-bottom:1px solid #ddd">'
                    f'<b style="color:#c0392b">{j.score}%</b> &nbsp;<a href="{escape(j.url)}" style="font-size:16px">{escape(j.title)}</a><br>'
                    f'<span style="color:#555">{escape(meta)}</span>'
                    + (f'<br><span style="color:#888;font-size:12px">{"passt wegen" if lang=="de" else "matches"}: {escape(why)}</span>' if why else "")
                    + "</td></tr>")
    html = (f'<div style="font-family:Arial,sans-serif;max-width:640px"><h2>{head} ({len(jobs)})</h2>'
            f'<table style="width:100%;border-collapse:collapse">{"".join(rows)}</table>'
            f'<p style="color:#999;font-size:12px">Kapejko Job Bot · kapejkostudio.de</p></div>')
    text = "\n\n".join(f"{j.score}%  {j.title}\n{j.company} {j.place}\n{j.url}" for j in jobs)
    return f"{head} ({len(jobs)})", text, html


def send(jobs, user, password, to, smtp_host, smtp_port=465, lang="de"):
    subject, text, html = build_mail(jobs, lang)
    msg = MIMEMultipart("alternative")
    msg["Subject"], msg["From"], msg["To"] = subject, user, to or user
    msg.attach(MIMEText(text, "plain", "utf-8"))
    msg.attach(MIMEText(html, "html", "utf-8"))
    ctx = ssl.create_default_context()
    if int(smtp_port) == 465:
        with smtplib.SMTP_SSL(smtp_host, 465, context=ctx, timeout=30) as s:
            s.login(user, password)
            s.send_message(msg)
    else:
        with smtplib.SMTP(smtp_host, int(smtp_port), timeout=30) as s:
            s.starttls(context=ctx)
            s.login(user, password)
            s.send_message(msg)
