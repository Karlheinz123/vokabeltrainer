import tkinter as tk
from tkinter import ttk, messagebox
import configparser
import os
import random
from datetime import datetime, timedelta

DE_FILE = "de.ini"
EN_FILE = "en.ini"
ERROR_FILE = "errors.ini"
SRS_FILE = "srs.ini"
SECTION = "VOCAB"


class VokabelTrainerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Vokabeltrainer DE ↔ EN")
        self.root.geometry("900x550")

        # Standardfont
        self.root.option_add("*Font", "Segoe UI 10")

        # Datenstrukturen
        self.de_vocab = {}
        self.en_vocab = {}
        self.keys = []

        self.error_vocab = {}
        self.srs_data = {}

        self.current_key = None
        self.correct_answer = ""

        # GUI
        self.create_widgets()

        # Daten laden
        self.load_vocab()
        self.error_vocab = self.load_error_vocab()
        self.srs_data = self.load_srs()

    # ----------------- INI Handling -----------------

    def load_vocab(self):
        """Lädt Vokabeln aus de.ini und en.ini."""
        if not os.path.exists(DE_FILE) or not os.path.exists(EN_FILE):
            self.de_vocab = {}
            self.en_vocab = {}
            self.keys = []
            return

        config_de = configparser.ConfigParser()
        config_en = configparser.ConfigParser()

        config_de.read(DE_FILE, encoding="utf-8")
        config_en.read(EN_FILE, encoding="utf-8")

        if SECTION not in config_de or SECTION not in config_en:
            self.de_vocab = {}
            self.en_vocab = {}
            self.keys = []
            return

        self.de_vocab = dict(config_de[SECTION])
        self.en_vocab = dict(config_en[SECTION])

        self.keys = [k for k in self.de_vocab.keys() if k in self.en_vocab]

        self.refresh_vocab_tree()

    def save_vocab(self):
        """Speichert Vokabeln in de.ini und en.ini."""
        config_de = configparser.ConfigParser()
        config_en = configparser.ConfigParser()

        config_de[SECTION] = self.de_vocab
        config_en[SECTION] = self.en_vocab

        with open(DE_FILE, "w", encoding="utf-8") as f:
            config_de.write(f)
        with open(EN_FILE, "w", encoding="utf-8") as f:
            config_en.write(f)

    def load_error_vocab(self):
        config = configparser.ConfigParser()
        if not os.path.exists(ERROR_FILE):
            return {}
        config.read(ERROR_FILE, encoding="utf-8")
        if SECTION not in config:
            return {}
        return dict(config[SECTION])

    def save_error_vocab(self):
        config = configparser.ConfigParser()
        config[SECTION] = self.error_vocab
        with open(ERROR_FILE, "w", encoding="utf-8") as f:
            config.write(f)

    def load_srs(self):
        config = configparser.ConfigParser()
        if not os.path.exists(SRS_FILE):
            return {}
        config.read(SRS_FILE, encoding="utf-8")
        if SECTION not in config:
            return {}

        srs_data = {}
        for key, value in config[SECTION].items():
            # Format: level|YYYY-MM-DD HH:MM
            try:
                level_str, ts_str = value.split("|", 1)
                level = int(level_str)
                next_due = datetime.strptime(ts_str, "%Y-%m-%d %H:%M")
                srs_data[key] = {"level": level, "next_due": next_due}
            except Exception:
                # Falls etwas schiefgeht, neu initialisieren
                srs_data[key] = {"level": 0, "next_due": datetime.now()}
        return srs_data

    def save_srs(self):
        config = configparser.ConfigParser()
        config[SECTION] = {}
        for key, data in self.srs_data.items():
            level = data.get("level", 0)
            next_due = data.get("next_due", datetime.now())
            config[SECTION][key] = f"{level}|{next_due.strftime('%Y-%m-%d %H:%M')}"
        with open(SRS_FILE, "w", encoding="utf-8") as f:
            config.write(f)

    # ----------------- GUI Aufbau -----------------

    def create_widgets(self):
        notebook = ttk.Notebook(self.root)
        notebook.pack(fill="both", expand=True, padx=10, pady=10)

        self.frame_manage = ttk.Frame(notebook)
        self.frame_train = ttk.Frame(notebook)
        self.frame_srs_info = ttk.Frame(notebook)

        notebook.add(self.frame_manage, text="Verwalten")
        notebook.add(self.frame_train, text="Trainieren")
        notebook.add(self.frame_srs_info, text="SRS-Übersicht")

        self.create_manage_tab()
        self.create_train_tab()
        self.create_srs_tab()

    # ----------------- Tab: Verwaltung -----------------

    def create_manage_tab(self):
        main_frame = ttk.Frame(self.frame_manage)
        main_frame.pack(fill="both", expand=True, padx=5, pady=5)

        # Linke Seite: Treeview
        left_frame = ttk.LabelFrame(main_frame, text="Vokabelliste")
        left_frame.pack(side="left", fill="both", expand=True, padx=(0, 8), pady=5)

        columns = ("key", "de", "en")
        self.tree = ttk.Treeview(left_frame, columns=columns, show="headings", height=18)
        self.tree.heading("key", text="Key")
        self.tree.heading("de", text="Deutsch")
        self.tree.heading("en", text="Englisch")

        self.tree.column("key", width=150, anchor="w")
        self.tree.column("de", width=200, anchor="w")
        self.tree.column("en", width=200, anchor="w")

        self.tree.pack(fill="both", expand=True, padx=5, pady=5)
        self.tree.bind("<<TreeviewSelect>>", self.on_tree_select)

        # Rechte Seite: Eingabemaske
        right_frame = ttk.LabelFrame(main_frame, text="Vokabel bearbeiten")
        right_frame.pack(side="left", fill="y", padx=(8, 0), pady=5)

        # Key
        ttk.Label(right_frame, text="Key (interner Name):").grid(row=0, column=0, sticky="w", pady=(5, 0))
        self.entry_key = ttk.Entry(right_frame, width=30)
        self.entry_key.grid(row=1, column=0, sticky="w", pady=(0, 10))

        # Deutsch
        ttk.Label(right_frame, text="Deutsch:").grid(row=2, column=0, sticky="w")
        self.entry_de = ttk.Entry(right_frame, width=30)
        self.entry_de.grid(row=3, column=0, sticky="w", pady=(0, 10))

        # Englisch
        ttk.Label(right_frame, text="Englisch:").grid(row=4, column=0, sticky="w")
        self.entry_en = ttk.Entry(right_frame, width=30)
        self.entry_en.grid(row=5, column=0, sticky="w", pady=(0, 10))

        # Buttons
        btn_frame = ttk.Frame(right_frame)
        btn_frame.grid(row=6, column=0, pady=10, sticky="w")

        btn_new = ttk.Button(btn_frame, text="🆕 Neu", command=self.new_vocab)
        btn_new.grid(row=0, column=0, padx=4)

        btn_save = ttk.Button(btn_frame, text="💾 Speichern", command=self.save_current_vocab)
        btn_save.grid(row=0, column=1, padx=4)

        btn_delete = ttk.Button(btn_frame, text="🗑️ Löschen", command=self.delete_current_vocab)
        btn_delete.grid(row=0, column=2, padx=4)

    def refresh_vocab_tree(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        for key in sorted(self.keys):
            de = self.de_vocab.get(key, "")
            en = self.en_vocab.get(key, "")
            self.tree.insert("", "end", values=(key, de, en))

    def on_tree_select(self, event):
        selection = self.tree.selection()
        if not selection:
            return
        item_id = selection[0]
        key, de, en = self.tree.item(item_id, "values")
        self.current_key = key

        self.entry_key.delete(0, tk.END)
        self.entry_key.insert(0, key)

        self.entry_de.delete(0, tk.END)
        self.entry_de.insert(0, de)

        self.entry_en.delete(0, tk.END)
        self.entry_en.insert(0, en)

    def new_vocab(self):
        self.current_key = None
        self.entry_key.delete(0, tk.END)
        self.entry_de.delete(0, tk.END)
        self.entry_en.delete(0, tk.END)

    def save_current_vocab(self):
        key = self.entry_key.get().strip()
        de = self.entry_de.get().strip()
        en = self.entry_en.get().strip()

        if not key or not de or not en:
            messagebox.showwarning("Fehlende Angaben", "Bitte Key, Deutsch und Englisch ausfüllen.")
            return

        self.de_vocab[key] = de
        self.en_vocab[key] = en

        if key not in self.keys:
            self.keys.append(key)

        self.save_vocab()
        self.refresh_vocab_tree()
        messagebox.showinfo("Gespeichert", "Vokabel wurde gespeichert.")

    def delete_current_vocab(self):
        if not self.current_key:
            messagebox.showwarning("Keine Auswahl", "Bitte zuerst eine Vokabel auswählen.")
            return

        key = self.current_key
        if messagebox.askyesno("Löschen", f"Vokabel '{key}' wirklich löschen?"):
            self.de_vocab.pop(key, None)
            self.en_vocab.pop(key, None)
            if key in self.keys:
                self.keys.remove(key)
            self.current_key = None
            self.save_vocab()
            self.refresh_vocab_tree()
            self.new_vocab()

    # ----------------- Tab: Training -----------------

    def create_train_tab(self):
        frame = self.frame_train

        # Trainingsrichtung
        direction_frame = ttk.LabelFrame(frame, text="Trainingsmodus")
        direction_frame.pack(fill="x", padx=10, pady=10)

        self.train_direction = tk.StringVar(value="de_to_en")

        ttk.Radiobutton(direction_frame, text="Deutsch → Englisch",
                        variable=self.train_direction, value="de_to_en").pack(side="left", padx=5, pady=5)
        ttk.Radiobutton(direction_frame, text="Englisch → Deutsch",
                        variable=self.train_direction, value="en_to_de").pack(side="left", padx=5, pady=5)
        ttk.Radiobutton(direction_frame, text="Nur Fehler trainieren",
                        variable=self.train_direction, value="errors_only").pack(side="left", padx=5, pady=5)
        ttk.Radiobutton(direction_frame, text="SRS-Training",
                        variable=self.train_direction, value="srs").pack(side="left", padx=5, pady=5)

        # Frage
        question_frame = ttk.LabelFrame(frame, text="Frage")
        question_frame.pack(fill="x", padx=10, pady=(0, 10))

        self.lbl_question_title = ttk.Label(question_frame, text="Frage:")
        self.lbl_question_title.pack(anchor="w", padx=5, pady=(5, 0))

        self.lbl_question = ttk.Label(
            question_frame,
            text="(Noch keine Vokabel geladen)",
            font=("Segoe UI", 12, "bold")
        )
        self.lbl_question.pack(anchor="w", padx=5, pady=(5, 8))

        # Antwort
        answer_frame = ttk.LabelFrame(frame, text="Antwort")
        answer_frame.pack(fill="x", padx=10, pady=(0, 10))

        ttk.Label(answer_frame, text="Deine Antwort:").pack(anchor="w", padx=5, pady=(5, 0))
        self.entry_answer = ttk.Entry(answer_frame, width=50)
        self.entry_answer.pack(anchor="w", padx=5, pady=(2, 8))

        # Buttons
        btn_frame = ttk.Frame(frame)
        btn_frame.pack(fill="x", padx=10, pady=(0, 10))

        btn_new_q = ttk.Button(btn_frame, text="🔄 Neue Frage", command=self.new_question)
        btn_new_q.pack(side="left", padx=5)

        btn_check = ttk.Button(btn_frame, text="✔️ Prüfen", command=self.check_answer)
        btn_check.pack(side="left", padx=5)

        # Ergebnis
        self.lbl_result = ttk.Label(frame, text="", font=("Segoe UI", 11))
        self.lbl_result.pack(anchor="w", padx=15, pady=(0, 10))

        # Info Fehleranzahl
        self.lbl_error_info = ttk.Label(frame, text="")
        self.lbl_error_info.pack(anchor="w", padx=15, pady=(0, 10))
        self.update_error_info()

    def new_question(self):
        direction = self.train_direction.get()

        if direction == "errors_only":
            if not self.error_vocab:
                messagebox.showinfo("Fehlertraining", "Keine Fehler vorhanden. Alles richtig gelernt!")
                return
            self.current_key = random.choice(list(self.error_vocab.keys()))
        elif direction == "srs":
            due_items = [
                key for key, data in self.srs_data.items()
                if data["next_due"] <= datetime.now()
            ]
            if not due_items:
                messagebox.showinfo("SRS", "Keine Vokabeln fällig. Alles gut gelernt!")
                return
            self.current_key = random.choice(due_items)
        else:
            if not self.keys:
                messagebox.showwarning("Keine Vokabeln", "Es sind noch keine Vokabeln vorhanden.")
                return
            self.current_key = random.choice(self.keys)

        if direction == "de_to_en":
            question_text = self.de_vocab.get(self.current_key, "")
            self.correct_answer = self.en_vocab.get(self.current_key, "")
            self.lbl_question_title.config(text="Übersetze ins Englische:")
        elif direction == "en_to_de":
            question_text = self.en_vocab.get(self.current_key, "")
            self.correct_answer = self.de_vocab.get(self.current_key, "")
            self.lbl_question_title.config(text="Übersetze ins Deutsche:")
        else:
            # Fehlertraining oder SRS: Richtung anhand vorhandener Daten
            # Standard: DE → EN
            question_text = self.de_vocab.get(self.current_key, "")
            self.correct_answer = self.en_vocab.get(self.current_key, "")
            self.lbl_question_title.config(text="Übersetze (Standard: DE → EN):")

        self.lbl_question.config(text=question_text)
        self.entry_answer.delete(0, tk.END)
        self.lbl_result.config(text="", foreground="black")

    def check_answer(self):
        if not self.current_key:
            messagebox.showinfo("Hinweis", "Bitte zuerst auf 'Neue Frage' klicken.")
            return

        user_answer = self.entry_answer.get().strip()
        if not user_answer:
            messagebox.showwarning("Keine Antwort", "Bitte eine Antwort eingeben.")
            return

        direction = self.train_direction.get()
        correct = user_answer.lower() == self.correct_answer.strip().lower()

        if correct:
            self.lbl_result.config(text="Richtig!", foreground="#107C10")
        else:
            self.lbl_result.config(
                text=f"Falsch. Richtige Antwort: {self.correct_answer}",
                foreground="#C50F1F"
            )

        # Fehler-Logik
        if correct:
            if direction == "errors_only":
                if self.current_key in self.error_vocab:
                    self.error_vocab.pop(self.current_key)
                    self.save_error_vocab()
                    self.update_error_info()
            elif direction in ("de_to_en", "en_to_de"):
                # Wenn im normalen Training falsch war, könnte sie in errors.ini stehen – hier nichts tun
                pass
        else:
            # Falsche Antwort → in errors.ini eintragen
            self.error_vocab[self.current_key] = self.correct_answer
            self.save_error_vocab()
            self.update_error_info()

        # SRS-Logik
        if direction == "srs":
            entry = self.srs_data.setdefault(
                self.current_key,
                {"level": 0, "next_due": datetime.now()}
            )
            if correct:
                entry["level"] = min(5, entry["level"] + 1)
                if entry["level"] == 0:
                    entry["next_due"] = datetime.now()
                elif entry["level"] == 1:
                    entry["next_due"] = datetime.now() + timedelta(minutes=10)
                elif entry["level"] == 2:
                    entry["next_due"] = datetime.now() + timedelta(hours=1)
                elif entry["level"] == 3:
                    entry["next_due"] = datetime.now() + timedelta(days=1)
                elif entry["level"] == 4:
                    entry["next_due"] = datetime.now() + timedelta(days=3)
                else:
                    entry["next_due"] = datetime.now() + timedelta(weeks=1)
            else:
                entry["level"] = 0
                entry["next_due"] = datetime.now()
            self.save_srs()
            self.refresh_srs_info()

    def update_error_info(self):
        count = len(self.error_vocab)
        self.lbl_error_info.config(text=f"Noch zu üben (Fehler): {count} Vokabel(n)")

    # ----------------- Tab: SRS-Übersicht -----------------

    def create_srs_tab(self):
        frame = self.frame_srs_info

        info_frame = ttk.LabelFrame(frame, text="SRS-Status")
        info_frame.pack(fill="x", padx=10, pady=10)

        self.lbl_srs_due = ttk.Label(info_frame, text="Fällige Vokabeln: 0")
        self.lbl_srs_due.pack(anchor="w", padx=5, pady=2)

        self.lbl_srs_total = ttk.Label(info_frame, text="Gesamt im SRS: 0")
        self.lbl_srs_total.pack(anchor="w", padx=5, pady=2)

        self.progress = ttk.Progressbar(info_frame, orient="horizontal", length=300, mode="determinate")
        self.progress.pack(anchor="w", padx=5, pady=8)

        self.lbl_srs_progress = ttk.Label(info_frame, text="Lernfortschritt: 0%")
        self.lbl_srs_progress.pack(anchor="w", padx=5, pady=2)

        # Tabelle
        table_frame = ttk.LabelFrame(frame, text="SRS-Vokabeln")
        table_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        columns = ("key", "level", "next_due")
        self.srs_tree = ttk.Treeview(table_frame, columns=columns, show="headings")
        self.srs_tree.heading("key", text="Key")
        self.srs_tree.heading("level", text="Level")
        self.srs_tree.heading("next_due", text="Nächste Wiederholung")

        self.srs_tree.column("key", width=150, anchor="w")
        self.srs_tree.column("level", width=60, anchor="center")
        self.srs_tree.column("next_due", width=200, anchor="w")

        self.srs_tree.pack(fill="both", expand=True, padx=5, pady=5)

        self.refresh_srs_info()

    def refresh_srs_info(self):
        total = len(self.srs_data)
        due = sum(1 for d in self.srs_data.values() if d["next_due"] <= datetime.now())

        self.lbl_srs_total.config(text=f"Gesamt im SRS: {total}")
        self.lbl_srs_due.config(text=f"Fällige Vokabeln: {due}")

        # Fortschritt (grob: je höher der Level, desto „gelernt“)
        if total > 0:
            max_score = total * 5
            score = sum(d["level"] for d in self.srs_data.values())
            progress = int((score / max_score) * 100)
        else:
            progress = 0

        self.progress["value"] = progress
        self.lbl_srs_progress.config(text=f"Lernfortschritt: {progress}%")

        # Tabelle aktualisieren
        for item in self.srs_tree.get_children():
            self.srs_tree.delete(item)

        for key, data in sorted(self.srs_data.items()):
            level = data["level"]
            next_due = data["next_due"].strftime("%Y-%m-%d %H:%M")
            self.srs_tree.insert("", "end", values=(key, level, next_due))


def apply_sun_valley_theme(root):
    # Erwartet: sun-valley.tcl im gleichen Ordner
    try:
        root.tk.call("source", "sun-valley.tcl")
        root.tk.call("set_theme", "light")
    except tk.TclError:
        # Falls Theme nicht gefunden wird, einfach Standard-ttk verwenden
        pass


if __name__ == "__main__":
    root = tk.Tk()
    apply_sun_valley_theme(root)
    app = VokabelTrainerApp(root)
    root.mainloop()
