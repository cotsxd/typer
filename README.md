# typer

Accessibility-focused typing assistant with a simple Tkinter interface.

## Features
- Paste or type your text into the built-in editor.
- Tunable sliders for character delay, burst size, and rest pauses.
- Optional start countdown so you can switch focus to the target app.
- Stop button to cancel typing mid-stream.
- Load text from a file or clear the editor with one click.
- Live character counter while typing.

## Requirements
- Python 3.9+
- Tkinter (bundled with most desktop Python installs)
- [PyAutoGUI](https://pyautogui.readthedocs.io/) (install via `pip install -r requirements.txt`)

## Usage
1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Run the app:
   ```bash
   python typer_app.py
   ```
3. Enter or paste your text (or click **Load file**), adjust the sliders, then press **Start typing**.
4. When the countdown finishes, focus the destination window; the app will type for you.
5. Use **Stop** to halt typing at any time.

### Settings
- **Min/Max char delay (ms):** Range for per-character pauses.
- **Min/Max burst (chars):** Number of characters sent per burst.
- **Min/Max rest (ms):** Pause between bursts.
- **Start countdown (s):** Delay before typing begins.

> Only use automated typing in contexts where it is permitted and safe.
