"""Nexus Care - dark-mode eye-care dashboard (Windows). Run: python nexuscare.py"""
import ctypes, json, os, queue, sys, time, tkinter as tk
import winreg
from ctypes import wintypes

DIR = os.path.join(os.environ.get("APPDATA", "."), "NexusCare")
os.makedirs(DIR, exist_ok=True)
CFG = os.path.join(DIR, "settings.json")
QUIT_FLAG = os.path.join(DIR, "quit.flag")

VERSION = "1.0.0"
APP_NAME = "NexusCare"
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"


def autostart_enabled():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
            winreg.QueryValueEx(k, APP_NAME)
            return True
    except OSError:
        return False


def set_autostart(on):
    cmd = f'"{sys.executable}" --tray' if getattr(sys, "frozen", False) else f'"{sys.executable}" "{os.path.abspath(__file__)}" --tray'
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
        if on:
            winreg.SetValueEx(k, APP_NAME, 0, winreg.REG_SZ, cmd)
        else:
            try:
                winreg.DeleteValue(k, APP_NAME)
            except OSError:
                pass


# ---------- palette (dark) ----------
BG, SIDE, CARD, LINE = "#0e1621", "#121b27", "#172230", "#26364a"
TXT, MUTED, ACC, ACC_D = "#e7eef7", "#7f90a6", "#1aa6ba", "#0f6f7d"
FONT = "Segoe UI"

# ---------- modes: (brightness %, kelvin) day / night  (defaults seen in CareUEyes) ----------
MODES = {
    "Health":  {"desc": "Soft, warm colors for long sessions and sensitive eyes.", "day": (88, 5850), "night": (80, 3700)},
    "Game":    {"desc": "Keeps game visuals clear while reducing screen glare.", "day": (90, 6500), "night": (90, 6000)},
    "Movie":   {"desc": "Keeps videos natural and comfortable in dim light.", "day": (90, 6000), "night": (90, 5500)},
    "Office":  {"desc": "Balances colors for everyday work, reading, and meetings.", "day": (85, 5500), "night": (80, 5000)},
    "Editing": {"desc": "Enhances contrast for precise editing, design, and detail work.", "day": (85, 6500), "night": (85, 6500)},
    "Reading": {"desc": "Simulates paper-like colors for more comfortable reading.", "day": (85, 5500), "night": (85, 5500)},
    "Custom":  {"desc": "Personalized brightness and color for any workflow.", "day": (90, 5500), "night": (90, 5500)},
}
GRID = [["Pause", "Health", "Game", "Movie"], ["Office", "Editing", "Reading", "Custom"]]
ICON = {"Pause": "⏸", "Health": "♡", "Game": "\U0001F3AE︎", "Movie": "▦",
        "Office": "\U0001F4BC︎", "Editing": "✎", "Reading": "\U0001F4D6︎", "Custom": "⚙"}
K_MIN, K_MAX, B_MIN, B_MAX = 1000, 7000, 20, 100
SUNRISE, SUNSET = 6 * 60, 18 * 60  # shortcut: fixed times, add geolocation later


# ---------- display engine ----------
user32, gdi32 = ctypes.windll.user32, ctypes.windll.gdi32
user32.GetDC.restype = wintypes.HDC


def kelvin_rgb(k):  # Tanner Helland approximation, returns 0..1
    t = k / 100.0
    r = 1.0 if t <= 66 else 329.698727446 * (t - 60) ** -0.1332047592 / 255
    g = (99.4708025861 * __import__("math").log(t) - 161.1195681661) / 255 if t <= 66 else 288.1221695283 * (t - 60) ** -0.0755148492 / 255
    b = 1.0 if t >= 66 else (0.0 if t <= 19 else (138.5177312231 * __import__("math").log(t - 10) - 305.0447927307) / 255)
    return tuple(max(0.0, min(1.0, c)) for c in (r, g, b))


def set_ramp(k, bri):
    """Apply colour temperature + brightness through the GDI gamma ramp (k=None: untouched screen)."""
    mult = [1.0] * 3 if k is None else [c * bri / 100 for c in kelvin_rgb(k)]
    dc = user32.GetDC(None)
    try:
        for floor in (0.0, 0.4, 0.5, 0.6):  # Windows rejects ramps that are too dark; retry flatter
            ramp = (wintypes.WORD * 256 * 3)()
            for ch in range(3):
                m = max(mult[ch], floor)
                for i in range(256):
                    ramp[ch][i] = min(65535, int(i * 257 * m))
            if gdi32.SetDeviceGammaRamp(dc, ctypes.byref(ramp)):
                return True
        return False
    finally:
        user32.ReleaseDC(None, dc)


def reset_ramp():
    set_ramp(None, 100)


# ---------- settings ----------
def load():
    cfg = {"mode": "Office", "paused": False, "auto": True, "period": "day", "modes": {}}
    try:
        cfg.update(json.load(open(CFG)))
    except Exception:
        pass
    for n, m in MODES.items():
        s = cfg["modes"].setdefault(n, {})
        s.setdefault("day", list(m["day"])); s.setdefault("night", list(m["night"]))
    return cfg


# ---------- widgets ----------
class Slider(tk.Canvas):
    def __init__(self, master, lo, hi, c1, c2, left, right, fmt, cb, w=440):
        super().__init__(master, width=w, height=78, bg=CARD, highlightthickness=0)
        self.lo, self.hi, self.fmt, self.cb, self.w, self.val = lo, hi, fmt, cb, w, lo
        self.pad = 14
        for x in range(self.pad, w - self.pad):  # gradient track
            f = (x - self.pad) / (w - 2 * self.pad)
            col = "#%02x%02x%02x" % tuple(int(int(c1[i:i+2], 16) * (1 - f) + int(c2[i:i+2], 16) * f) for i in (1, 3, 5))
            self.create_line(x, 40, x, 43, fill=col)
        self.create_text(self.pad, 60, text=left, anchor="w", fill=MUTED, font=(FONT, 9))
        self.create_text(w - self.pad, 60, text=right, anchor="e", fill=MUTED, font=(FONT, 9))
        self.bind("<Button-1>", self._m); self.bind("<B1-Motion>", self._m)
        self.set(lo, False)

    def _m(self, e):
        f = (e.x - self.pad) / (self.w - 2 * self.pad)
        self.set(self.lo + max(0, min(1, f)) * (self.hi - self.lo), True)

    def set(self, v, fire=False):
        self.val = int(round(max(self.lo, min(self.hi, v))))
        self.delete("thumb")
        x = self.pad + (self.val - self.lo) / (self.hi - self.lo) * (self.w - 2 * self.pad)
        t = self.fmt(self.val); bw = 14 + 8 * len(t)
        self.create_rectangle(x - bw / 2, 8, x + bw / 2, 28, fill=ACC, outline=ACC, tags="thumb")
        self.create_polygon(x - 5, 28, x + 5, 28, x, 34, fill=ACC, outline=ACC, tags="thumb")
        self.create_text(x, 18, text=t, fill="white", font=(FONT, 9, "bold"), tags="thumb")
        self.create_oval(x - 8, 33, x + 8, 49, fill=CARD, outline=ACC, width=3, tags="thumb")
        if fire:
            self.cb(self.val)


class Toggle(tk.Canvas):
    def __init__(self, master, cb):
        super().__init__(master, width=44, height=22, bg=CARD, highlightthickness=0, cursor="hand2")
        self.cb, self.on = cb, False
        self.bind("<Button-1>", lambda e: self.set(not self.on, True))

    def set(self, on, fire=False):
        self.on = on; self.delete("all")
        self.create_oval(0, 0, 22, 22, fill=ACC if on else LINE, outline=""); self.create_oval(22, 0, 44, 22, fill=ACC if on else LINE, outline="")
        self.create_rectangle(11, 0, 33, 22, fill=ACC if on else LINE, outline="")
        x = 33 if on else 11
        self.create_oval(x - 8, 3, x + 8, 19, fill="white", outline="")
        if fire:
            self.cb(on)


def flat_btn(master, text, cmd, selected=False, **kw):
    b = tk.Label(master, text=text, bg=ACC_D if selected else CARD, fg=TXT if selected else MUTED,
                 font=(FONT, 10), cursor="hand2", bd=0, highlightthickness=1,
                 highlightbackground=ACC if selected else LINE, **kw)
    b.bind("<Button-1>", lambda e: cmd())
    return b


# ---------- app ----------
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Nexus Care"); self.geometry("700x480"); self.resizable(False, False); self.configure(bg=BG)
        self.after(30, self.dark_titlebar)
        self.cfg = load()
        self.break_end = None; self.work_left = 25 * 60; self.break_on = False
        self.bell_win = None
        self.events = queue.Queue()  # tray-thread -> Tk thread
        self._tray()
        self.after(200, self.poll_events)
        self._sidebar(); self.content = tk.Frame(self, bg=BG); self.content.pack(side="left", fill="both", expand=True)
        self.pages = {n: getattr(self, "page_" + n.lower(), self.page_stub)(n) for n in ["Display", "Break", "Focus", "MagicX", "Options", "About"]}
        if "--tray" in sys.argv:
            self.withdraw()  # started at sign-in: live in the tray only
        self.show("Display")
        self.refresh(); self.after(1000, self.tick)
        self.protocol("WM_DELETE_WINDOW", self.withdraw)  # close button = hide to tray; Exit is in the tray menu

    def dark_titlebar(self):
        h = user32.GetParent(self.winfo_id())
        for attr in (20, 19):  # DWMWA_USE_IMMERSIVE_DARK_MODE (new / pre-20H1 id)
            ctypes.windll.dwmapi.DwmSetWindowAttribute(h, attr, ctypes.byref(ctypes.c_int(1)), 4)
        self.geometry("701x480"); self.geometry("700x480")  # nudge so Windows repaints the frame

    # sidebar
    def _sidebar(self):
        f = tk.Frame(self, bg=SIDE, width=140); f.pack(side="left", fill="y"); f.pack_propagate(False)
        tk.Label(f, text="◉ Nexus Care", bg=SIDE, fg=ACC, font=(FONT, 13, "bold")).pack(pady=(14, 14), padx=12, anchor="w")
        self.nav = {}
        for n, ic in [("Display", "▭"), ("Break", "⏲"), ("Focus", "◎"), ("MagicX", "✨"), ("Options", "⚙"), ("About", "ⓘ")]:
            l = tk.Label(f, text=f"  {ic}   {n}", bg=SIDE, fg=MUTED, font=(FONT, 11), anchor="w", cursor="hand2", pady=8)
            l.pack(fill="x", padx=8, pady=2); l.bind("<Button-1>", lambda e, n=n: self.show(n)); self.nav[n] = l

    def show(self, name):
        for n, l in self.nav.items():
            l.config(bg=ACC_D if n == name else SIDE, fg=TXT if n == name else MUTED)
        for p in self.pages.values():
            p.pack_forget()
        self.pages[name].pack(fill="both", expand=True, padx=18, pady=14)

    # ----- Display page (the dashboard) -----
    def page_display(self, _):
        p = tk.Frame(self.content, bg=BG)
        card = tk.Frame(p, bg=CARD, highlightthickness=1, highlightbackground=LINE); card.pack(fill="x")
        self.sk = Slider(card, K_MIN, K_MAX, "#e8873a", "#4aa8e8", "Warm", "Cool", lambda v: f"{v}K", self.on_k)
        self.sk.pack(padx=18, pady=(14, 0))
        rst = tk.Label(card, text="↺", bg=CARD, fg=MUTED, font=(FONT, 14), cursor="hand2"); rst.place(relx=1, x=-26, y=34)
        rst.bind("<Button-1>", lambda e: self.reset_mode())
        self.sb = Slider(card, B_MIN, B_MAX, "#0b5560", "#bfeaf0", "Dimmer", "Brighter", lambda v: f"{v}%", self.on_b)
        self.sb.pack(padx=18)
        row = tk.Frame(card, bg=CARD); row.pack(fill="x", padx=18, pady=(4, 14))
        left = tk.Frame(row, bg=CARD); left.pack(side="left")
        top = tk.Frame(left, bg=CARD); top.pack(anchor="w")
        tk.Label(top, text="Auto Day/Night", bg=CARD, fg=TXT, font=(FONT, 10, "bold")).pack(side="left")
        self.tg = Toggle(top, self.on_auto); self.tg.pack(side="left", padx=10)
        tk.Label(left, text="Automatically switches based on time.", bg=CARD, fg=MUTED, font=(FONT, 9)).pack(anchor="w")
        gear = tk.Label(row, text="⚙", bg=CARD, fg=MUTED, font=(FONT, 14)); gear.pack(side="right", padx=(8, 0))
        seg = tk.Frame(row, bg=LINE, highlightthickness=1, highlightbackground=LINE); seg.pack(side="right")
        self.seg = {}
        for per in ("day", "night"):
            l = tk.Label(seg, text=per.title(), font=(FONT, 10), width=7, pady=4, cursor="hand2"); l.pack(side="left")
            l.bind("<Button-1>", lambda e, per=per: self.set_period(per)); self.seg[per] = l
        grid = tk.Frame(p, bg=BG); grid.pack(fill="x", pady=14)
        self.mbtn = {}
        for r, names in enumerate(GRID):
            for c, n in enumerate(names):
                b = tk.Label(grid, text=f"{ICON[n]}\n{n}", font=(FONT, 10), cursor="hand2", pady=6, width=11, justify="center")
                b.grid(row=r, column=c, padx=6, pady=6, sticky="ew"); b.bind("<Button-1>", lambda e, n=n: self.pick(n)); self.mbtn[n] = b
        for c in range(4):
            grid.columnconfigure(c, weight=1, uniform="m")
        self.desc = tk.Label(p, text="", bg=BG, fg=MUTED, font=(FONT, 10), anchor="w"); self.desc.pack(fill="x", pady=4)
        return p

    # ----- Break page (basic work/break timer) -----
    def page_break(self, _):
        p = tk.Frame(self.content, bg=BG)
        tk.Label(p, text="Break reminder", bg=BG, fg=TXT, font=(FONT, 14, "bold")).pack(anchor="w")
        tk.Label(p, text="Work timer with a full-screen rest prompt.", bg=BG, fg=MUTED).pack(anchor="w", pady=(0, 16))
        self.clock = tk.Label(p, text="25:00", bg=BG, fg=ACC, font=("Consolas", 40, "bold")); self.clock.pack(pady=10)
        self.wv, self.bv = tk.IntVar(value=self.cfg.get("work", 25)), tk.IntVar(value=self.cfg.get("rest", 5))
        r = tk.Frame(p, bg=BG); r.pack()
        for lab, var in (("Work (min)", self.wv), ("Break (min)", self.bv)):
            tk.Label(r, text=lab, bg=BG, fg=MUTED).pack(side="left", padx=(12, 4))
            tk.Spinbox(r, from_=1, to=180, width=4, textvariable=var, bg=CARD, fg=TXT, bd=0, buttonbackground=CARD, insertbackground=TXT).pack(side="left")
        self.bb = flat_btn(p, "Start timer", self.toggle_break, True, padx=20, pady=6); self.bb.pack(pady=20)
        return p

    def page_options(self, _):
        p = tk.Frame(self.content, bg=BG)
        tk.Label(p, text="Options", bg=BG, fg=TXT, font=(FONT, 14, "bold")).pack(anchor="w", pady=(0, 14))
        self.auto_var = tk.BooleanVar(value=autostart_enabled())
        tk.Checkbutton(p, text="Start Nexus Care when Windows starts (runs quietly in the tray)", variable=self.auto_var,
                       command=lambda: set_autostart(self.auto_var.get()), bg=BG, fg=TXT, selectcolor=CARD,
                       activebackground=BG, activeforeground=TXT, font=(FONT, 10)).pack(anchor="w")
        tk.Label(p, text="Closing the window keeps Nexus Care running in the tray. Use the tray icon > Exit to quit.",
                 bg=BG, fg=MUTED, font=(FONT, 9)).pack(anchor="w", pady=10)
        return p

    def page_about(self, _):
        p = tk.Frame(self.content, bg=BG)
        tk.Label(p, text="◉", bg=BG, fg=ACC, font=(FONT, 48)).pack(pady=(30, 0))
        tk.Label(p, text="Nexus Care", bg=BG, fg=TXT, font=(FONT, 20, "bold")).pack()
        tk.Label(p, text=f"Version {VERSION}  •  eye protection for Windows", bg=BG, fg=MUTED).pack(pady=6)
        return p

    def page_stub(self, name):
        p = tk.Frame(self.content, bg=BG)
        tk.Label(p, text=name, bg=BG, fg=TXT, font=(FONT, 14, "bold")).pack(anchor="w")
        tk.Label(p, text="Coming soon.", bg=BG, fg=MUTED).pack(anchor="w")
        return p

    # ----- logic -----
    @property
    def cur(self):
        return self.cfg["modes"].get(self.cfg["mode"])

    def refresh(self):
        c = self.cfg; paused = c["paused"]
        for n, b in self.mbtn.items():
            sel = (n == "Pause" and paused) or (n == c["mode"] and not paused)
            b.config(bg=ACC_D if sel else CARD, fg=TXT if sel else MUTED, highlightthickness=1, highlightbackground=ACC if sel else LINE)
        for per, l in self.seg.items():
            on = c["period"] == per; l.config(bg=ACC if on else LINE, fg="white" if on else MUTED)
        self.tg.set(c["auto"])
        bri, k = self.cur[c["period"]]
        self.sb.set(bri); self.sk.set(k)
        self.desc.config(text=MODES[c["mode"]]["desc"])
        self.apply()

    def apply(self):
        if self.cfg["paused"]:
            reset_ramp()
        else:
            bri, k = self.cur[self.cfg["period"]]
            set_ramp(k, bri)
        json.dump(self.cfg, open(CFG, "w"), indent=1)

    def pick(self, n):
        if n == "Pause":
            self.cfg["paused"] = not self.cfg["paused"]
        else:
            self.cfg["mode"], self.cfg["paused"] = n, False
        self.refresh()

    def on_k(self, v):
        self.cur[self.cfg["period"]][1] = v; self.cfg["paused"] = False; self.apply()

    def on_b(self, v):
        self.cur[self.cfg["period"]][0] = v; self.cfg["paused"] = False; self.apply()

    def on_auto(self, on):
        self.cfg["auto"] = on
        if on:
            self.cfg["period"] = self.clock_period()
        self.refresh()

    def set_period(self, per):
        self.cfg["period"] = per; self.refresh()

    def reset_mode(self):
        self.cfg["modes"][self.cfg["mode"]] = {k: list(MODES[self.cfg["mode"]][k]) for k in ("day", "night")}; self.refresh()

    @staticmethod
    def clock_period():
        t = time.localtime(); m = t.tm_hour * 60 + t.tm_min
        return "day" if SUNRISE <= m < SUNSET else "night"

    # break timer
    def toggle_break(self):
        self.break_on = not self.break_on
        self.cfg["work"], self.cfg["rest"] = self.wv.get(), self.bv.get()
        self.work_left = self.wv.get() * 60
        self.bb.config(text="Stop timer" if self.break_on else "Start timer")

    def tick(self):
        if self.cfg["auto"] and self.clock_period() != self.cfg["period"]:
            self.cfg["period"] = self.clock_period(); self.refresh()
        if self.break_on and not self.bell_win:
            self.work_left -= 1
            self.clock.config(text="%02d:%02d" % divmod(max(self.work_left, 0), 60))
            if self.work_left <= 0:
                self.rest_window()
        self.after(1000, self.tick)

    def rest_window(self):
        w = self.bell_win = tk.Toplevel(self, bg="#05090f"); w.attributes("-fullscreen", True, "-topmost", True)
        left = [self.bv.get() * 60]
        tk.Label(w, text="Time to rest your eyes", bg="#05090f", fg=TXT, font=(FONT, 28, "bold")).pack(expand=True, pady=(0, 0))
        tk.Label(w, text="Look at something 20 feet away", bg="#05090f", fg=MUTED, font=(FONT, 14)).pack()
        c = tk.Label(w, text="", bg="#05090f", fg=ACC, font=("Consolas", 48, "bold")); c.pack(expand=True)
        flat_btn(w, "Skip break", lambda: end(), True, padx=24, pady=8).pack(pady=40)

        def end():
            if self.bell_win:
                self.bell_win.destroy(); self.bell_win = None; self.work_left = self.wv.get() * 60

        def step():
            if not self.bell_win:
                return
            c.config(text="%02d:%02d" % divmod(left[0], 60))
            if left[0] <= 0:
                return end()
            left[0] -= 1; w.after(1000, step)
        step()

    # ----- system tray -----
    def _tray(self):
        import pystray
        from nexus_icon import draw
        self.iconphoto(True, __import__("PIL.ImageTk", fromlist=["ImageTk"]).PhotoImage(draw(64)))
        put = lambda ev: (lambda icon, item: self.events.put(ev))
        menu = pystray.Menu(
            pystray.MenuItem("Open Nexus Care", put("show"), default=True),
            pystray.MenuItem("Pause filter", put("pause"), checked=lambda item: self.cfg["paused"]),
            pystray.MenuItem("Exit", put("quit")))
        self.tray = pystray.Icon(APP_NAME, draw(64), "Nexus Care", menu)
        self.tray.run_detached()

    def poll_events(self):
        if os.path.exists(QUIT_FLAG):  # "NexusCare.exe --quit" (used by the installer/uninstaller)
            os.remove(QUIT_FLAG); return self.quit_app()
        while not self.events.empty():
            ev = self.events.get()
            if ev == "show":
                self.deiconify(); self.lift(); self.focus_force()
            elif ev == "pause":
                self.pick("Pause")
            elif ev == "quit":
                return self.quit_app()
        self.after(200, self.poll_events)

    def quit_app(self):
        reset_ramp()
        try:
            self.tray.stop()
        except Exception:
            pass
        self.destroy()


def already_running():
    """One copy only: a second launch just brings the first window forward."""
    ctypes.windll.kernel32.CreateMutexW(None, False, "NexusCareSingleInstance")
    if ctypes.windll.kernel32.GetLastError() != 183:  # ERROR_ALREADY_EXISTS
        return False
    h = user32.FindWindowW(None, "Nexus Care")
    if h and "--tray" not in sys.argv:
        user32.ShowWindow(h, 9); user32.SetForegroundWindow(h)
    return True


if __name__ == "__main__":
    if "--quit" in sys.argv:  # ask the running copy to exit cleanly (restores the screen)
        open(QUIT_FLAG, "w").close()
    elif not already_running():
        App().mainloop()
