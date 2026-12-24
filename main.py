# main.py - AXIOM v24.7 Android Launcher
import os, sys, io, json, threading, hashlib, random, time, traceback
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.graphics import Color, Rectangle

BG = (0.06, 0.07, 0.09, 1)
FG = (0.92, 0.92, 0.95, 1)
ACCENT = (0.95, 0.55, 0.15, 1)
DIM = (0.55, 0.58, 0.62, 1)
ERR = (0.95, 0.35, 0.35, 1)
OK = (0.35, 0.85, 0.45, 1)

TIER_MAP = {
    "Free":      "Axiom_Free_Generic_slim.py",
    "Beginner":  "Axiom_Beginner_Generic_slim.py",
    "Advanced":  "Axiom_Advanced_Generic_slim.py",
    "Monster":   "Axiom_Monster_Generic_slim.py",
    "Ultimate":  "Axiom_Ultimate_Generic_slim.py",
    "Custom":    "Axiom_Custom_Generic_slim.py",
}

class _Stream(io.TextIOBase):
    def __init__(self, cb):
        self._cb = cb
    def write(self, s):
        if s:
            self._cb(s)
        return len(s)
    def flush(self):
        pass

class _InputBridge(io.TextIOBase):
    """Replaces sys.stdin. blocking read from queue."""
    def __init__(self):
        self._queue = []
        self._event = threading.Event()
        self._active = False
    def readline(self, *a):
        self._active = True
        self._event.wait()
        self._event.clear()
        self._active = False
        if self._queue:
            return self._queue.pop(0) + "\n"
        return "\n"
    def feed(self, line):
        self._queue.append(line)
        self._event.set()
    def is_active(self):
        return self._active

class AxiomUI(BoxLayout):
    def __init__(self, **kw):
        super().__init__(orientation="vertical", padding=dp(12), spacing=dp(8), **kw)
        with self.canvas.before:
            Color(*BG)
            self._bg = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._redraw, size=self._redraw)

        # Header
        header = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(8))
        self.title_lbl = Label(text="[b]AXIOM[/b] v24.7",
                               markup=True, font_size=dp(20),
                               color=ACCENT, halign="left", valign="middle")
        self.title_lbl.bind(size=lambda l, *a: setattr(l, "text_size", l.size))
        header.add_widget(self.title_lbl)

        self.lic_lbl = Label(text="License: ?", font_size=dp(12),
                             color=DIM, halign="right", valign="middle",
                             size_hint_x=0.5)
        self.lic_lbl.bind(size=lambda l, *a: setattr(l, "text_size", l.size))
        header.add_widget(self.lic_lbl)
        self.add_widget(header)

        # Tier buttons
        tiers = GridLayout(cols=3, spacing=dp(6), size_hint_y=None)
        tiers.bind(minimum_height=tiers.setter("height"))
        for name in ["Free", "Beginner", "Advanced",
                     "Monster", "Ultimate", "Custom"]:
            b = Button(text=name, size_hint_y=None, height=dp(46),
                       background_color=(0.14, 0.15, 0.19, 1),
                       color=FG, font_size=dp(14), bold=True)
            b.bind(on_press=lambda x, n=name: self.launch(n))
            tiers.add_widget(b)
        self.add_widget(tiers)

        # Input row
        in_row = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(6))
        self.inp = TextInput(hint_text="input for script (Enter to send)",
                             multiline=False, background_color=(0.11, 0.12, 0.15, 1),
                             foreground_color=FG, cursor_color=ACCENT,
                             hint_text_color=(0.5, 0.5, 0.55, 1),
                             font_size=dp(13))
        self.inp.bind(on_text_validate=self._send_input)
        in_row.add_widget(self.inp)
        send_btn = Button(text="Send", size_hint_x=None, width=dp(70),
                          background_color=(0.14, 0.15, 0.19, 1),
                          color=FG, font_size=dp(13))
        send_btn.bind(on_press=lambda x: self._send_input(self.inp))
        in_row.add_widget(send_btn)
        self.add_widget(in_row)

        # Output
        self.output = TextInput(readonly=True, background_color=(0.04, 0.05, 0.06, 1),
                                foreground_color=(0.88, 0.92, 0.96, 1),
                                font_name="RobotoMono-Regular" if "RobotoMono-Regular" in
                                          __import__("kivy.core.text").core.text.LabelBase.fonts
                                          else None,
                                font_size=dp(12))
        self.add_widget(self.output)

        # Stop button
        stop = Button(text="STOP", size_hint_y=None, height=dp(40),
                      background_color=(0.35, 0.1, 0.1, 1),
                      color=FG, font_size=dp(14), bold=True)
        stop.bind(on_press=lambda x: self.stop())
        self.add_widget(stop)

        self._buf = io.StringIO()
        self._stdout_saved = sys.stdout
        self._stdin_saved = sys.stdin
        self._bridge = _InputBridge()
        self._stdin_replaced = False
        self._stop_flag = threading.Event()
        self._running = threading.Event()
        self._hwid = self._ensure_hwid()
        self._check_license_on_start()
        Clock.schedule_interval(self._refresh_license, 5)

    def _redraw(self, *a):
        self._bg.pos = self.pos
        self._bg.size = self.size

    def _user_dir(self):
        return App.get_running_app().user_data_dir

    def _ensure_hwid(self):
        """ANDROID_ID + persisted hwid file -> stable device id."""
        hwid = None
        p = os.path.join(self._user_dir(), ".axiom_hwid")
        if os.path.exists(p):
            try:
                hwid = open(p).read().strip().upper()
            except Exception:
                pass
        if not hwid:
            android_id = None
            try:
                from jnius import autoclass
                Secure = autoclass("android.provider.Settings$Secure")
                activity = autoclass("org.kivy.android.PythonActivity").mActivity
                resolver = activity.getContentResolver()
                android_id = Secure.getString(resolver, Secure.ANDROID_ID)
            except Exception:
                pass
            seed = (android_id or str(random.random())).encode()
            h = hashlib.md5(seed).hexdigest()[:8].upper()
            hwid = h
            try:
                os.makedirs(self._user_dir(), exist_ok=True)
                open(p, "w").write(hwid)
            except Exception:
                pass
        return hwid

    def _find_license(self):
        """Search user_data_dir first, then /sdcard/live/."""
        for d in (self._user_dir(), "/sdcard/live/"):
            if not d or not os.path.isdir(d):
                continue
            for fn in os.listdir(d):
                if fn.startswith("license_") and fn.endswith(".txt"):
                    return os.path.join(d, fn)
            lp = os.path.join(d, ".axiom_license.json")
            if os.path.exists(lp):
                return lp
        return None

    def _check_license_on_start(self):
        lp = self._find_license()
        if not lp:
            self.lic_lbl.text = "License: none"
            self.lic_lbl.color = DIM
            return
        try:
            raw = open(lp, "rb").read()
            try:
                data = json.loads(raw.decode("utf-8"))
            except Exception:
                data = {"raw": True, "size": len(raw)}
            tier = data.get("tier", "?")
            hwid = data.get("hwid", "?")
            self.lic_lbl.text = f"{tier} ({hwid[:8]})"
            self.lic_lbl.color = OK if hwid.upper() == self._hwid else ERR
        except Exception:
            self.lic_lbl.text = "License: invalid"
            self.lic_lbl.color = ERR

    def _refresh_license(self, dt):
        lp = self._find_license()
        if lp:
            self._check_license_on_start()

    def _send_input(self, *_):
        text = self.inp.text
        if not self._stdin_replaced:
            self._append(f"[!] no running script\n")
            return
        self._bridge.feed(text)
        self.inp.text = ""

    def _append(self, text):
        # thread-safe append from any thread
        Clock.schedule_once(lambda dt: self._append_ui(text), 0)

    def _append_ui(self, text):
        cur = self.output.text
        new = cur + text
        if len(new) > 200_000:
            new = new[-180_000:]
        self.output.text = new
        self.output.cursor = (0, len(new.splitlines()))

    def launch(self, tier):
        if self._running.is_set():
            self._append(f"[!] {tier} already running. STOP first.\n")
            return
        fname = TIER_MAP.get(tier)
        if not fname:
            self._append(f"[!] unknown tier {tier}\n")
            return
        threading.Thread(target=self._run_tier, args=(tier, fname), daemon=True).start()

    def _run_tier(self, tier, fname):
        self._stop_flag.clear()
        self._running.set()
        self._append(f"\n===== {tier} ({fname}) =====\n")
        # redirect stdout
        self._stdout_saved = sys.stdout
        sys.stdout = _Stream(self._append)
        # redirect stdin if not yet done
        self._stdin_saved = sys.stdin
        sys.stdin = self._bridge
        self._stdin_replaced = True

        try:
            import importlib.util
            path = os.path.join(os.path.dirname(os.path.abspath(__file__)), fname)
            spec = importlib.util.spec_from_file_location("ax_slim", path)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            # Try common entrypoints
            for entry in ("main", "run", "start"):
                fn = getattr(mod, entry, None)
                if callable(fn):
                    fn()
                    break
            else:
                # fallback: execute __name__ == "__main__" guarded block
                if hasattr(mod, "__dict__"):
                    exec("if True: pass", mod.__dict__)
        except SystemExit as e:
            self._append(f"[*] SystemExit: {e}\n")
        except Exception:
            self._append("[!] Exception:\n")
            self._append(traceback.format_exc())
        finally:
            sys.stdout = self._stdout_saved
            sys.stdin = self._stdin_saved
            self._stdin_replaced = False
            self._running.clear()
            self._append(f"===== {tier} finished =====\n")

    def stop(self):
        self._stop_flag.set()
        self._append("[!] STOP requested (cooperative only)\n")
        # hard-stop fallback: replace stdout, drop handle
        # (no clean kill possible without os._exit; leave cooperative)
        if not self._running.is_set():
            self._append("[*] nothing to stop\n")

class AxiomApp(App):
    def build(self):
        Window.clearcolor = BG
        self.title = "AXIOM"
        return AxiomUI()

if __name__ == "__main__":
    AxiomApp().run()
