# Kapejko Job Bot

Free Windows program that finds jobs that fit your CV and sends you the links.
Kostenloses Windows-Programm: findet passende Jobs zu deinem Lebenslauf und schickt dir die Links.

## What it does
1. **Reads your CV** (PDF, DOCX or TXT). Everything stays on your PC.
2. **Searches jobs** in the job board of the Bundesagentur für Arbeit (official API) and, if you connect your
   mailbox, in the job-alert e-mails you get from LinkedIn, Indeed, StepStone, XING. It does not scrape websites.
3. **Ranks them** against your CV and your wanted jobs (BM25 – the "retrieval" part of RAG). Filters: city + radius,
   last X days, remote only, must contain, exclude words, minimum match, max results. Jobs you already saw are skipped.
4. **Sends the links** by e-mail (your own SMTP) or shows them in the window.
5. **Writes an Anschreiben / cover letter** for the selected job:
   * *Built-in* (offline, free): picks the CV lines that fit the job best and puts them into a letter.
   * *Claude, Gemini or ChatGPT* with your own API key: gets the same CV lines + the job and is told not to invent anything.
   Tone (formal / friendly / short), length, German or English. Save as Word.

## Privacy
Settings: `%APPDATA%\KapejkoJobBot`. App password and API keys go into the Windows Credential Manager, not into a file.
Nothing is sent anywhere except to the job board, your own mail server and – only if you choose it – the AI you picked.

## Download
Latest `KapejkoJobBot.exe`: see *Releases*. Windows may show "unknown publisher" (the exe is not signed):
*More info → Run anyway*.

## Build yourself
```
pip install -r requirements.txt pyinstaller
python -m unittest discover -s tests
pyinstaller --onefile --windowed --name KapejkoJobBot main.py
```

MIT License · made by Kacper Nowochodzki · https://kapejkostudio.de
