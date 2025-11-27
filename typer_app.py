from __future__ import annotations

"""
Accessibility-focused typing assistant with a Tkinter UI.
"""
import random
import threading
import time
import tkinter as tk
from tkinter import filedialog, ttk

import pyautogui


class TypingSettings:
    def __init__(self, char_min_ms: int = 40, char_max_ms: int = 180,
                 burst_min: int = 3, burst_max: int = 12,
                 rest_min_ms: int = 300, rest_max_ms: int = 1200,
                 countdown_seconds: int = 3):
        self.char_min_ms = char_min_ms
        self.char_max_ms = char_max_ms
        self.burst_min = burst_min
        self.burst_max = burst_max
        self.rest_min_ms = rest_min_ms
        self.rest_max_ms = rest_max_ms
        self.countdown_seconds = countdown_seconds

    def normalize(self) -> "TypingSettings":
        # Ensure minimums do not exceed maximums.
        if self.char_min_ms > self.char_max_ms:
            self.char_min_ms, self.char_max_ms = self.char_max_ms, self.char_min_ms
        if self.burst_min > self.burst_max:
            self.burst_min, self.burst_max = self.burst_max, self.burst_min
        if self.rest_min_ms > self.rest_max_ms:
            self.rest_min_ms, self.rest_max_ms = self.rest_max_ms, self.rest_min_ms
        return self


class TyperApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Accessible Typer")
        self.stop_event = threading.Event()
        self.typing_thread: threading.Thread | None = None
        self.total_chars = 0

        self._build_ui()

    def _build_ui(self) -> None:
        main = ttk.Frame(self.root, padding=12)
        main.grid(row=0, column=0, sticky="nsew")
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)

        header = ttk.Frame(main)
        header.grid(row=0, column=0, columnspan=4, sticky="ew")
        header.columnconfigure((0, 1, 2), weight=0)
        header.columnconfigure(3, weight=1)
        ttk.Label(header, text="Text to type:").grid(row=0, column=0, sticky="w")
        ttk.Button(header, text="Load file", command=self.load_text).grid(row=0, column=1, padx=(8, 4))
        ttk.Button(header, text="Clear", command=self.clear_text).grid(row=0, column=2)

        self.text_input = tk.Text(main, width=60, height=12, wrap="word")
        self.text_input.grid(row=1, column=0, columnspan=4, sticky="nsew", pady=(0, 8))
        main.rowconfigure(1, weight=1)
        main.columnconfigure(0, weight=1)

        controls = ttk.Frame(main)
        controls.grid(row=2, column=0, columnspan=4, sticky="ew", pady=4)
        controls.columnconfigure((0, 1, 2, 3), weight=1)

        self.char_min = self._scale(controls, 0, "Min char delay (ms)", 10, 300, 40)
        self.char_max = self._scale(controls, 1, "Max char delay (ms)", 30, 600, 180)
        self.burst_min = self._scale(controls, 2, "Min burst (chars)", 1, 25, 3)
        self.burst_max = self._scale(controls, 3, "Max burst (chars)", 1, 30, 12)

        self.rest_min = self._scale(controls, 0, "Min rest (ms)", 100, 2000, 300, row=1)
        self.rest_max = self._scale(controls, 1, "Max rest (ms)", 200, 4000, 1200, row=1)
        self.countdown = self._scale(controls, 2, "Start countdown (s)", 0, 10, 3, row=1)

        button_frame = ttk.Frame(main)
        button_frame.grid(row=3, column=0, columnspan=4, pady=6, sticky="ew")
        button_frame.columnconfigure((0, 1), weight=1)

        self.start_button = ttk.Button(button_frame, text="Start typing", command=self.start_typing)
        self.start_button.grid(row=0, column=0, padx=4, sticky="ew")

        self.stop_button = ttk.Button(button_frame, text="Stop", command=self.stop_typing, state="disabled")
        self.stop_button.grid(row=0, column=1, padx=4, sticky="ew")

        self.status_var = tk.StringVar(value="Ready. Configure settings, then press Start.")
        self.status_label = ttk.Label(main, textvariable=self.status_var, foreground="blue")
        self.status_label.grid(row=4, column=0, columnspan=4, sticky="w")

        self.progress_var = tk.StringVar(value="Characters typed: 0 / 0")
        self.progress_label = ttk.Label(main, textvariable=self.progress_var)
        self.progress_label.grid(row=5, column=0, columnspan=4, sticky="w", pady=(2, 0))

    def _scale(self, parent: ttk.Frame, column: int, label: str, from_: int, to: int, default: int,
               row: int = 0) -> tk.Scale:
        frame = ttk.Frame(parent)
        frame.grid(row=row, column=column, sticky="ew", padx=4, pady=2)
        ttk.Label(frame, text=label).pack(anchor="w")
        var = tk.DoubleVar(value=default)
        scale = tk.Scale(frame, from_=from_, to=to, orient="horizontal", variable=var,
                         showvalue=True, resolution=1)
        scale.pack(fill="x")
        return scale

    def load_text(self) -> None:
        file_path = filedialog.askopenfilename(
            title="Select text file",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
        )
        if not file_path:
            return

        try:
            with open(file_path, "r", encoding="utf-8") as handle:
                contents = handle.read()
            self.text_input.delete("1.0", tk.END)
            self.text_input.insert("1.0", contents)
            self.total_chars = len(contents)
            self._set_progress(0, self.total_chars)
            self._set_status(f"Loaded {len(contents)} characters from file.", "blue")
        except OSError as exc:
            self._set_status(f"Could not load file: {exc}", "red")

    def clear_text(self) -> None:
        self.text_input.delete("1.0", tk.END)
        self._set_status("Cleared text.", "blue")
        self.total_chars = 0
        self._set_progress(0, 0)

    def start_typing(self) -> None:
        if self.typing_thread and self.typing_thread.is_alive():
            return

        text = self.text_input.get("1.0", "end-1c")
        if not text.strip():
            self._set_status("Please enter some text before starting.", "red")
            return

        settings = TypingSettings(
            char_min_ms=int(self.char_min.get()),
            char_max_ms=int(self.char_max.get()),
            burst_min=int(self.burst_min.get()),
            burst_max=int(self.burst_max.get()),
            rest_min_ms=int(self.rest_min.get()),
            rest_max_ms=int(self.rest_max.get()),
            countdown_seconds=int(self.countdown.get()),
        ).normalize()

        self.stop_event.clear()
        self.total_chars = len(text)
        self._set_progress(0, self.total_chars)
        self._toggle_buttons(typing=True)
        self._set_status(
            f"Starting in {settings.countdown_seconds}s. Move focus to your target app.",
            "blue",
        )

        self.typing_thread = threading.Thread(
            target=self._type_text, args=(text, settings), daemon=True
        )
        self.typing_thread.start()

    def stop_typing(self) -> None:
        self.stop_event.set()
        self._set_status("Stopping...", "orange")

    def _toggle_buttons(self, typing: bool) -> None:
        self.start_button.config(state="disabled" if typing else "normal")
        self.stop_button.config(state="normal" if typing else "disabled")

    def _type_text(self, text: str, settings: TypingSettings) -> None:
        index = 0
        try:
            for remaining in range(settings.countdown_seconds, 0, -1):
                if self.stop_event.is_set():
                    self._finished("Cancelled before start.", "orange", typed=0, total=len(text))
                    return
                self._set_status(f"Typing in {remaining}...", "blue")
                time.sleep(1)

            self._set_status("Typing... Press Stop to interrupt.", "blue")
            pyautogui.PAUSE = 0
            while index < len(text):
                if self.stop_event.is_set():
                    self._finished("Typing stopped.", "orange", typed=index, total=len(text))
                    return

                burst_len = random.randint(settings.burst_min, settings.burst_max)
                for _ in range(burst_len):
                    if index >= len(text) or self.stop_event.is_set():
                        break
                    char = text[index]
                    pyautogui.typewrite(char)
                    time.sleep(random.uniform(settings.char_min_ms / 1000, settings.char_max_ms / 1000))
                    index += 1
                    self._set_progress(index, len(text))

                if index < len(text):
                    time.sleep(random.uniform(settings.rest_min_ms / 1000, settings.rest_max_ms / 1000))

            self._finished("Done.", "green", typed=len(text), total=len(text))
        except Exception as exc:  # noqa: BLE001
            self._finished(f"Error: {exc}", "red", typed=index, total=len(text))

    def _finished(self, message: str, color: str, *, typed: int | None = None, total: int | None = None) -> None:
        self.stop_event.set()
        self.root.after(0, lambda: self._toggle_buttons(typing=False))
        self._set_status(message, color)
        final_total = total if total is not None else self.total_chars
        final_typed = typed if typed is not None else final_total
        self._set_progress(final_typed, final_total)

    def _set_status(self, message: str, color: str) -> None:
        def update() -> None:
            self.status_var.set(message)
            self.status_label.config(foreground=color)

        self.root.after(0, update)

    def _set_progress(self, typed: int, total: int) -> None:
        def update() -> None:
            self.progress_var.set(f"Characters typed: {typed} / {total}")

        self.root.after(0, update)


def main() -> None:
    root = tk.Tk()
    TyperApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
