import customtkinter as ctk
import tkinter as tk
from tkinter import filedialog, messagebox
import json
import os
import datetime
import pygame
import time
import uuid

import sys

def resource_path(name):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, name)

def set_window_icon(win):
    # CustomTkinter menimpa icon-nya sendiri sekitar 200 ms setelah jendela dibuat,
    # jadi icon harus dipasang sesudahnya.
    def _apply():
        try:
            win.iconbitmap(resource_path("icon.ico"))
        except Exception:
            pass
    win.after(300, _apply)

# ---------- Konfigurasi ----------
if getattr(sys, "frozen", False):
    BASE_DIR = os.path.dirname(sys.executable)   # folder tempat .exe berada
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ALARM_FILE = os.path.join(BASE_DIR, "alarms.json")
DAYS = ["Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min"]
DAYS_FULL = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
MONTHS_ID = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli",
             "Agustus", "September", "Oktober", "November", "Desember"]

# Palet warna premium
COLOR_BG = "#0b0d12"
COLOR_CARD = "#161922"
COLOR_CARD_HOVER = "#212532"
COLOR_BORDER = "#262b38"
COLOR_ACCENT = "#7c6cf0"
COLOR_ACCENT_HOVER = "#6a59e0"
COLOR_SUCCESS = "#00b894"
COLOR_DANGER = "#e17055"
COLOR_TEXT = "#eceef3"
COLOR_MUTED = "#8a8f9c"

try:
    pygame.mixer.init()
except Exception:
    pass

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("dark-blue")


# ---------- Helper audio (aman bila mixer gagal) ----------
def music_stop():
    try:
        pygame.mixer.music.stop()
    except Exception:
        pass


def music_busy():
    try:
        return pygame.mixer.music.get_busy()
    except Exception:
        return False


def music_volume(v):
    try:
        pygame.mixer.music.set_volume(float(v))
    except Exception:
        pass


def music_play(path, volume, loops=0):
    """Putar file audio. Melempar exception bila gagal."""
    if not path or not os.path.isfile(path):
        raise FileNotFoundError(f"File tidak ditemukan: {path or '(kosong)'}")
    pygame.mixer.music.stop()
    pygame.mixer.music.load(path)
    pygame.mixer.music.set_volume(volume)
    pygame.mixer.music.play(loops)


# ---------- Tooltip / popover ----------
class ToolTip:
    """Popover ringan agar pengguna tahu fungsi tombol/toggle."""

    def __init__(self, widget, text, delay=350):
        self.widget = widget
        self.text = text
        self.delay = delay
        self._after_id = None
        self._tip = None
        widget.bind("<Enter>", self._schedule, add="+")
        widget.bind("<Leave>", self._hide, add="+")
        widget.bind("<ButtonPress>", self._hide, add="+")
        widget.bind("<Destroy>", self._hide, add="+")

    def _schedule(self, _event=None):
        self._cancel()
        if self.text:
            self._after_id = self.widget.after(self.delay, self._show)

    def _cancel(self):
        if self._after_id is not None:
            try:
                self.widget.after_cancel(self._after_id)
            except Exception:
                pass
            self._after_id = None

    def _show(self):
        self._after_id = None
        if self._tip is not None or not self.text:
            return
        try:
            if not self.widget.winfo_exists():
                return
            tip = tk.Toplevel(self.widget)
            tip.wm_overrideredirect(True)
            tip.wm_attributes("-topmost", True)
            tip.configure(background=COLOR_ACCENT)
            inner = tk.Frame(tip, background=COLOR_CARD_HOVER)
            inner.pack(padx=1, pady=1)
            tk.Label(
                inner, text=self.text, justify="left",
                background=COLOR_CARD_HOVER, foreground=COLOR_TEXT,
                padx=10, pady=6, font=("Segoe UI", 9)).pack()
            tip.update_idletasks()

            x = self.widget.winfo_rootx() + 10
            y = self.widget.winfo_rooty() + self.widget.winfo_height() + 8
            tw, th = tip.winfo_reqwidth(), tip.winfo_reqheight()
            if y + th > tip.winfo_screenheight():
                y = self.widget.winfo_rooty() - th - 8
            x = max(0, min(x, tip.winfo_screenwidth() - tw))
            y = max(0, y)
            tip.wm_geometry(f"+{x}+{y}")
            self._tip = tip
        except tk.TclError:
            self._tip = None

    def _hide(self, _event=None):
        self._cancel()
        if self._tip is not None:
            try:
                self._tip.destroy()
            except Exception:
                pass
            self._tip = None


def add_tooltip(widget, text):
    widget._tooltip = ToolTip(widget, text)
    return widget


# ---------- Posisi tengah ----------
def center_window(win, parent, width, height):
    """Taruh jendela tepat di tengah jendela induk (memperhitungkan DPI)."""
    try:
        scale = win._get_window_scaling()
    except Exception:
        scale = 1.0
    parent.update_idletasks()
    x = parent.winfo_rootx() + max(int((parent.winfo_width() - width * scale) // 2), 0)
    y = parent.winfo_rooty() + max(int((parent.winfo_height() - height * scale) // 2), 0)
    win.geometry(f"{width}x{height}+{x}+{y}")


# ---------- Modal selalu di atas jendela utama ----------
def make_modal(window, parent, keep_topmost=False):
    """
    Pastikan Toplevel tampil DI ATAS jendela induk.
    CTkToplevel di Windows memanggil iconbitmap ~200ms setelah dibuat yang
    bisa menurunkan jendela ke belakang, jadi lift() diulang beberapa kali.
    """
    try:
        window.transient(parent)
    except tk.TclError:
        pass

    def _front(release=False):
        try:
            if not window.winfo_exists():
                return
            window.deiconify()
            window.lift()
            window.attributes("-topmost", True)
            window.focus_force()
            if release and not keep_topmost:
                window.after(150, _release)
        except tk.TclError:
            pass

    def _release():
        try:
            window.attributes("-topmost", False)
        except tk.TclError:
            pass

    def _grab(tries=0):
        try:
            if window.winfo_exists():
                window.grab_set()
        except tk.TclError:
            if tries < 10:
                window.after(100, lambda: _grab(tries + 1))

    _front()
    window.after(60, _front)
    window.after(260, _front)
    window.after(620, lambda: _front(release=True))
    window.after(300, _grab)


class AlarmApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Pilopa Alarm")
        self.geometry("1200x760")
        self.minsize(720, 560)
        self.configure(fg_color=COLOR_BG)

        self.alarms = self.load_alarms()
        self.preview_playing = None
        self._ring_win = None
        self._editor = None
        self._fired = set()
        self._fired_minute = None
        self._cols = None
        self._resize_job = None

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        self.build_header()
        self.build_toolbar()

        self.list_frame = ctk.CTkScrollableFrame(
            self, fg_color="transparent",
            scrollbar_button_color=COLOR_CARD_HOVER,
            scrollbar_button_hover_color=COLOR_ACCENT)
        self.list_frame.grid(row=2, column=0, sticky="nsew", padx=25, pady=(0, 20))

        self.refresh_alarm_list()
        self.update_clock()
        self.check_alarms()
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self.after(80, self.maximize_window)

    # ---------- Layar penuh & grid responsif ----------
    def maximize_window(self):
        try:
            self.state("zoomed")            # Windows
        except tk.TclError:
            try:
                self.attributes("-zoomed", True)   # Linux
            except tk.TclError:
                self.geometry(
                    f"{self.winfo_screenwidth()}x{self.winfo_screenheight()}+0+0")

    def on_close(self):
        music_stop()
        self.destroy()

    # ---------- Header ----------
    def build_header(self):
        header = ctk.CTkFrame(
            self, fg_color=COLOR_CARD, corner_radius=24,
            border_width=1, border_color=COLOR_BORDER)
        header.grid(row=0, column=0, sticky="ew", padx=25, pady=(25, 10))
        header.grid_columnconfigure(0, weight=1)

        self.clock_label = ctk.CTkLabel(
            header, text="00:00:00",
            font=ctk.CTkFont(size=58, weight="bold"),
            text_color=COLOR_TEXT)
        self.clock_label.grid(row=0, column=0, pady=(18, 0))

        self.date_label = ctk.CTkLabel(
            header, text="", font=ctk.CTkFont(size=14),
            text_color=COLOR_MUTED)
        self.date_label.grid(row=1, column=0)

        self.next_label = ctk.CTkLabel(
            header, text="", font=ctk.CTkFont(size=12, weight="bold"),
            text_color=COLOR_ACCENT, fg_color=COLOR_CARD_HOVER,
            corner_radius=12, height=28)
        self.next_label.grid(row=2, column=0, pady=(10, 18), ipadx=12)

    def update_clock(self):
        now = datetime.datetime.now()
        self.clock_label.configure(text=now.strftime("%H:%M:%S"))
        self.date_label.configure(
            text=f"{DAYS_FULL[now.weekday()]}, {now.day} "
                 f"{MONTHS_ID[now.month - 1]} {now.year}")
        self.next_label.configure(text=self.next_alarm_text(now))
        if self.preview_playing is not None and not music_busy():
            self.preview_playing = None
            self.refresh_alarm_list()
        self.after(1000, self.update_clock)

    def next_alarm_text(self, now):
        best = None
        for a in self.alarms:
            if not a.get("enabled"):
                continue
            days = a.get("days", [])
            for offset in range(0, 8):
                d = now.date() + datetime.timedelta(days=offset)
                if days and d.weekday() not in days:
                    continue
                dt = datetime.datetime.combine(
                    d, datetime.time(a["hour"], a["minute"]))
                if dt > now:
                    if best is None or dt < best:
                        best = dt
                    break
        if best is None:
            return "  Tidak ada alarm aktif  "
        diff = best - now
        total_min = int(diff.total_seconds() // 60) + 1
        d, rem = divmod(total_min, 1440)
        h, m = divmod(rem, 60)
        parts = []
        if d:
            parts.append(f"{d} hari")
        if h:
            parts.append(f"{h} jam")
        if m or not parts:
            parts.append(f"{m} mnt")
        return f"  ⏰ Alarm berikutnya {best.strftime('%H:%M')} • dalam {' '.join(parts)}  "

    # ---------- Toolbar ----------
    def build_toolbar(self):
        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.grid(row=1, column=0, sticky="ew", padx=25, pady=(5, 10))
        bar.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            bar, text="Alarm Saya",
            font=ctk.CTkFont(size=22, weight="bold"),
            text_color=COLOR_TEXT).grid(row=0, column=0, sticky="w")

        add_btn = ctk.CTkButton(
            bar, text="+  Tambah Alarm",
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color=COLOR_ACCENT, hover_color=COLOR_ACCENT_HOVER,
            corner_radius=14, height=40, width=170,
            command=self.open_alarm_editor)
        add_btn.grid(row=0, column=1, sticky="e")
        add_tooltip(add_btn, "Buat alarm baru")

    # ---------- Penyimpanan ----------
    def load_alarms(self):
        if not os.path.exists(ALARM_FILE):
            return []
        try:
            with open(ALARM_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            return []
        if not isinstance(data, list):
            return []
        return [self.normalize_alarm(i) for i in data if isinstance(i, dict)]

    def normalize_alarm(self, alarm):
        try:
            hour = int(alarm.get("hour", 7))
        except (TypeError, ValueError):
            hour = 7
        try:
            minute = int(alarm.get("minute", 0))
        except (TypeError, ValueError):
            minute = 0

        days = []
        raw_days = alarm.get("days", [])
        if isinstance(raw_days, list):
            for day in raw_days:
                try:
                    day_num = int(day)
                except (TypeError, ValueError):
                    continue
                if 0 <= day_num <= 6 and day_num not in days:
                    days.append(day_num)

        return {
            "id": str(alarm.get("id") or uuid.uuid4()),
            "hour": min(max(hour, 0), 23),
            "minute": min(max(minute, 0), 59),
            "days": sorted(days),
            "song": str(alarm.get("song") or ""),
            "enabled": bool(alarm.get("enabled", True)),
            "label": str(alarm.get("label") or ""),
            "snooze": bool(alarm.get("snooze", False)),
        }

    def save_alarms(self):
        tmp_file = f"{ALARM_FILE}.tmp"
        try:
            with open(tmp_file, "w", encoding="utf-8") as f:
                json.dump(self.alarms, f, indent=2, ensure_ascii=False)
            os.replace(tmp_file, ALARM_FILE)
        except OSError as e:
            messagebox.showerror("Error", f"Gagal menyimpan alarm: {e}", parent=self)

    # ---------- Daftar Alarm ----------
    def refresh_alarm_list(self):
        if self.preview_playing is not None and not music_busy():
            self.preview_playing = None
        for w in self.list_frame.winfo_children():
            w.destroy()

        if not self.alarms:
            ctk.CTkLabel(
                self.list_frame,
                text="🌙\n\nBelum ada alarm.\nTekan '+ Tambah Alarm' untuk mulai.",
                font=ctk.CTkFont(size=15),
                text_color=COLOR_MUTED).pack(pady=60)
            return

        ordered = sorted(self.alarms, key=lambda a: (a["hour"], a["minute"]))
        for alarm in ordered:
            self.create_alarm_card(alarm)

    def create_alarm_card(self, alarm):
        enabled = alarm["enabled"]
        card = ctk.CTkFrame(
            self.list_frame, fg_color=COLOR_CARD, corner_radius=18,
            border_width=1, border_color=COLOR_ACCENT if enabled else COLOR_BORDER,
            height=112)
        card.pack(fill="x", pady=7, padx=2)
        card.pack_propagate(False)
        label_max = 70
        song_max = 60

        # Waktu besar
        ctk.CTkLabel(
            card, text=f"{alarm['hour']:02d}:{alarm['minute']:02d}",
            font=ctk.CTkFont(size=36, weight="bold"),
            text_color=COLOR_TEXT if enabled else COLOR_MUTED,
            width=140).pack(side="left", padx=(18, 8))

        # Info tengah
        mid = ctk.CTkFrame(card, fg_color="transparent")
        mid.pack(side="left", fill="y", pady=14)

        label_raw = (alarm.get("label") or "").strip()
        label_text = label_raw or "Tanpa keterangan"
        if len(label_text) > label_max:
            label_text = label_text[:label_max - 3] + "..."
        if enabled:
            label_color = COLOR_TEXT if label_raw else COLOR_MUTED
        else:
            label_color = COLOR_MUTED
        ctk.CTkLabel(
            mid, text=label_text,
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color=label_color).pack(anchor="w")

        # Chip hari
        chips = ctk.CTkFrame(mid, fg_color="transparent")
        chips.pack(anchor="w", pady=(5, 0))
        if alarm["days"]:
            for i, d in enumerate(DAYS):
                on = i in alarm["days"]
                ctk.CTkLabel(
                    chips, text=d, width=32, height=20, corner_radius=7,
                    font=ctk.CTkFont(size=10, weight="bold"),
                    fg_color=(COLOR_ACCENT if enabled else COLOR_CARD_HOVER) if on
                    else "transparent",
                    text_color=("#ffffff" if on else COLOR_MUTED)
                ).pack(side="left", padx=1)
        else:
            ctk.CTkLabel(
                chips, text="Tunda" if alarm.get("snooze") else "Sekali",
                font=ctk.CTkFont(size=12, weight="bold"),
                text_color=COLOR_ACCENT if enabled else COLOR_MUTED).pack(side="left")

        song_name = os.path.basename(alarm["song"]) if alarm["song"] else "—"
        if len(song_name) > song_max:
            song_name = song_name[:song_max - 3] + "..."
        ctk.CTkLabel(
            mid, text=f"🎵 {song_name}", font=ctk.CTkFont(size=11),
            text_color=COLOR_MUTED).pack(anchor="w", pady=(4, 0))

        # Aksi kanan
        actions = ctk.CTkFrame(card, fg_color="transparent")
        actions.pack(side="right", padx=15)

        is_playing = self.preview_playing == alarm["id"]
        prev_btn = ctk.CTkButton(
            actions, text="⏹" if is_playing else "▶",
            width=38, height=38, corner_radius=12,
            fg_color=COLOR_CARD_HOVER, hover_color=COLOR_ACCENT,
            command=lambda a=alarm: self.preview_song(a))
        prev_btn.pack(side="left", padx=3)
        add_tooltip(prev_btn, "Putar atau hentikan pratinjau lagu alarm")

        edit_btn = ctk.CTkButton(
            actions, text="✏", width=38, height=38, corner_radius=12,
            fg_color=COLOR_CARD_HOVER, hover_color=COLOR_ACCENT,
            command=lambda a=alarm: self.open_alarm_editor(a))
        edit_btn.pack(side="left", padx=3)
        add_tooltip(edit_btn, "Edit waktu, hari, lagu, dan keterangan alarm")

        del_btn = ctk.CTkButton(
            actions, text="🗑", width=38, height=38, corner_radius=12,
            fg_color=COLOR_CARD_HOVER, hover_color=COLOR_DANGER,
            command=lambda a=alarm: self.delete_alarm(a))
        del_btn.pack(side="left", padx=3)
        add_tooltip(del_btn, "Hapus alarm ini")

        switch = ctk.CTkSwitch(
            actions, text="", width=50, progress_color=COLOR_ACCENT,
            command=lambda a=alarm: self.toggle_alarm(a))
        if enabled:
            switch.select()
        switch.pack(side="left", padx=(10, 0))
        add_tooltip(switch, "Aktifkan atau nonaktifkan alarm")

    # ---------- Aksi ----------
    def toggle_alarm(self, alarm):
        alarm["enabled"] = not alarm["enabled"]
        self.save_alarms()
        self.refresh_alarm_list()

    def delete_alarm(self, alarm):
        if not messagebox.askyesno(
                "Hapus Alarm", "Yakin ingin menghapus alarm ini?", parent=self):
            return
        if self.preview_playing == alarm["id"]:
            music_stop()
            self.preview_playing = None
        self.alarms = [a for a in self.alarms if a["id"] != alarm["id"]]
        self.save_alarms()
        self.refresh_alarm_list()

    def preview_song(self, alarm):
        if self.preview_playing == alarm["id"]:
            music_stop()
            self.preview_playing = None
        else:
            try:
                music_play(alarm["song"], 0.6)
                self.preview_playing = alarm["id"]
            except Exception as e:
                messagebox.showerror("Error", f"Gagal memutar: {e}", parent=self)
                return
        self.refresh_alarm_list()

    # ---------- Editor ----------
    def open_alarm_editor(self, alarm=None):
        # Hanya satu editor pada satu waktu
        if self._editor is not None:
            try:
                if self._editor.winfo_exists():
                    make_modal(self._editor, self)
                    return
            except tk.TclError:
                pass
        if self.preview_playing is not None:
            music_stop()
            self.preview_playing = None
            self.refresh_alarm_list()
        self._editor = AlarmEditor(self, alarm, self.on_alarm_saved)

    def on_alarm_saved(self, data):
        if data["id"] is None:
            data["id"] = str(uuid.uuid4())
            self.alarms.append(data)
        else:
            for i, a in enumerate(self.alarms):
                if a["id"] == data["id"]:
                    self.alarms[i] = data
                    break
        self.save_alarms()
        self.refresh_alarm_list()

    # ---------- Pengecek alarm (dijalankan di thread UI, tanpa thread lain) ----------
    def check_alarms(self):
        now = datetime.datetime.now()
        key_now = now.strftime("%Y%m%d%H%M")

        # Cache hanya berlaku untuk menit berjalan
        if key_now != self._fired_minute:
            self._fired_minute = key_now
            self._fired.clear()

        due = []
        for alarm in list(self.alarms):
            if not alarm.get("enabled"):
                continue
            if now.hour != alarm["hour"] or now.minute != alarm["minute"]:
                continue
            if alarm["id"] in self._fired:
                continue
            days = alarm.get("days", [])
            if days and now.weekday() not in days:
                continue
            self._fired.add(alarm["id"])
            due.append(alarm)

        if due:
            self.trigger_alarms(due)
        self.after(1000, self.check_alarms)

    def trigger_alarms(self, due):
        due_ids = {a["id"] for a in due}
        for a in due:
            if not a.get("days"):          # alarm sekali -> nonaktifkan
                a["enabled"] = False
        # Alarm tunda (snooze) dihapus otomatis setelah berbunyi
        self.alarms = [
            a for a in self.alarms
            if not (a["id"] in due_ids and a.get("snooze"))]
        self.save_alarms()
        self.refresh_alarm_list()
        # Alarm terbaru selalu menggantikan alarm yang sedang berbunyi
        self.show_ringing_window(due[-1])

    def dismiss_ringing(self):
        """Matikan suara dan tutup jendela alarm yang sedang berbunyi."""
        music_stop()
        win, self._ring_win = self._ring_win, None
        if win is not None:
            try:
                win.grab_release()
            except Exception:
                pass
            try:
                win.destroy()
            except Exception:
                pass

    def show_ringing_window(self, alarm):
        # Hentikan alarm sebelumnya (bila masih berbunyi) sebelum alarm baru
        self.dismiss_ringing()
        if self.preview_playing is not None:
            self.preview_playing = None
            self.refresh_alarm_list()

        error_text = ""
        try:
            # Lagu diputar SEKALI; setelah selesai jendela menutup sendiri
            music_play(alarm["song"], 0.8, loops=0)
        except Exception as e:
            error_text = f"Lagu gagal diputar: {e}"

        win = ctk.CTkToplevel(self)
        self._ring_win = win
        win.title("Alarm Berbunyi!")
        win.resizable(False, False)
        win.configure(fg_color=COLOR_BG)

        icon = ctk.CTkLabel(win, text="⏰", font=ctk.CTkFont(size=52))
        icon.pack(pady=(22, 0))
        ctk.CTkLabel(
            win, text=f"{alarm['hour']:02d}:{alarm['minute']:02d}",
            font=ctk.CTkFont(size=48, weight="bold"),
            text_color=COLOR_ACCENT).pack()

        label_text = (alarm.get("label") or "").strip()
        if label_text:
            ctk.CTkLabel(
                win, text=label_text,
                font=ctk.CTkFont(size=15, weight="bold"),
                text_color=COLOR_TEXT, wraplength=340).pack(pady=(6, 0))
        ctk.CTkLabel(
            win, text=os.path.basename(alarm["song"]) or "—",
            font=ctk.CTkFont(size=11),
            text_color=COLOR_MUTED).pack(pady=(2, 6))
        if error_text:
            ctk.CTkLabel(
                win, text=error_text, font=ctk.CTkFont(size=11),
                text_color=COLOR_DANGER, wraplength=340).pack()

        vol_frame = ctk.CTkFrame(win, fg_color="transparent")
        vol_frame.pack(pady=8)
        ctk.CTkLabel(vol_frame, text="🔊", font=ctk.CTkFont(size=16)).pack(
            side="left", padx=5)
        vol_slider = ctk.CTkSlider(
            vol_frame, from_=0, to=1, width=210,
            progress_color=COLOR_ACCENT, command=music_volume)
        vol_slider.set(0.8)
        vol_slider.pack(side="left")
        add_tooltip(vol_slider, "Atur volume alarm")

        def stop():
            self.dismiss_ringing()

        def snooze():
            now = datetime.datetime.now() + datetime.timedelta(minutes=5)
            original = (alarm.get("label") or "").strip()
            self.alarms.append({
                "id": str(uuid.uuid4()),
                "hour": now.hour,
                "minute": now.minute,
                "days": [],
                "song": alarm["song"],
                "enabled": True,
                "label": f"Tunda 5 mnt — {original}" if original else "Tunda 5 mnt",
                "snooze": True,
            })
            self.save_alarms()
            self.refresh_alarm_list()
            self.dismiss_ringing()

        btn_frame = ctk.CTkFrame(win, fg_color="transparent")
        btn_frame.pack(pady=18)
        snooze_btn = ctk.CTkButton(
            btn_frame, text="Tunda 5 mnt",
            fg_color=COLOR_CARD_HOVER, hover_color=COLOR_BORDER,
            width=140, height=44, corner_radius=14, command=snooze)
        snooze_btn.pack(side="left", padx=8)
        add_tooltip(snooze_btn, "Tunda alarm selama 5 menit")
        stop_btn = ctk.CTkButton(
            btn_frame, text="Matikan",
            fg_color=COLOR_DANGER, hover_color="#c0392b",
            width=140, height=44, corner_radius=14, command=stop)
        stop_btn.pack(side="left", padx=8)
        add_tooltip(stop_btn, "Matikan alarm sekarang")
        win.protocol("WM_DELETE_WINDOW", stop)

        # Animasi denyut ikon + bunyi bel jika lagu gagal diputar
        def pulse(on=True):
            if self._ring_win is not win:
                return
            try:
                icon.configure(text_color=COLOR_ACCENT if on else COLOR_TEXT)
                if error_text:
                    win.bell()
                win.after(700, lambda: pulse(not on))
            except tk.TclError:
                pass
        pulse()

        # Tutup otomatis begitu lagu selesai (tanpa ulang, tanpa popup tersisa)
        if not error_text:
            started = time.monotonic()

            def watch_playback():
                if self._ring_win is not win:
                    return
                if time.monotonic() - started > 1.0 and not music_busy():
                    self.dismiss_ringing()
                    return
                try:
                    win.after(400, watch_playback)
                except tk.TclError:
                    pass
            win.after(1000, watch_playback)

        center_window(win, self, 400, 400)
        make_modal(win, self, keep_topmost=True)


class AlarmEditor(ctk.CTkToplevel):
    def __init__(self, master, alarm, on_save):
        super().__init__(master)
        self.title("Edit Alarm" if alarm else "Alarm Baru")
        self.configure(fg_color=COLOR_BG)
        self.resizable(False, False)
        self.on_save = on_save
        self.alarm = alarm
        self.editing_preview = False

        self.hour_var = ctk.StringVar(value=f"{(alarm or {}).get('hour', 7):02d}")
        self.minute_var = ctk.StringVar(value=f"{(alarm or {}).get('minute', 0):02d}")
        self.label_var = ctk.StringVar(value=(alarm or {}).get("label", ""))
        self.song_path = (alarm or {}).get("song", "")
        self.day_vars = []
        selected_days = (alarm or {}).get("days", [])

        ctk.CTkLabel(
            self, text="⏰ Pengaturan Alarm",
            font=ctk.CTkFont(size=22, weight="bold"),
            text_color=COLOR_TEXT).pack(pady=(22, 12))

        # ---------- Waktu ----------
        ctk.CTkLabel(
            self, text="WAKTU", font=ctk.CTkFont(size=11, weight="bold"),
            text_color=COLOR_MUTED).pack()
        time_frame = ctk.CTkFrame(self, fg_color="transparent")
        time_frame.pack(pady=8)

        hour_box = ctk.CTkComboBox(
            time_frame, values=[f"{i:02d}" for i in range(24)],
            variable=self.hour_var, width=100, height=46,
            font=ctk.CTkFont(size=20, weight="bold"),
            dropdown_font=ctk.CTkFont(size=15),
            corner_radius=12, border_width=0, fg_color=COLOR_CARD)
        hour_box.pack(side="left", padx=5)
        add_tooltip(hour_box, "Pilih jam alarm (00-23)")
        ctk.CTkLabel(
            time_frame, text=":", font=ctk.CTkFont(size=28, weight="bold"),
            text_color=COLOR_MUTED).pack(side="left")
        minute_box = ctk.CTkComboBox(
            time_frame, values=[f"{i:02d}" for i in range(60)],
            variable=self.minute_var, width=100, height=46,
            font=ctk.CTkFont(size=20, weight="bold"),
            dropdown_font=ctk.CTkFont(size=15),
            corner_radius=12, border_width=0, fg_color=COLOR_CARD)
        minute_box.pack(side="left", padx=5)
        add_tooltip(minute_box, "Pilih menit alarm (00-59)")

        # ---------- Hari ----------
        ctk.CTkLabel(
            self, text="ULANGI", font=ctk.CTkFont(size=11, weight="bold"),
            text_color=COLOR_MUTED).pack(pady=(14, 5))
        days_frame = ctk.CTkFrame(self, fg_color="transparent")
        days_frame.pack()
        for i, day in enumerate(DAYS):
            var = ctk.BooleanVar(value=i in selected_days)
            self.day_vars.append(var)
            day_box = ctk.CTkCheckBox(
                days_frame, text=day, variable=var,
                width=50, checkbox_width=20, checkbox_height=20,
                corner_radius=6, fg_color=COLOR_ACCENT,
                hover_color=COLOR_ACCENT_HOVER, border_color=COLOR_MUTED,
                font=ctk.CTkFont(size=12, weight="bold"))
            day_box.grid(row=0, column=i, padx=3)
            add_tooltip(day_box, f"Ulangi alarm setiap hari {DAYS_FULL[i]}")

        preset_frame = ctk.CTkFrame(self, fg_color="transparent")
        preset_frame.pack(pady=8)
        presets = [
            ("Kerja", [0, 1, 2, 3, 4], "Pilih hari kerja (Senin-Jumat)"),
            ("Akhir Pekan", [5, 6], "Pilih akhir pekan (Sabtu-Minggu)"),
            ("Semua", list(range(7)), "Pilih semua hari"),
            ("Reset", [], "Kosongkan pilihan hari (alarm sekali)"),
        ]
        for label, days, tip in presets:
            preset_btn = ctk.CTkButton(
                preset_frame, text=label, width=80, height=28,
                fg_color=COLOR_CARD, hover_color=COLOR_ACCENT,
                corner_radius=9, font=ctk.CTkFont(size=11),
                command=lambda d=days: self.set_days(d))
            preset_btn.pack(side="left", padx=3)
            add_tooltip(preset_btn, tip)

        # ---------- Lagu ----------
        ctk.CTkLabel(
            self, text="LAGU", font=ctk.CTkFont(size=11, weight="bold"),
            text_color=COLOR_MUTED).pack(pady=(14, 5))

        song_box = ctk.CTkFrame(self, fg_color=COLOR_CARD, corner_radius=14)
        song_box.pack(padx=30, fill="x", pady=5)

        self.song_label = ctk.CTkLabel(
            song_box,
            text=os.path.basename(self.song_path) if self.song_path else "Belum dipilih",
            font=ctk.CTkFont(size=12),
            text_color=COLOR_TEXT if self.song_path else COLOR_MUTED,
            wraplength=280)
        self.song_label.pack(side="left", padx=15, pady=12)

        self.prev_btn = ctk.CTkButton(
            song_box, text="▶", width=40, height=36,
            fg_color=COLOR_ACCENT, hover_color=COLOR_ACCENT_HOVER,
            corner_radius=10, command=self.toggle_preview)
        self.prev_btn.pack(side="right", padx=8)
        add_tooltip(self.prev_btn, "Putar atau hentikan pratinjau lagu")

        pick_btn = ctk.CTkButton(
            self, text="📁  Pilih File Lagu",
            fg_color=COLOR_CARD, hover_color=COLOR_ACCENT,
            corner_radius=10, height=36, command=self.pick_song)
        pick_btn.pack(pady=(10, 5))
        add_tooltip(pick_btn, "Pilih file audio (mp3, wav, ogg)")

        # ---------- Keterangan ----------
        ctk.CTkLabel(
            self, text="KETERANGAN", font=ctk.CTkFont(size=11, weight="bold"),
            text_color=COLOR_MUTED).pack(pady=(10, 5))

        label_entry = ctk.CTkEntry(
            self, textvariable=self.label_var,
            placeholder_text="mis. Menyanyikan Indonesia Raya",
            font=ctk.CTkFont(size=13), height=40,
            corner_radius=12, border_width=1,
            border_color=COLOR_BORDER, fg_color=COLOR_CARD)
        label_entry.pack(padx=30, fill="x", pady=(0, 5))
        add_tooltip(label_entry,
                    "Keterangan singkat yang tampil di kartu alarm\n"
                    "dan di jendela saat alarm berbunyi")

        # ---------- Simpan ----------
        save_btn = ctk.CTkButton(
            self, text="Simpan Alarm",
            fg_color=COLOR_SUCCESS, hover_color="#009e7f",
            font=ctk.CTkFont(size=15, weight="bold"),
            corner_radius=14, height=46, command=self.save)
        save_btn.pack(pady=16, padx=30, fill="x")
        add_tooltip(save_btn, "Simpan alarm dan tutup jendela ini")

        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self.update_idletasks()
        self._center_on_parent(master)

    def _center_on_parent(self, master):
        center_window(self, master, 440, 660)
        make_modal(self, master)

    def set_days(self, days):
        for i, var in enumerate(self.day_vars):
            var.set(i in days)

    def pick_song(self):
        path = filedialog.askopenfilename(
            parent=self, filetypes=[("Audio", "*.mp3 *.wav *.ogg")])
        if path:
            self.song_path = path
            self.song_label.configure(
                text=os.path.basename(path), text_color=COLOR_TEXT)
        self.lift()
        self.focus_force()

    def toggle_preview(self):
        if not self.song_path:
            messagebox.showwarning("Peringatan", "Pilih lagu dulu.", parent=self)
            return
        if self.editing_preview:
            music_stop()
            self.editing_preview = False
            self.prev_btn.configure(text="▶")
        else:
            try:
                music_play(self.song_path, 0.6)
                self.editing_preview = True
                self.prev_btn.configure(text="⏹")
            except Exception as e:
                messagebox.showerror("Error", f"Gagal memutar: {e}", parent=self)

    def on_close(self):
        if self.editing_preview:
            music_stop()
        try:
            self.grab_release()
        except tk.TclError:
            pass
        self.destroy()

    def save(self):
        if not self.song_path:
            messagebox.showwarning("Peringatan", "Pilih lagu dulu.", parent=self)
            return
        try:
            hour = int(self.hour_var.get())
            minute = int(self.minute_var.get())
        except (TypeError, ValueError):
            messagebox.showwarning(
                "Peringatan", "Jam dan menit harus berupa angka.", parent=self)
            return
        if not (0 <= hour <= 23 and 0 <= minute <= 59):
            messagebox.showwarning(
                "Peringatan", "Jam harus 00-23 dan menit harus 00-59.", parent=self)
            return
        if self.editing_preview:
            music_stop()
        days = [i for i, v in enumerate(self.day_vars) if v.get()]
        data = {
            "id": (self.alarm or {}).get("id"),
            "hour": hour,
            "minute": minute,
            "days": days,
            "song": self.song_path,
            "enabled": (self.alarm or {}).get("enabled", True),
            "label": self.label_var.get().strip(),
            "snooze": (self.alarm or {}).get("snooze", False),
        }
        self.on_save(data)
        self.on_close()


if __name__ == "__main__":
    app = AlarmApp()
    app.mainloop()
