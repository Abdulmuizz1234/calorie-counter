import json
import os
import tkinter as tk
from tkinter import messagebox
import math

# ── Data & constants ──────────────────────────────────────────────────────────
DATA_FILE = "data.json"
food_log = []
calorie_goal = 2000

# ── Design tokens ─────────────────────────────────────────────────────────────
BG          = "#1A1A2E"   # deep navy — main background
CARD        = "#16213E"   # slightly lighter navy — card surfaces
CARD2       = "#0F3460"   # medium navy — input fields, list rows
RASPBERRY   = "#E94560"   # vivid raspberry — primary action colour
TEAL        = "#0F9B8E"   # teal — progress ring, success states
TEAL_LIGHT  = "#1ECFC0"   # lighter teal — ring highlight
YELLOW      = "#F5A623"   # amber — warning state (near goal)
TEXT        = "#EAEAEA"   # near-white — primary text
MUTED       = "#7B8DB0"   # slate — secondary / hint text
WHITE       = "#FFFFFF"

FONT_HERO   = ("Helvetica", 42, "bold")   # giant calorie number
FONT_TITLE  = ("Helvetica", 16, "bold")   # section headers
FONT_SUB    = ("Helvetica", 12, "bold")   # sub-labels
FONT_BODY   = ("Helvetica", 11)           # general text
FONT_SMALL  = ("Helvetica", 9)            # hints, captions
FONT_BADGE  = ("Helvetica", 10, "bold")   # goal badge

RING_SIZE   = 200   # canvas size for the progress ring
RING_W      = 18    # stroke width of the ring arc

# ── Save / Load ───────────────────────────────────────────────────────────────
def save_data():
    with open(DATA_FILE, "w") as f:
        json.dump({"food_log": food_log, "calorie_goal": calorie_goal}, f)

def load_data():
    global food_log, calorie_goal
    if not os.path.exists(DATA_FILE):
        return
    try:
        with open(DATA_FILE, "r") as f:
            data = json.load(f)
            food_log     = data.get("food_log", [])
            calorie_goal = data.get("calorie_goal", 2000)
    except Exception:
        pass


# ── Main application ──────────────────────────────────────────────────────────
class CalorieApp:

    def __init__(self, root):
        self.root = root
        self.root.title("🥗 Calorie Tracker")
        self.root.configure(bg=BG)
        self.root.resizable(False, False)

        # Animation state
        self._ring_target   = 0.0   # target ratio (0‒1) for the ring
        self._ring_current  = 0.0   # current animated ratio
        self._anim_job      = None  # reference to scheduled after() call

        load_data()
        self._build_ui()
        self._refresh(animate=False)   # initial draw, no animation

    # ─────────────────────────────────────────────────────────────────────────
    # UI Construction
    # ─────────────────────────────────────────────────────────────────────────
    def _build_ui(self):
        self._build_header()
        self._build_ring_section()
        self._build_add_section()
        self._build_log_section()

    # ── Header ────────────────────────────────────────────────────────────────
    def _build_header(self):
        hdr = tk.Frame(self.root, bg=CARD, pady=14)
        hdr.pack(fill="x")

        tk.Label(hdr, text="🥗  Calorie Tracker",
                 font=FONT_TITLE, bg=CARD, fg=TEXT).pack(side="left", padx=20)

        # Clickable goal badge — pill shape via padx/pady + relief
        self.goal_badge = tk.Label(
            hdr,
            text=f"🎯  {calorie_goal} kcal goal",
            font=FONT_BADGE,
            bg=CARD2, fg=TEAL_LIGHT,
            padx=12, pady=5,
            cursor="hand2"
        )
        self.goal_badge.pack(side="right", padx=20)
        self.goal_badge.bind("<Button-1>", lambda e: self._open_goal_dialog())
        # Hover effect
        self.goal_badge.bind("<Enter>", lambda e: self.goal_badge.config(bg=TEAL, fg=WHITE))
        self.goal_badge.bind("<Leave>", lambda e: self.goal_badge.config(bg=CARD2, fg=TEAL_LIGHT))

    # ── Progress ring ─────────────────────────────────────────────────────────
    def _build_ring_section(self):
        section = tk.Frame(self.root, bg=BG, pady=20)
        section.pack(fill="x")

        # Canvas for the circular ring
        self.ring_canvas = tk.Canvas(
            section,
            width=RING_SIZE, height=RING_SIZE,
            bg=BG, highlightthickness=0
        )
        self.ring_canvas.pack()

        # Status message below ring
        self.status_var = tk.StringVar(value="Add your first meal 🍽️")
        tk.Label(section, textvariable=self.status_var,
                 font=FONT_BODY, bg=BG, fg=MUTED).pack(pady=(4, 0))

    def _draw_ring(self, ratio, colour):
        """Draw the circular progress ring on the canvas."""
        c      = self.ring_canvas
        pad    = RING_W + 4          # padding so arc isn't clipped
        x0, y0 = pad, pad
        x1, y1 = RING_SIZE - pad, RING_SIZE - pad

        c.delete("all")

        # Background track (full grey circle)
        c.create_arc(x0, y0, x1, y1,
                     start=90, extent=359.9,
                     style="arc", outline="#2A2A4A", width=RING_W)

        # Filled arc (progress)
        if ratio > 0:
            extent = -min(ratio, 1.0) * 359.9   # negative = clockwise
            c.create_arc(x0, y0, x1, y1,
                         start=90, extent=extent,
                         style="arc", outline=colour, width=RING_W)

        # Centre text — big calorie number
        cx, cy   = RING_SIZE // 2, RING_SIZE // 2
        total    = sum(e["calories"] for e in food_log)
        pct      = int(min(ratio, 1.0) * 100)

        c.create_text(cx, cy - 18, text=str(total),
                      font=FONT_HERO, fill=colour)
        c.create_text(cx, cy + 22, text="kcal eaten",
                      font=FONT_SMALL, fill=MUTED)
        c.create_text(cx, cy + 38, text=f"{pct}% of goal",
                      font=FONT_SMALL, fill=MUTED)

    def _animate_ring(self):
        """Smoothly step the ring from _ring_current toward _ring_target."""
        diff = self._ring_target - self._ring_current
        if abs(diff) < 0.002:
            # Close enough — snap to target and stop
            self._ring_current = self._ring_target
            self._draw_ring(self._ring_current, self._ring_colour())
            self._anim_job = None
            return

        # Ease towards target (20% of remaining distance each frame)
        self._ring_current += diff * 0.18
        self._draw_ring(self._ring_current, self._ring_colour())

        # Schedule next frame in 16ms (~60 fps)
        self._anim_job = self.root.after(16, self._animate_ring)

    def _ring_colour(self):
        total     = sum(e["calories"] for e in food_log)
        remaining = calorie_goal - total
        if total >= calorie_goal:
            return RASPBERRY
        elif remaining <= 200:
            return YELLOW
        return TEAL

    # ── Add food section ──────────────────────────────────────────────────────
    def _build_add_section(self):
        section = tk.Frame(self.root, bg=BG, padx=30, pady=4)
        section.pack(fill="x")

        tk.Label(section, text="ADD FOOD",
                 font=FONT_SMALL, bg=BG, fg=MUTED).pack(anchor="w", pady=(0, 6))

        card = tk.Frame(section, bg=CARD, padx=20, pady=16)
        card.pack(fill="x")

        # Two input fields side by side
        fields = tk.Frame(card, bg=CARD)
        fields.pack(fill="x", pady=(0, 12))

        # Food name field
        left = tk.Frame(fields, bg=CARD)
        left.pack(side="left", fill="x", expand=True, padx=(0, 10))

        tk.Label(left, text="Food name", font=FONT_SMALL,
                 bg=CARD, fg=MUTED).pack(anchor="w")
        self.name_var = tk.StringVar()
        name_entry = tk.Entry(
            left, textvariable=self.name_var,
            font=FONT_BODY, bg=CARD2, fg=TEXT,
            insertbackground=TEXT,           # cursor colour
            relief="flat", bd=0
        )
        name_entry.pack(fill="x", ipady=8, pady=(3, 0))
        self._add_entry_underline(left, name_entry)
        # Press Enter in name field → jump to calories field
        name_entry.bind("<Return>", lambda e: self.cal_entry.focus())

        # Calories field
        right = tk.Frame(fields, bg=CARD)
        right.pack(side="left", padx=(0, 0))

        tk.Label(right, text="Calories", font=FONT_SMALL,
                 bg=CARD, fg=MUTED).pack(anchor="w")
        self.cal_var = tk.StringVar()
        self.cal_entry = tk.Entry(
            right, textvariable=self.cal_var,
            font=FONT_BODY, bg=CARD2, fg=TEXT,
            insertbackground=TEXT,
            relief="flat", bd=0, width=10
        )
        self.cal_entry.pack(fill="x", ipady=8, pady=(3, 0))
        self._add_entry_underline(right, self.cal_entry)
        # Press Enter in calories field → trigger add
        self.cal_entry.bind("<Return>", lambda e: self._add_food())

        # Add button — full width, pill feel via padx
        self.add_btn = tk.Button(
            card, text="＋  Add Food",
            font=FONT_SUB,
            bg=RASPBERRY, fg=WHITE,
            activebackground="#c73652", activeforeground=WHITE,
            relief="flat", bd=0,
            pady=10, cursor="hand2",
            command=self._add_food
        )
        self.add_btn.pack(fill="x")
        self._add_btn_hover(self.add_btn, RASPBERRY, "#c73652")

        # Feedback label
        self.feedback_var = tk.StringVar()
        self.feedback_lbl = tk.Label(
            card, textvariable=self.feedback_var,
            font=FONT_SMALL, bg=CARD, fg=TEAL
        )
        self.feedback_lbl.pack(pady=(8, 0))

    def _add_entry_underline(self, parent, entry):
        """Draws a thin coloured line under an entry field — cleaner than a border."""
        line = tk.Frame(parent, bg=CARD2, height=2)
        line.pack(fill="x")
        entry.bind("<FocusIn>",  lambda e: line.config(bg=TEAL))
        entry.bind("<FocusOut>", lambda e: line.config(bg=CARD2))

    def _add_btn_hover(self, btn, normal_colour, hover_colour):
        """Animate button colour on hover using config."""
        btn.bind("<Enter>", lambda e: btn.config(bg=hover_colour))
        btn.bind("<Leave>", lambda e: btn.config(bg=normal_colour))

    # ── Food log section ──────────────────────────────────────────────────────
    def _build_log_section(self):
        section = tk.Frame(self.root, bg=BG, padx=30, pady=12)
        section.pack(fill="both", expand=True)

        # Header row with total on the right
        header_row = tk.Frame(section, bg=BG)
        header_row.pack(fill="x", pady=(0, 6))

        tk.Label(header_row, text="TODAY'S LOG",
                 font=FONT_SMALL, bg=BG, fg=MUTED).pack(side="left")

        self.total_var = tk.StringVar(value="Total: 0 kcal")
        tk.Label(header_row, textvariable=self.total_var,
                 font=FONT_SMALL, bg=BG, fg=TEAL_LIGHT).pack(side="right")

        # Listbox card
        card = tk.Frame(section, bg=CARD, padx=0, pady=0)
        card.pack(fill="both", expand=True)

        scrollbar = tk.Scrollbar(card, troughcolor=CARD, bg=CARD2,
                                 activebackground=TEAL, relief="flat", bd=0)
        scrollbar.pack(side="right", fill="y", padx=(0, 2))

        self.listbox = tk.Listbox(
            card,
            font=FONT_BODY,
            bg=CARD, fg=TEXT,
            selectbackground=CARD2,
            selectforeground=TEAL_LIGHT,
            activestyle="none",          # removes the underline on hover
            relief="flat", bd=0,
            height=7,
            yscrollcommand=scrollbar.set
        )
        self.listbox.pack(side="left", fill="both", expand=True, padx=4, pady=4)
        scrollbar.config(command=self.listbox.yview)

        # Delete button row
        btn_row = tk.Frame(section, bg=BG)
        btn_row.pack(fill="x", pady=(6, 16))

        del_btn = tk.Button(
            btn_row, text="🗑  Remove selected",
            font=FONT_SMALL,
            bg=BG, fg=MUTED,
            activebackground=BG, activeforeground=RASPBERRY,
            relief="flat", bd=0,
            cursor="hand2",
            command=self._delete_selected
        )
        del_btn.pack(side="right")
        del_btn.bind("<Enter>", lambda e: del_btn.config(fg=RASPBERRY))
        del_btn.bind("<Leave>", lambda e: del_btn.config(fg=MUTED))

    # ─────────────────────────────────────────────────────────────────────────
    # Actions
    # ─────────────────────────────────────────────────────────────────────────
    def _add_food(self):
        name     = self.name_var.get().strip()
        cal_text = self.cal_var.get().strip()

        if not name:
            self._feedback("Enter a food name first", error=True)
            return
        if not cal_text:
            self._feedback("Enter the calories too", error=True)
            return
        try:
            calories = int(cal_text)
            if calories <= 0:
                raise ValueError
        except ValueError:
            self._feedback("Calories must be a number above 0", error=True)
            return

        food_log.append({"name": name, "calories": calories})
        save_data()

        self.name_var.set("")
        self.cal_var.set("")
        self.name_entry_focus()

        self._feedback(f"✓  {name} added")
        self._refresh(animate=True)

    def name_entry_focus(self):
        """Return focus to the name field after adding food."""
        for widget in self.root.winfo_children():
            self._focus_name_entry(widget)

    def _focus_name_entry(self, widget):
        for child in widget.winfo_children():
            if isinstance(child, tk.Entry) and child.cget("textvariable") == str(self.name_var):
                child.focus()
                return
            self._focus_name_entry(child)

    def _delete_selected(self):
        selection = self.listbox.curselection()
        if not selection:
            self._feedback("Click a food in the log to select it first", error=True)
            return
        index   = selection[0]
        removed = food_log.pop(index)
        save_data()
        self._feedback(f"Removed  {removed['name']}")
        self._refresh(animate=True)

    def _open_goal_dialog(self):
        global calorie_goal

        dialog = tk.Toplevel(self.root)
        dialog.title("Set Goal")
        dialog.configure(bg=BG)
        dialog.resizable(False, False)
        dialog.grab_set()

        tk.Label(dialog, text="Daily Calorie Goal",
                 font=FONT_TITLE, bg=BG, fg=TEXT).pack(padx=30, pady=(24, 4))
        tk.Label(dialog, text="How many calories do you want to eat today?",
                 font=FONT_SMALL, bg=BG, fg=MUTED).pack(padx=30)

        goal_var = tk.StringVar(value=str(calorie_goal))
        entry = tk.Entry(dialog, textvariable=goal_var,
                         font=("Helvetica", 20, "bold"),
                         bg=CARD2, fg=TEAL_LIGHT,
                         insertbackground=TEAL_LIGHT,
                         relief="flat", bd=0, justify="center", width=10)
        entry.pack(pady=(16, 4), ipady=10)
        tk.Frame(dialog, bg=TEAL, height=2, width=160).pack()

        def save_goal():
            global calorie_goal
            try:
                new_goal = int(goal_var.get())
                if new_goal <= 0:
                    raise ValueError
                calorie_goal = new_goal
                save_data()
                self._refresh(animate=True)
                dialog.destroy()
            except ValueError:
                messagebox.showerror("Invalid", "Please enter a whole number above 0")

        entry.bind("<Return>", lambda e: save_goal())

        save_btn = tk.Button(
            dialog, text="Save Goal",
            font=FONT_SUB,
            bg=TEAL, fg=WHITE,
            activebackground="#0d8277", activeforeground=WHITE,
            relief="flat", bd=0,
            padx=24, pady=10, cursor="hand2",
            command=save_goal
        )
        save_btn.pack(pady=(16, 24))
        self._add_btn_hover(save_btn, TEAL, "#0d8277")

        entry.focus()
        entry.select_range(0, "end")

    # ─────────────────────────────────────────────────────────────────────────
    # Refresh — redraws every dynamic element
    # ─────────────────────────────────────────────────────────────────────────
    def _refresh(self, animate=True):
        total     = sum(e["calories"] for e in food_log)
        remaining = calorie_goal - total

        # ── Listbox ──────────────────────────────────────────────────────────
        self.listbox.delete(0, "end")
        for i, entry in enumerate(food_log):
            row = f"   {entry['name']}   ·   {entry['calories']} kcal"
            self.listbox.insert("end", row)
            # Alternate row colours for readability
            self.listbox.itemconfig(i, bg=CARD if i % 2 == 0 else "#0D1B30")

        # ── Totals ───────────────────────────────────────────────────────────
        self.total_var.set(f"Total: {total} kcal")
        self.goal_badge.config(text=f"🎯  {calorie_goal} kcal goal")

        # ── Status message ────────────────────────────────────────────────────
        if total == 0:
            self.status_var.set("Add your first meal to get started 🍽️")
        elif total >= calorie_goal:
            self.status_var.set(f"⚠️  Goal reached!  {total - calorie_goal} kcal over")
        elif remaining <= 200:
            self.status_var.set(f"⚠️  Almost there — {remaining} kcal left")
        else:
            self.status_var.set(f"✓  {remaining} kcal remaining today")

        # ── Ring animation ────────────────────────────────────────────────────
        self._ring_target = total / calorie_goal if calorie_goal > 0 else 0

        if animate:
            # Cancel any in-progress animation before starting a new one
            if self._anim_job:
                self.root.after_cancel(self._anim_job)
            self._animate_ring()
        else:
            self._ring_current = self._ring_target
            self._draw_ring(self._ring_current, self._ring_colour())

    # ─────────────────────────────────────────────────────────────────────────
    # Helpers
    # ─────────────────────────────────────────────────────────────────────────
    def _feedback(self, message, error=False):
        colour = RASPBERRY if error else TEAL
        self.feedback_lbl.config(fg=colour)
        self.feedback_var.set(message)
        # Auto-clear after 3 seconds
        self.root.after(3000, lambda: self.feedback_var.set(""))


# ── Entry point ───────────────────────────────────────────────────────────────
root = tk.Tk()

# Centre the window on screen
w, h = 440, 720
sw   = root.winfo_screenwidth()
sh   = root.winfo_screenheight()
root.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//2}")

app = CalorieApp(root)
root.mainloop()
