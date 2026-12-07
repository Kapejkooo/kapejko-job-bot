"""The window. Tabs: Profil · Suche · E-Mail · Anschreiben · Ergebnisse."""
import threading
import tkinter as tk
import webbrowser
from tkinter import filedialog, messagebox, ttk

from . import __version__, config, core, notify, sources, writer
from .cv import guess_name, read_cv
from .i18n import tr

INK, PAPER, RED, GREY = "#1d1d1b", "#f4efe6", "#c0392b", "#77736b"


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.s = config.load()
        self.jobs = []
        self.cv_text = ""
        self.geometry("980x680")
        self.minsize(820, 560)
        self.configure(bg=PAPER)
        self._style()
        self._build()
        self._load_cv(quiet=True)
        self._schedule()

    # ------------------------------------------------------------------ helpers
    def t(self, key):
        return tr(key, self.s["lang"])

    def _style(self):
        st = ttk.Style(self)
        st.theme_use("clam")
        st.configure(".", background=PAPER, foreground=INK, font=("Segoe UI", 10))
        st.configure("TNotebook", background=PAPER, borderwidth=0)
        st.configure("TNotebook.Tab", padding=(16, 8), background="#e6dfd2")
        st.map("TNotebook.Tab", background=[("selected", PAPER)], foreground=[("selected", RED)])
        st.configure("TEntry", fieldbackground="white")
        st.configure("Go.TButton", background=RED, foreground="white", font=("Segoe UI", 11, "bold"), padding=(18, 8))
        st.map("Go.TButton", background=[("active", "#a93226")])
        st.configure("Treeview", rowheight=28, fieldbackground="white")
        st.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))
        st.configure("H.TLabel", font=("Georgia", 20, "bold"))
        st.configure("Hint.TLabel", foreground=GREY, font=("Segoe UI", 9))

    def _var(self, key, kind=tk.StringVar):
        v = kind(value=self.s[key])
        self.vars[key] = v
        return v

    def _row(self, parent, r, label, widget, hint=None):
        ttk.Label(parent, text=label).grid(row=r, column=0, sticky="w", padx=(0, 12), pady=5)
        widget.grid(row=r, column=1, sticky="we", pady=5)
        if hint:
            ttk.Label(parent, text=hint, style="Hint.TLabel", wraplength=520).grid(row=r + 1, column=1, sticky="w")

    # ------------------------------------------------------------------ layout
    def _build(self):
        for w in self.winfo_children():
            w.destroy()
        self.vars = {}
        self.title(f"{self.t('title')} {__version__}")
        top = ttk.Frame(self, padding=(18, 12, 18, 0))
        top.pack(fill="x")
        ttk.Label(top, text="Kapejko Job Bot", style="H.TLabel").pack(side="left")
        lang = ttk.Combobox(top, values=["de", "en"], width=4, state="readonly", textvariable=self._var("lang"))
        lang.pack(side="right")
        lang.bind("<<ComboboxSelected>>", lambda e: self._switch_lang())
        ttk.Label(top, text=self.t("lang") + " ").pack(side="right")

        bar = ttk.Frame(self, padding=(18, 0, 18, 12))
        bar.pack(side="bottom", fill="x")
        ttk.Button(bar, text=self.t("go"), style="Go.TButton", command=self.search).pack(side="right")
        ttk.Button(bar, text=self.t("save"), command=self.save).pack(side="right", padx=8)
        self.status = ttk.Label(bar, text="", foreground=GREY)
        self.status.pack(side="left")
        self.nb = ttk.Notebook(self)
        self.nb.pack(fill="both", expand=True, padx=12, pady=10)
        self._tab_profile()
        self._tab_search()
        self._tab_mail()
        self._tab_ai()
        self._tab_results()


    def _frame(self, key):
        f = ttk.Frame(self.nb, padding=20)
        f.columnconfigure(1, weight=1)
        self.nb.add(f, text=self.t(key))
        return f

    def _tab_profile(self):
        f = self._frame("profile")
        row = ttk.Frame(f)
        row.columnconfigure(0, weight=1)
        ttk.Entry(row, textvariable=self._var("cv_path")).grid(row=0, column=0, sticky="we")
        ttk.Button(row, text=self.t("pick"), command=self.pick_cv).grid(row=0, column=1, padx=(8, 0))
        self._row(f, 0, self.t("cv"), row)
        self._row(f, 1, self.t("name"), ttk.Entry(f, textvariable=self._var("name")))
        self._row(f, 2, self.t("wishes"), ttk.Entry(f, textvariable=self._var("wishes")))
        self.cv_info = ttk.Label(f, text="", style="Hint.TLabel", wraplength=640, justify="left")
        self.cv_info.grid(row=3, column=0, columnspan=2, sticky="w", pady=(14, 0))

    def _tab_search(self):
        f = self._frame("search")
        self._row(f, 0, self.t("where"), ttk.Entry(f, textvariable=self._var("where")))
        self._row(f, 1, self.t("radius"), ttk.Spinbox(f, from_=0, to=200, increment=5, width=8, textvariable=self._var("radius", tk.IntVar)))
        self._row(f, 2, self.t("days"), ttk.Spinbox(f, from_=1, to=60, width=8, textvariable=self._var("days", tk.IntVar)))
        self._row(f, 3, "", ttk.Checkbutton(f, text=self.t("ho"), variable=self._var("homeoffice", tk.BooleanVar)))
        self._row(f, 4, self.t("must"), ttk.Entry(f, textvariable=self._var("must")))
        self._row(f, 5, self.t("exclude"), ttk.Entry(f, textvariable=self._var("exclude")))
        self._row(f, 6, self.t("min"), ttk.Spinbox(f, from_=0, to=100, increment=5, width=8, textvariable=self._var("min_score", tk.IntVar)))
        self._row(f, 7, self.t("max"), ttk.Spinbox(f, from_=5, to=200, increment=5, width=8, textvariable=self._var("max_results", tk.IntVar)))
        self._row(f, 8, "", ttk.Checkbutton(f, text=self.t("use_ba"), variable=self._var("use_ba", tk.BooleanVar)))
        self._row(f, 9, "", ttk.Checkbutton(f, text=self.t("use_mail"), variable=self._var("use_mail", tk.BooleanVar)))
        self._row(f, 10, self.t("auto"), ttk.Spinbox(f, from_=0, to=48, width=8, textvariable=self._var("auto_hours", tk.IntVar)))

    def _tab_mail(self):
        f = self._frame("mail")
        u = ttk.Entry(f, textvariable=self._var("mail_user"))
        u.bind("<FocusOut>", lambda e: self._guess_hosts())
        self._row(f, 0, self.t("mail_user"), u)
        self.pw = tk.StringVar(value=config.get_secret("mail_password"))
        self._row(f, 1, self.t("app_pw"), ttk.Entry(f, textvariable=self.pw, show="•"), self.t("mail_help"))
        self._row(f, 3, self.t("imap"), ttk.Entry(f, textvariable=self._var("imap_host")))
        self._row(f, 4, self.t("smtp"), ttk.Entry(f, textvariable=self._var("smtp_host")))
        self._row(f, 5, self.t("port"), ttk.Spinbox(f, values=(465, 587), width=8, textvariable=self._var("smtp_port", tk.IntVar)))
        self._row(f, 6, "", ttk.Checkbutton(f, text=self.t("send_mail"), variable=self._var("send_mail", tk.BooleanVar)))
        self._row(f, 7, self.t("mail_to"), ttk.Entry(f, textvariable=self._var("mail_to")))
        ttk.Button(f, text=self.t("test"), command=self.test_mail).grid(row=8, column=1, sticky="w", pady=12)

    def _tab_ai(self):
        f = self._frame("ai")
        names = {"builtin": self.t("builtin"), "claude": "Claude (Anthropic)", "gemini": "Gemini (Google)", "openai": "ChatGPT (OpenAI)"}
        self.prov_names = names
        self.prov = tk.StringVar(value=names[self.s["provider"]])
        cb = ttk.Combobox(f, values=list(names.values()), state="readonly", textvariable=self.prov)
        cb.bind("<<ComboboxSelected>>", lambda e: self._prov_changed())
        self._row(f, 0, self.t("provider"), cb)
        self.key = tk.StringVar()
        self._row(f, 1, self.t("key"), ttk.Entry(f, textvariable=self.key, show="•"))
        self.model = tk.StringVar()
        self._row(f, 2, self.t("model"), ttk.Entry(f, textvariable=self.model))
        self.tone = tk.StringVar(value=self.t(self.s["tone"]))
        self._row(f, 3, self.t("tone"), ttk.Combobox(f, state="readonly", textvariable=self.tone,
                                                    values=[self.t(k) for k in ("formal", "friendly", "short")]))
        self.length = tk.StringVar(value=self.t(self.s["length"]))
        self._row(f, 4, self.t("length"), ttk.Combobox(f, state="readonly", textvariable=self.length,
                                                      values=[self.t(k) for k in ("short", "medium", "long")]))
        self._prov_changed(first=True)

    def _tab_results(self):
        f = ttk.Frame(self.nb, padding=12)
        self.nb.add(f, text=self.t("results"))
        self.res_tab = f
        pan = ttk.PanedWindow(f, orient="vertical")
        pan.pack(fill="both", expand=True)
        top = ttk.Frame(pan)
        cols = ("score", "title", "company", "place", "src")
        self.tree = ttk.Treeview(top, columns=cols, show="headings", selectmode="browse")
        for c, w in zip(cols, (60, 380, 200, 140, 100)):
            self.tree.heading(c, text=self.t("col_" + c))
            self.tree.column(c, width=w, anchor="w", stretch=c == "title")
        sb = ttk.Scrollbar(top, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.tree.bind("<Double-1>", lambda e: self.open_job())
        pan.add(top, weight=3)

        bot = ttk.Frame(pan)
        btns = ttk.Frame(bot)
        btns.pack(fill="x", pady=(8, 4))
        ttk.Button(btns, text=self.t("open"), command=self.open_job).pack(side="left")
        ttk.Button(btns, text=self.t("write"), command=self.write_letter).pack(side="left", padx=8)
        ttk.Button(btns, text=self.t("copy"), command=self.copy_letter).pack(side="left")
        ttk.Button(btns, text=self.t("export"), command=self.export_letter).pack(side="left", padx=8)
        self.show_seen = tk.BooleanVar(value=False)
        ttk.Checkbutton(btns, text=self.t("showall"), variable=self.show_seen).pack(side="right")
        self.letter = tk.Text(bot, wrap="word", height=10, font=("Georgia", 11), bg="white", relief="flat", padx=12, pady=10)
        self.letter.pack(fill="both", expand=True)
        pan.add(bot, weight=2)
        self._fill_tree()

    # ------------------------------------------------------------------ actions
    def _collect(self):
        for k, v in self.vars.items():
            try:
                self.s[k] = v.get()
            except tk.TclError:
                pass
        inv = {v: k for k, v in self.prov_names.items()}
        self.s["provider"] = inv.get(self.prov.get(), "builtin")
        if self.s["provider"] != "builtin":
            self.s["model_" + self.s["provider"]] = self.model.get().strip()
            config.set_secret("key_" + self.s["provider"], self.key.get().strip())
        tones = {self.t(k): k for k in ("formal", "friendly", "short")}
        lens = {self.t(k): k for k in ("short", "medium", "long")}
        self.s["tone"] = tones.get(self.tone.get(), "formal")
        self.s["length"] = lens.get(self.length.get(), "medium")
        config.set_secret("mail_password", self.pw.get().strip())

    def save(self):
        self._collect()
        config.save(self.s)
        self._load_cv(quiet=True)
        self.say(self.t("saved"))

    def say(self, text):
        self.status.configure(text=text)

    def _switch_lang(self):
        self._collect()
        config.save(self.s)
        self._build()
        self._load_cv(quiet=True)

    def _prov_changed(self, first=False):
        inv = {v: k for k, v in self.prov_names.items()}
        p = inv.get(self.prov.get(), "builtin")
        if not first:
            self.s["provider"] = p
        self.key.set(config.get_secret("key_" + p) if p != "builtin" else "")
        self.model.set(self.s.get("model_" + p, "") if p != "builtin" else "—")

    def _guess_hosts(self):
        u = self.vars["mail_user"].get()
        if "@" in u and not self.vars["imap_host"].get():
            imap = sources.guess_imap(u)
            self.vars["imap_host"].set(imap)
            if imap in sources.SMTP_HOSTS:
                h, p = sources.SMTP_HOSTS[imap]
                self.vars["smtp_host"].set(h)
                self.vars["smtp_port"].set(p)

    def pick_cv(self):
        p = filedialog.askopenfilename(filetypes=[("CV", "*.pdf *.docx *.txt"), ("*", "*.*")])
        if p:
            self.vars["cv_path"].set(p)
            self._load_cv()

    def _load_cv(self, quiet=False):
        path = self.vars["cv_path"].get() if "cv_path" in self.vars else self.s["cv_path"]
        if not path:
            return
        try:
            self.cv_text = read_cv(path)
            if not self.vars["name"].get():
                self.vars["name"].set(guess_name(self.cv_text))
            words = len(self.cv_text.split())
            self.cv_info.configure(text=f"✓ {words} " + ("Wörter gelesen." if self.s["lang"] == "de" else "words read."))
        except Exception as e:
            if not quiet:
                messagebox.showerror(self.t("err"), str(e))

    def test_mail(self):
        self._collect()
        def job():
            try:
                import imaplib
                b = imaplib.IMAP4_SSL(self.s["imap_host"] or sources.guess_imap(self.s["mail_user"]))
                b.login(self.s["mail_user"], self.pw.get().strip())
                b.logout()
                self.after(0, lambda: messagebox.showinfo("IMAP", self.t("ok")))
            except Exception as e:
                self.after(0, lambda e=e: messagebox.showerror(self.t("err"), str(e)))
        threading.Thread(target=job, daemon=True).start()

    def search(self, auto=False):
        self._collect()
        config.save(self.s)
        if not self.cv_text:
            self._load_cv(quiet=True)
        if not self.cv_text:
            if not auto:
                messagebox.showwarning(self.t("title"), self.t("nocv"))
            return
        self.say(self.t("searching"))
        show_seen = self.show_seen.get()

        def job():
            jobs, errors = core.run(self.s, cv_text=self.cv_text, show_seen=show_seen)
            mail_err = None
            if jobs and self.s.get("send_mail") and self.s.get("mail_user"):
                try:
                    notify.send(jobs, self.s["mail_user"], config.get_secret("mail_password"), self.s.get("mail_to"),
                                self.s["smtp_host"], self.s["smtp_port"], self.s["lang"])
                except Exception as e:
                    mail_err = str(e)
            self.after(0, lambda: self._done(jobs, errors, mail_err))
        threading.Thread(target=job, daemon=True).start()

    def _done(self, jobs, errors, mail_err):
        self.jobs = jobs
        seen = config.load_seen() | {j.key for j in jobs}
        config.save_seen(seen)
        self._fill_tree()
        msg = self.t("found").format(n=len(jobs)) if jobs else self.t("none")
        if jobs and self.s.get("send_mail") and not mail_err:
            msg += "  " + self.t("sent")
        self.say(msg)
        self.nb.select(self.res_tab)
        problems = errors + ([("SMTP: " + mail_err)] if mail_err else [])
        if problems:
            messagebox.showwarning(self.t("err"), "\n".join(problems))

    def _fill_tree(self):
        self.tree.delete(*self.tree.get_children())
        for i, j in enumerate(self.jobs):
            self.tree.insert("", "end", iid=str(i), values=(f"{j.score}%", j.title, j.company, j.place, j.source))

    def _selected(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo(self.t("title"), self.t("pickjob"))
            return None
        return self.jobs[int(sel[0])]

    def open_job(self):
        j = self._selected()
        if j and j.url.startswith(("https://", "http://")):
            webbrowser.open(j.url)

    def write_letter(self):
        j = self._selected()
        if not j:
            return
        if not self.cv_text:
            messagebox.showwarning(self.t("title"), self.t("nocv"))
            return
        self._collect()
        self.letter.delete("1.0", "end")
        self.letter.insert("1.0", self.t("writing"))
        p = self.s["provider"]
        args = dict(name=self.s["name"], lang=self.s["lang"], tone=self.s["tone"], length=self.s["length"], provider=p,
                    model=self.s.get("model_" + p, ""), key=config.get_secret("key_" + p) if p != "builtin" else "")

        def job():
            try:
                text = writer.write(j, self.cv_text, **args)
            except Exception as e:
                text = f"{self.t('err')}: {e}\n\n" + writer.builtin(j, self.cv_text, args["name"], args["lang"], args["tone"], args["length"])
            self.after(0, lambda: (self.letter.delete("1.0", "end"), self.letter.insert("1.0", text)))
        threading.Thread(target=job, daemon=True).start()

    def copy_letter(self):
        self.clipboard_clear()
        self.clipboard_append(self.letter.get("1.0", "end").strip())

    def export_letter(self):
        text = self.letter.get("1.0", "end").strip()
        if not text:
            return
        p = filedialog.asksaveasfilename(defaultextension=".docx", initialfile="Anschreiben.docx",
                                         filetypes=[("Word", "*.docx"), ("Text", "*.txt")])
        if not p:
            return
        if p.lower().endswith(".txt"):
            open(p, "w", encoding="utf-8").write(text)
        else:
            writer.save_docx(text, p)

    def _schedule(self):
        hours = int(self.s.get("auto_hours") or 0)
        if hours > 0:
            self.after(hours * 3600 * 1000, lambda: (self.search(auto=True), self._schedule()))


def main():
    App().mainloop()
