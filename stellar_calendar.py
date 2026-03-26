#!/usr/bin/env python3
"""Stellar Calendar — A productivity calendar with a starry night theme."""

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import calendar
import json
import random
import math
import os
from datetime import datetime, date

# ── Paths ──────────────────────────────────────────────────────────────
DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tasks.json")

# ── Color palette ──────────────────────────────────────────────────────
BG_DARK = "#0a0e1a"
BG_MID = "#111827"
BG_CARD = "#1a2236"
BG_HOVER = "#243049"
ACCENT = "#7c83ff"
ACCENT_GLOW = "#a78bfa"
TEXT_PRIMARY = "#e2e8f0"
TEXT_DIM = "#64748b"
TEXT_MUTED = "#475569"
TODAY_RING = "#38bdf8"
STAR_COLORS = ["#ffffff", "#c4b5fd", "#93c5fd", "#fde68a", "#e2e8f0"]
PRIORITY_COLORS = {"high": "#ef4444", "medium": "#f59e0b", "low": "#22c55e"}


# ── Data helpers ───────────────────────────────────────────────────────
def load_tasks() -> dict:
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r") as f:
            return json.load(f)
    return {}


def save_tasks(data: dict):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=2)


# ── Star field on a Canvas ────────────────────────────────────────────
class StarField:
    """Draws and twinkles stars on a given canvas."""

    def __init__(self, canvas: tk.Canvas, count: int = 200):
        self.canvas = canvas
        self.stars: list[dict] = []
        self.count = count
        self._after_id = None

    def generate(self):
        w = self.canvas.winfo_width() or 1200
        h = self.canvas.winfo_height() or 800
        for s in self.stars:
            self.canvas.delete(s["id"])
        self.stars.clear()
        for _ in range(self.count):
            x = random.randint(0, w)
            y = random.randint(0, h)
            r = random.uniform(0.3, 1.8)
            color = random.choice(STAR_COLORS)
            phase = random.uniform(0, 2 * math.pi)
            speed = random.uniform(0.02, 0.06)
            sid = self.canvas.create_oval(
                x - r, y - r, x + r, y + r, fill=color, outline=""
            )
            self.stars.append(
                {"id": sid, "x": x, "y": y, "r": r, "phase": phase, "speed": speed, "color": color}
            )

    def twinkle(self):
        for s in self.stars:
            s["phase"] += s["speed"]
            factor = 0.4 + 0.6 * ((math.sin(s["phase"]) + 1) / 2)
            r = s["r"] * factor
            self.canvas.coords(
                s["id"], s["x"] - r, s["y"] - r, s["x"] + r, s["y"] + r
            )
        self._after_id = self.canvas.after(60, self.twinkle)

    def stop(self):
        if self._after_id:
            self.canvas.after_cancel(self._after_id)


# ── Shooting star effect ──────────────────────────────────────────────
class ShootingStar:
    """Occasional shooting star streaking across the canvas."""

    def __init__(self, canvas: tk.Canvas):
        self.canvas = canvas
        self._after_id = None
        self._trail_ids: list[int] = []

    def schedule(self):
        delay = random.randint(4000, 12000)
        self._after_id = self.canvas.after(delay, self._fire)

    def _fire(self):
        w = self.canvas.winfo_width() or 1200
        h = self.canvas.winfo_height() or 800
        x = random.randint(int(w * 0.2), int(w * 0.8))
        y = random.randint(0, int(h * 0.4))
        self._animate(x, y, 0)

    def _animate(self, x, y, step):
        if step > 30:
            for tid in self._trail_ids:
                self.canvas.delete(tid)
            self._trail_ids.clear()
            self.schedule()
            return
        dx, dy = 4, 2
        nx, ny = x + dx, y + dy
        alpha_factor = max(0, 1 - step / 30)
        length = int(20 * alpha_factor)
        tid = self.canvas.create_line(
            nx, ny, nx - length, ny - length * 0.5,
            fill="#ffffff" if step < 10 else "#64748b",
            width=max(1, 2 * alpha_factor),
        )
        self._trail_ids.append(tid)
        if len(self._trail_ids) > 8:
            old = self._trail_ids.pop(0)
            self.canvas.delete(old)
        self.canvas.after(30, lambda: self._animate(nx, ny, step + 1))

    def stop(self):
        if self._after_id:
            self.canvas.after_cancel(self._after_id)


# ── Task dialog ───────────────────────────────────────────────────────
class TaskDialog(tk.Toplevel):
    """Modal dialog for adding/editing a task."""

    def __init__(self, parent, date_str: str, task: dict | None = None):
        super().__init__(parent)
        self.result: dict | None = None
        self.title("Edit Task" if task else "New Task")
        self.configure(bg=BG_DARK)
        self.resizable(False, False)
        self.grab_set()
        self.transient(parent)

        pad = {"padx": 16, "pady": 6}

        tk.Label(self, text=date_str, font=("Segoe UI", 12, "bold"),
                 bg=BG_DARK, fg=ACCENT_GLOW).pack(**pad, anchor="w")

        tk.Label(self, text="Task", font=("Segoe UI", 10),
                 bg=BG_DARK, fg=TEXT_DIM).pack(padx=16, anchor="w")
        self.entry_name = tk.Entry(self, font=("Segoe UI", 11), width=36,
                                   bg=BG_CARD, fg=TEXT_PRIMARY, insertbackground=TEXT_PRIMARY,
                                   relief="flat", bd=0, highlightthickness=1,
                                   highlightcolor=ACCENT, highlightbackground=BG_HOVER)
        self.entry_name.pack(padx=16, pady=(2, 8), ipady=4)

        tk.Label(self, text="Priority", font=("Segoe UI", 10),
                 bg=BG_DARK, fg=TEXT_DIM).pack(padx=16, anchor="w")
        self.priority_var = tk.StringVar(value="medium")
        pf = tk.Frame(self, bg=BG_DARK)
        pf.pack(padx=16, anchor="w", pady=(0, 8))
        for p in ("low", "medium", "high"):
            tk.Radiobutton(pf, text=p.capitalize(), variable=self.priority_var, value=p,
                           bg=BG_DARK, fg=PRIORITY_COLORS[p], selectcolor=BG_CARD,
                           activebackground=BG_DARK, activeforeground=PRIORITY_COLORS[p],
                           font=("Segoe UI", 10)).pack(side="left", padx=(0, 12))

        tk.Label(self, text="Notes", font=("Segoe UI", 10),
                 bg=BG_DARK, fg=TEXT_DIM).pack(padx=16, anchor="w")
        self.text_notes = tk.Text(self, font=("Segoe UI", 10), width=36, height=3,
                                  bg=BG_CARD, fg=TEXT_PRIMARY, insertbackground=TEXT_PRIMARY,
                                  relief="flat", bd=0, highlightthickness=1,
                                  highlightcolor=ACCENT, highlightbackground=BG_HOVER)
        self.text_notes.pack(padx=16, pady=(2, 12))

        bf = tk.Frame(self, bg=BG_DARK)
        bf.pack(pady=(0, 14))
        self._btn(bf, "Save", self._on_save, ACCENT)
        self._btn(bf, "Cancel", self.destroy, TEXT_MUTED)
        if task:
            self._btn(bf, "Delete", self._on_delete, "#ef4444")

        if task:
            self.entry_name.insert(0, task.get("name", ""))
            self.priority_var.set(task.get("priority", "medium"))
            self.text_notes.insert("1.0", task.get("notes", ""))

        self.entry_name.focus_set()
        self.bind("<Return>", lambda e: self._on_save())
        self.bind("<Escape>", lambda e: self.destroy())

        # Center on parent
        self.update_idletasks()
        px = parent.winfo_rootx() + parent.winfo_width() // 2 - self.winfo_width() // 2
        py = parent.winfo_rooty() + parent.winfo_height() // 2 - self.winfo_height() // 2
        self.geometry(f"+{px}+{py}")

    def _btn(self, parent, text, cmd, color):
        b = tk.Button(parent, text=text, command=cmd, font=("Segoe UI", 10, "bold"),
                      bg=BG_CARD, fg=color, activebackground=BG_HOVER, activeforeground=color,
                      relief="flat", bd=0, padx=14, pady=4, cursor="hand2")
        b.pack(side="left", padx=6)

    def _on_save(self):
        name = self.entry_name.get().strip()
        if not name:
            self.entry_name.configure(highlightcolor="#ef4444")
            return
        self.result = {
            "name": name,
            "priority": self.priority_var.get(),
            "notes": self.text_notes.get("1.0", "end-1c").strip(),
            "done": False,
        }
        self.destroy()

    def _on_delete(self):
        self.result = "__delete__"
        self.destroy()


# ── Main application ──────────────────────────────────────────────────
class StellarCalendar(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("✦ Stellar Calendar")
        self.configure(bg=BG_DARK)
        self.geometry("1100x740")
        self.minsize(900, 600)

        self.tasks = load_tasks()
        self.current_year = datetime.now().year
        self.current_month = datetime.now().month

        # ── Background canvas (stars) ──
        self.bg_canvas = tk.Canvas(self, bg=BG_DARK, highlightthickness=0)
        self.bg_canvas.place(relx=0, rely=0, relwidth=1, relheight=1)
        self.star_field = StarField(self.bg_canvas, count=220)
        self.shooting_star = ShootingStar(self.bg_canvas)

        # ── Main frame on top of canvas ──
        self.main_frame = tk.Frame(self, bg="")  # transparent-ish
        self.main_frame.place(relx=0.03, rely=0.02, relwidth=0.94, relheight=0.96)

        self._build_header()
        self._build_calendar_grid()
        self._build_sidebar()

        self.after(100, self._init_stars)
        self.bind("<Configure>", self._on_resize)
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # ── Header ─────────────────────────────────────────────────────
    def _build_header(self):
        hf = tk.Frame(self.main_frame, bg=BG_DARK)
        hf.pack(fill="x", pady=(0, 10))

        self.lbl_month = tk.Label(hf, text="", font=("Segoe UI", 22, "bold"),
                                  bg=BG_DARK, fg=TEXT_PRIMARY)
        self.lbl_month.pack(side="left")

        nav = tk.Frame(hf, bg=BG_DARK)
        nav.pack(side="right")
        for txt, cmd in [("◀", self._prev_month), ("Today", self._go_today), ("▶", self._next_month)]:
            b = tk.Button(nav, text=txt, command=cmd, font=("Segoe UI", 11, "bold"),
                          bg=BG_CARD, fg=ACCENT_GLOW, activebackground=BG_HOVER,
                          activeforeground=ACCENT, relief="flat", bd=0,
                          padx=12, pady=2, cursor="hand2")
            b.pack(side="left", padx=3)

    # ── Calendar grid ──────────────────────────────────────────────
    def _build_calendar_grid(self):
        self.cal_frame = tk.Frame(self.main_frame, bg=BG_DARK)
        self.cal_frame.pack(fill="both", expand=True, side="left", padx=(0, 12))

        # Day-of-week headers
        header = tk.Frame(self.cal_frame, bg=BG_DARK)
        header.pack(fill="x")
        for i, day in enumerate(["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]):
            fg = TEXT_DIM if i < 5 else ACCENT_GLOW
            tk.Label(header, text=day, font=("Segoe UI", 10, "bold"),
                     bg=BG_DARK, fg=fg, width=10).pack(side="left", expand=True)

        self.grid_frame = tk.Frame(self.cal_frame, bg=BG_DARK)
        self.grid_frame.pack(fill="both", expand=True)
        self.day_cells: list[tk.Canvas] = []
        self._render_month()

    # ── Sidebar ────────────────────────────────────────────────────
    def _build_sidebar(self):
        sf = tk.Frame(self.main_frame, bg=BG_CARD, width=260,
                      highlightthickness=1, highlightbackground=BG_HOVER)
        sf.pack(fill="y", side="right")
        sf.pack_propagate(False)

        tk.Label(sf, text="⚡ Today's Focus", font=("Segoe UI", 13, "bold"),
                 bg=BG_CARD, fg=ACCENT_GLOW).pack(padx=14, pady=(14, 4), anchor="w")

        self.sidebar_list = tk.Frame(sf, bg=BG_CARD)
        self.sidebar_list.pack(fill="both", expand=True, padx=10, pady=6)

        # Stats
        self.lbl_stats = tk.Label(sf, text="", font=("Segoe UI", 9),
                                  bg=BG_CARD, fg=TEXT_DIM, justify="left")
        self.lbl_stats.pack(padx=14, pady=(4, 14), anchor="w")

    def _refresh_sidebar(self):
        for w in self.sidebar_list.winfo_children():
            w.destroy()
        today_key = date.today().isoformat()
        tasks = self.tasks.get(today_key, [])
        if not tasks:
            tk.Label(self.sidebar_list, text="No tasks today.\nClick a day to add one!",
                     font=("Segoe UI", 10), bg=BG_CARD, fg=TEXT_DIM,
                     justify="left").pack(anchor="w", pady=8)
        else:
            for i, t in enumerate(tasks):
                tf = tk.Frame(self.sidebar_list, bg=BG_CARD)
                tf.pack(fill="x", pady=2)
                color = PRIORITY_COLORS.get(t.get("priority", "medium"), TEXT_DIM)
                dot = "●" if not t.get("done") else "✓"
                dot_fg = color if not t.get("done") else "#22c55e"
                tk.Label(tf, text=dot, font=("Segoe UI", 10), bg=BG_CARD,
                         fg=dot_fg).pack(side="left", padx=(0, 6))
                name = t.get("name", "Untitled")
                font_style = ("Segoe UI", 10, "overstrike") if t.get("done") else ("Segoe UI", 10)
                lbl = tk.Label(tf, text=name, font=font_style, bg=BG_CARD,
                               fg=TEXT_PRIMARY if not t.get("done") else TEXT_DIM,
                               cursor="hand2")
                lbl.pack(side="left", fill="x")
                lbl.bind("<Button-1>", lambda e, idx=i: self._toggle_done(today_key, idx))

        # Stats
        total = sum(len(v) for v in self.tasks.values())
        done = sum(1 for v in self.tasks.values() for t in v if t.get("done"))
        self.lbl_stats.configure(
            text=f"Total tasks: {total}  |  Done: {done}\nMonth tasks: {self._month_task_count()}"
        )

    def _toggle_done(self, key, idx):
        self.tasks[key][idx]["done"] = not self.tasks[key][idx]["done"]
        save_tasks(self.tasks)
        self._refresh_sidebar()
        self._render_month()

    def _month_task_count(self) -> int:
        count = 0
        for key, tasks in self.tasks.items():
            try:
                d = date.fromisoformat(key)
                if d.year == self.current_year and d.month == self.current_month:
                    count += len(tasks)
            except ValueError:
                pass
        return count

    # ── Render month ───────────────────────────────────────────────
    def _render_month(self):
        for w in self.grid_frame.winfo_children():
            w.destroy()
        self.day_cells.clear()

        self.lbl_month.configure(
            text=f"{calendar.month_name[self.current_month]} {self.current_year}"
        )

        cal = calendar.monthcalendar(self.current_year, self.current_month)
        today = date.today()

        for row_idx, week in enumerate(cal):
            row_frame = tk.Frame(self.grid_frame, bg=BG_DARK)
            row_frame.pack(fill="both", expand=True, pady=1)
            for col_idx, day in enumerate(week):
                cell = tk.Canvas(row_frame, bg=BG_CARD, highlightthickness=0,
                                 cursor="hand2" if day else "")
                cell.pack(side="left", fill="both", expand=True, padx=1)

                if day == 0:
                    cell.configure(bg=BG_DARK)
                    continue

                d = date(self.current_year, self.current_month, day)
                key = d.isoformat()
                is_today = d == today
                tasks = self.tasks.get(key, [])

                if is_today:
                    cell.configure(highlightthickness=2, highlightbackground=TODAY_RING)

                # Day number
                fg = TEXT_PRIMARY if col_idx < 5 else ACCENT_GLOW
                cell.create_text(8, 6, text=str(day), anchor="nw",
                                 font=("Segoe UI", 11, "bold" if is_today else "normal"),
                                 fill=TODAY_RING if is_today else fg)

                # Task dots
                dot_x = 8
                for t in tasks[:5]:
                    color = PRIORITY_COLORS.get(t.get("priority", "medium"), TEXT_DIM)
                    if t.get("done"):
                        color = TEXT_MUTED
                    cell.create_oval(dot_x, 28, dot_x + 6, 34, fill=color, outline="")
                    dot_x += 9
                if len(tasks) > 5:
                    cell.create_text(dot_x + 2, 31, text=f"+{len(tasks) - 5}",
                                     anchor="w", font=("Segoe UI", 7), fill=TEXT_DIM)

                # Task name preview
                if tasks:
                    preview = tasks[0].get("name", "")[:14]
                    cell.create_text(8, 42, text=preview, anchor="nw",
                                     font=("Segoe UI", 8), fill=TEXT_DIM)

                cell.bind("<Button-1>", lambda e, k=key: self._on_day_click(k))
                cell.bind("<Enter>", lambda e, c=cell: c.configure(bg=BG_HOVER))
                cell.bind("<Leave>", lambda e, c=cell, it=is_today:
                          c.configure(bg=BG_CARD))

                self.day_cells.append(cell)

        self._refresh_sidebar()

    def _on_day_click(self, date_key: str):
        tasks = self.tasks.get(date_key, [])
        if tasks:
            # Show a picker: edit existing or add new
            menu = tk.Menu(self, tearoff=0, bg=BG_CARD, fg=TEXT_PRIMARY,
                           activebackground=ACCENT, activeforeground="#fff",
                           font=("Segoe UI", 10))
            menu.add_command(label="＋ New task", command=lambda: self._add_task(date_key))
            menu.add_separator()
            for i, t in enumerate(tasks):
                dot = "✓ " if t.get("done") else "○ "
                menu.add_command(label=f"{dot}{t['name']}",
                                 command=lambda idx=i: self._edit_task(date_key, idx))
            menu.post(self.winfo_pointerx(), self.winfo_pointery())
        else:
            self._add_task(date_key)

    def _add_task(self, date_key: str):
        dlg = TaskDialog(self, date_key)
        self.wait_window(dlg)
        if dlg.result and dlg.result != "__delete__":
            self.tasks.setdefault(date_key, []).append(dlg.result)
            save_tasks(self.tasks)
            self._render_month()

    def _edit_task(self, date_key: str, idx: int):
        task = self.tasks[date_key][idx]
        dlg = TaskDialog(self, date_key, task=task)
        self.wait_window(dlg)
        if dlg.result == "__delete__":
            self.tasks[date_key].pop(idx)
            if not self.tasks[date_key]:
                del self.tasks[date_key]
            save_tasks(self.tasks)
            self._render_month()
        elif dlg.result:
            dlg.result["done"] = task.get("done", False)
            self.tasks[date_key][idx] = dlg.result
            save_tasks(self.tasks)
            self._render_month()

    # ── Navigation ─────────────────────────────────────────────────
    def _prev_month(self):
        if self.current_month == 1:
            self.current_month = 12
            self.current_year -= 1
        else:
            self.current_month -= 1
        self._render_month()

    def _next_month(self):
        if self.current_month == 12:
            self.current_month = 1
            self.current_year += 1
        else:
            self.current_month += 1
        self._render_month()

    def _go_today(self):
        self.current_year = datetime.now().year
        self.current_month = datetime.now().month
        self._render_month()

    # ── Stars lifecycle ────────────────────────────────────────────
    def _init_stars(self):
        self.star_field.generate()
        self.star_field.twinkle()
        self.shooting_star.schedule()

    def _on_resize(self, event):
        if event.widget == self:
            self.star_field.generate()

    def _on_close(self):
        self.star_field.stop()
        self.shooting_star.stop()
        save_tasks(self.tasks)
        self.destroy()


if __name__ == "__main__":
    app = StellarCalendar()
    app.mainloop()
