# AGENTS.md

Single-file Python desktop alarm clock (CustomTkinter + pygame). UI text and comments are Indonesian; keep new user-facing strings in Indonesian.

## Run

```
pip install customtkinter pygame
python alarm_clock.py
```

No tests, linter, build step, or dependency manifest exist. Verify changes by launching the GUI.

## Gotchas

- `alarm_clock.py` is the whole app (UI, persistence, alarm scheduler). There are no packages or modules to split it into.
- The data store is `alarms.json` next to `alarm_clock.py` (`BASE_DIR`), so the launch directory does not matter.
- `pygame.mixer.init()` runs at import time, so the module cannot be imported without an audio device; don't add import-based or headless checks.
- `alarms.json` contains absolute machine-specific paths to song files. Treat it as local state, not a portable fixture.
- `alarm_loop` runs in a daemon thread over a snapshot of `self.alarms`; UI work is marshalled with `self.after(0, ...)`. Keep persistence and list mutation on the UI thread.
- Alarm schema: `id`, `hour`, `minute`, `days` (Mon=0 … Sun=6; empty list = one-shot, auto-disabled after firing), `song`, `enabled`, `label`.
- `load_alarms()` normalizes old entries, filling missing fields such as `label`.
