import tkinter as tk
from tkinter import ttk
import winsound
import threading
import time
import os
import sys

def resource_path(relative_path):
    """Get absolute path to resource, works for dev and PyInstaller."""
    try:
        base_path = sys._MEIPASS
    except AttributeError:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)


class PomodoroTimer:
    # Default durations in seconds
    WORK_TIME = 25 * 60
    SHORT_BREAK = 5 * 60
    LONG_BREAK = 15 * 60

    COLORS = {
        "work":       {"bg": "#2d1b2e", "fg": "#ff6b6b", "accent": "#e74c3c", "bar": "#c0392b"},
        "short_break": {"bg": "#1a2e1a", "fg": "#6bff6b", "accent": "#2ecc71", "bar": "#27ae60"},
        "long_break":  {"bg": "#1a2a3e", "fg": "#6bb5ff", "accent": "#3498db", "bar": "#2980b9"},
    }

    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Tomato Timer")
        self.root.geometry("420x520")
        self.root.resizable(False, False)
        self.root.configure(bg="#1e1e2e")

        # Force window to stay on top initially
        self.root.attributes("-topmost", True)

        # State
        self.mode = "work"              # work | short_break | long_break
        self.remaining = self.WORK_TIME
        self.running = False
        self.sessions_completed = 0
        self.timer_thread = None
        self._pause_lock = threading.Lock()

        self._build_ui()
        self._apply_theme()
        self._update_display()

        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.mainloop()

    # ------------------------------------------------------------------ UI
    def _build_ui(self):
        # --- Title / mode label
        self.lbl_mode = tk.Label(
            self.root, text="Tomato Timer", font=("Segoe UI", 16, "bold"),
            fg="#cdd6f4", bg="#1e1e2e",
        )
        self.lbl_mode.pack(pady=(30, 5))

        # --- Timer display (HH:MM:SS)
        self.lbl_timer = tk.Label(
            self.root, text="25:00", font=("Segoe UI", 56, "bold"),
            fg="#ff6b6b", bg="#1e1e2e",
        )
        self.lbl_timer.pack(pady=(10, 5))

        # --- Progress bar
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "TProgressbar", troughcolor="#313244", background="#c0392b",
            bordercolor="#313244", lightcolor="#c0392b", darkcolor="#c0392b",
            thickness=10,
        )
        self.progress = ttk.Progressbar(
            self.root, style="TProgressbar", length=320, mode="determinate",
        )
        self.progress["maximum"] = self.WORK_TIME
        self.progress["value"] = self.WORK_TIME
        self.progress.pack(pady=(5, 20))

        # --- Session counter
        self.lbl_sessions = tk.Label(
            self.root, text="Pomodoros done: 0", font=("Segoe UI", 10),
            fg="#a6adc8", bg="#1e1e2e",
        )
        self.lbl_sessions.pack(pady=(0, 15))

        # --- Mode selector
        btn_frame = tk.Frame(self.root, bg="#1e1e2e")
        btn_frame.pack(pady=(0, 10))

        self.btn_work = tk.Button(
            btn_frame, text="Focus", width=9, font=("Segoe UI", 10, "bold"),
            command=lambda: self._switch_mode("work"),
            relief="flat", borderwidth=0,
        )
        self.btn_work.pack(side="left", padx=4)

        self.btn_short = tk.Button(
            btn_frame, text="Short Break", width=10, font=("Segoe UI", 10),
            command=lambda: self._switch_mode("short_break"),
            relief="flat", borderwidth=0,
        )
        self.btn_short.pack(side="left", padx=4)

        self.btn_long = tk.Button(
            btn_frame, text="Long Break", width=10, font=("Segoe UI", 10),
            command=lambda: self._switch_mode("long_break"),
            relief="flat", borderwidth=0,
        )
        self.btn_long.pack(side="left", padx=4)

        # --- Control buttons
        ctrl_frame = tk.Frame(self.root, bg="#1e1e2e")
        ctrl_frame.pack(pady=(15, 10))

        self.btn_start = tk.Button(
            ctrl_frame, text="▶  Start", width=11, font=("Segoe UI", 11, "bold"),
            command=self._toggle_run,
            relief="flat", borderwidth=0,
        )
        self.btn_start.pack(side="left", padx=5)

        self.btn_reset = tk.Button(
            ctrl_frame, text="↺  Reset", width=11, font=("Segoe UI", 11),
            command=self._reset,
            relief="flat", borderwidth=0,
        )
        self.btn_reset.pack(side="left", padx=5)

        # --- Topmost toggle
        self.topmost_var = tk.BooleanVar(value=True)
        self.chk_topmost = tk.Checkbutton(
            self.root, text="Stay on top", variable=self.topmost_var,
            command=self._toggle_topmost,
            font=("Segoe UI", 9), fg="#a6adc8", bg="#1e1e2e",
            selectcolor="#313244", activebackground="#1e1e2e",
            activeforeground="#cdd6f4",
        )
        self.chk_topmost.pack(pady=(12, 30))

    # ------------------------------------------------------------------ theme
    def _apply_theme(self):
        palette = self.COLORS[self.mode]
        self.root.configure(bg=palette["bg"])
        self.lbl_mode.configure(bg=palette["bg"])
        self.lbl_timer.configure(fg=palette["fg"], bg=palette["bg"])
        self.lbl_sessions.configure(bg=palette["bg"])
        for child in self.root.winfo_children():
            if isinstance(child, tk.Frame):
                child.configure(bg=palette["bg"])
            if isinstance(child, tk.Checkbutton):
                child.configure(bg=palette["bg"])

        # Mode buttons
        self.btn_work.configure(
            bg=palette["bg"], fg=palette["fg"],
            activebackground=palette["bg"],
        )
        self.btn_short.configure(
            bg=palette["bg"], fg=palette["fg"],
            activebackground=palette["bg"],
        )
        self.btn_long.configure(
            bg=palette["bg"], fg=palette["fg"],
            activebackground=palette["bg"],
        )

        # Control buttons
        self.btn_start.configure(
            bg=palette["accent"], fg="#ffffff",
            activebackground=palette["accent"], activeforeground="#ffffff",
        )
        self.btn_reset.configure(
            bg=palette["bg"], fg=palette["fg"],
            activebackground=palette["bg"],
        )

        # Progress bar
        style = ttk.Style()
        style.configure("TProgressbar", background=palette["bar"])

        # Highlight active mode button
        active_btn = {"work": self.btn_work, "short_break": self.btn_short,
                       "long_break": self.btn_long}[self.mode]
        active_btn.configure(font=("Segoe UI", 10, "bold"), fg="#ffffff")

    # ------------------------------------------------------------------ state
    def _switch_mode(self, mode):
        if self.running:
            self._stop_timer()
        self.mode = mode
        durations = {"work": self.WORK_TIME, "short_break": self.SHORT_BREAK,
                      "long_break": self.LONG_BREAK}
        self.remaining = durations[mode]
        self.progress["maximum"] = self.remaining
        self.progress["value"] = self.remaining
        titles = {"work": "Focus", "short_break": "Short Break", "long_break": "Long Break"}
        self.lbl_mode.configure(text=titles[mode])
        self._apply_theme()
        self._update_display()
        self.btn_start.configure(text="▶  Start")

    def _toggle_run(self):
        if self.running:
            self._stop_timer()
            self.btn_start.configure(text="▶  Start")
        else:
            self._start_timer()
            self.btn_start.configure(text="⏸  Pause")

    def _start_timer(self):
        self.running = True
        self.timer_thread = threading.Thread(target=self._countdown, daemon=True)
        self.timer_thread.start()

    def _stop_timer(self):
        self.running = False

    def _reset(self):
        self._stop_timer()
        durations = {"work": self.WORK_TIME, "short_break": self.SHORT_BREAK,
                      "long_break": self.LONG_BREAK}
        self.remaining = durations[self.mode]
        self.progress["maximum"] = self.remaining
        self.progress["value"] = self.remaining
        self._update_display()
        self.btn_start.configure(text="▶  Start")

    # ------------------------------------------------------------------ core
    def _countdown(self):
        while self.running and self.remaining > 0:
            time.sleep(0.1)
            if not self.running:
                return
            self.remaining -= 0.1
            self.remaining = max(0, self.remaining)
            self.root.after(0, self._update_display)

        if self.remaining <= 0:
            self.running = False
            self.root.after(0, self._on_finish)

    def _update_display(self):
        total_seconds = int(self.remaining)
        minutes = total_seconds // 60
        seconds = total_seconds % 60
        self.lbl_timer.configure(text=f"{minutes:02d}:{seconds:02d}")
        self.progress["value"] = self.remaining

    def _on_finish(self):
        self._play_sound()
        if self.mode == "work":
            self.sessions_completed += 1
            self.lbl_sessions.configure(text=f"Pomodoros done: {self.sessions_completed}")
        self.btn_start.configure(text="▶  Start")

    def _play_sound(self):
        for _ in range(3):
            winsound.Beep(880, 150)
            time.sleep(0.1)
            winsound.Beep(1100, 300)
            time.sleep(0.15)

    # ------------------------------------------------------------------ helpers
    def _toggle_topmost(self):
        self.root.attributes("-topmost", self.topmost_var.get())

    def _on_close(self):
        self._stop_timer()
        self.root.destroy()


if __name__ == "__main__":
    PomodoroTimer()
