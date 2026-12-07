T = {
 "title": ("Kapejko Job Bot", "Kapejko Job Bot"),
 "profile": ("Profil", "Profile"), "search": ("Suche", "Search"), "mail": ("E-Mail", "E-mail"), "ai": ("Anschreiben", "Cover letter"),
 "results": ("Ergebnisse", "Results"),
 "cv": ("Lebenslauf (PDF, DOCX, TXT)", "CV (PDF, DOCX, TXT)"), "pick": ("Auswählen…", "Choose…"), "name": ("Dein Name", "Your name"),
 "wishes": ("Wunsch-Jobs (mit Komma)", "Wanted jobs (comma separated)"), "where": ("Ort", "City"), "radius": ("Umkreis km", "Radius km"),
 "days": ("Nur Jobs der letzten Tage", "Only jobs from the last days"), "ho": ("Nur Homeoffice", "Remote only"),
 "must": ("Muss enthalten (eins davon)", "Must contain (one of)"), "exclude": ("Ausschließen", "Exclude"),
 "min": ("Mindest-Passung %", "Minimum match %"), "max": ("Max. Ergebnisse", "Max results"),
 "use_ba": ("Jobbörse der Arbeitsagentur durchsuchen", "Search the Arbeitsagentur job board"),
 "use_mail": ("Job-Alerts im Postfach lesen (LinkedIn, Indeed, StepStone, XING)", "Read job alerts in my inbox (LinkedIn, Indeed, StepStone, XING)"),
 "auto": ("Automatisch suchen alle X Stunden (0 = aus)", "Search automatically every X hours (0 = off)"),
 "mail_user": ("E-Mail-Adresse", "E-mail address"), "app_pw": ("App-Passwort (nicht dein normales Passwort)", "App password (not your normal password)"),
 "imap": ("IMAP-Server", "IMAP server"), "smtp": ("SMTP-Server", "SMTP server"), "port": ("Port", "Port"),
 "send_mail": ("Ergebnisse per E-Mail schicken", "Send results by e-mail"), "mail_to": ("An (leer = an mich)", "To (empty = me)"),
 "mail_help": (" Gmail/Outlook/GMX: unter Sicherheit ein App-Passwort erstellen. Es wird im Windows-Tresor gespeichert, nicht in einer Datei.",
               " Gmail/Outlook/GMX: create an app password under security. It is stored in the Windows credential vault, not in a file."),
 "provider": ("Wer schreibt?", "Who writes?"), "builtin": ("Eingebaut (offline, gratis)", "Built-in (offline, free)"),
 "key": ("API-Key (nur für Claude / Gemini / ChatGPT)", "API key (only for Claude / Gemini / ChatGPT)"), "model": ("Modell", "Model"),
 "tone": ("Ton", "Tone"), "length": ("Länge", "Length"),
 "formal": ("sachlich", "formal"), "friendly": ("freundlich", "friendly"), "short": ("knapp", "short"), "medium": ("mittel", "medium"), "long": ("lang", "long"),
 "save": ("Speichern", "Save"), "go": ("Jobs suchen", "Find jobs"), "open": ("Öffnen", "Open"), "write": ("Anschreiben schreiben", "Write cover letter"),
 "export": ("Als Word speichern", "Save as Word"), "copy": ("Kopieren", "Copy"), "test": ("Verbindung testen", "Test connection"),
 "saved": ("Gespeichert.", "Saved."), "searching": ("Suche läuft…", "Searching…"), "found": ("{n} passende Jobs gefunden.", "Found {n} matching jobs."),
 "none": ("Keine neuen passenden Jobs.", "No new matching jobs."), "nocv": ("Bitte zuerst den Lebenslauf auswählen (Profil).", "Please choose your CV first (Profile)."),
 "sent": ("E-Mail verschickt.", "E-mail sent."), "err": ("Fehler", "Error"), "pickjob": ("Bitte zuerst einen Job in der Liste wählen.", "Please select a job in the list first."),
 "writing": ("Schreibe…", "Writing…"), "ok": ("Verbindung OK.", "Connection OK."), "lang": ("Sprache", "Language"),
 "col_score": ("Passt", "Match"), "col_title": ("Titel", "Title"), "col_company": ("Firma", "Company"), "col_place": ("Ort", "Place"), "col_src": ("Quelle", "Source"),
 "showall": ("Auch schon gesehene zeigen", "Show already seen ones too"),
}


def tr(key, lang):
    return T[key][0 if lang == "de" else 1]
