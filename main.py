# main.py - Axiom wallet monster v24.7 Android Launcher
# - top header with version + A.N.T.H GROUP
# - centered tagline ALL RIGHTS RECEIVED 2027
# - nav bar (BACK / HOME / SEND) inside console
# - glass menu buttons, license gate with HWID copy
# - ANSI stripping, signal + multiprocessing patches, stable HWID
import os, sys, io, json, threading, hashlib, random, traceback, types, signal, re
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.floatlayout import FloatLayout
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.core.clipboard import Clipboard
from kivy.metrics import dp
from kivy.graphics import Color, Rectangle, RoundedRectangle, Line

# ---------------- palette ----------------
BG      = (0.035, 0.040, 0.055, 1)
CARD    = (0.075, 0.085, 0.110, 1)
FG      = (0.93, 0.94, 0.97, 1)
DIM     = (0.55, 0.58, 0.64, 1)
ACCENT  = (1.00, 0.48, 0.12, 1)
ACCENT2 = (1.00, 0.70, 0.30, 1)
OK      = (0.30, 0.85, 0.45, 1)
ERR     = (0.95, 0.35, 0.35, 1)
BORDER  = (0.18, 0.20, 0.27, 1)
GOLD    = (1.00, 0.80, 0.35, 1)

TIER_MAP = {
    "Free":     "Axiom_Free_Generic_slim.py",
    "Beginner": "Axiom_Beginner_Generic_slim.py",
    "Advanced": "Axiom_Advanced_Generic_slim.py",
    "Monster":  "Axiom_Monster_Generic_slim.py",
    "Ultimate": "Axiom_Ultimate_Generic_slim.py",
    "Custom":   "Axiom_Custom_Generic_slim.py",
}

_ANSI_RE = re.compile(r'(?:\x1b\[[0-9;?]*[A-Za-z])|(?:\x1b\([A-Za-z0-9])|(?:\[[0-9;]{1,3}m)')
_MENU_SQ_RE = re.compile(r'^\s*\[([0-9A-Za-z]{1,3})\]\s+(.+?)\s*$')
_MENU_DOT_RE = re.compile(r'^\s*([0-9A-Za-z]{1,3})\.\s+(.+?)\s*$')
_NET_RE = re.compile(r'\s*\[Net:[^\]]*\]\s*$', re.I)

# ---------------- android patches ----------------
_MAIN_THREAD_IDENT = threading.main_thread().ident

def _install_signal_patch():
    _orig_signal = signal.signal
    _orig_alarm = getattr(signal, "alarm", None)
    _orig_setitimer = getattr(signal, "setitimer", None)
    _orig_siginterrupt = getattr(signal, "siginterrupt", None)

    def _safe_signal(signum, handler):
        if threading.get_ident() != _MAIN_THREAD_IDENT:
            return signal.SIG_DFL
        try: return _orig_signal(signum, handler)
        except Exception: return signal.SIG_DFL

    def _safe_alarm(seconds):
        if threading.get_ident() != _MAIN_THREAD_IDENT:
            return 0
        try: return _orig_alarm(seconds)
        except Exception: return 0

    def _safe_setitimer(which, seconds, interval=0.0):
        if threading.get_ident() != _MAIN_THREAD_IDENT:
            return (0.0, 0.0)
        try: return _orig_setitimer(which, seconds, interval)
        except Exception: return (0.0, 0.0)

    def _safe_siginterrupt(signum, flag):
        if threading.get_ident() != _MAIN_THREAD_IDENT:
            return None
        try: return _orig_siginterrupt(signum, flag)
        except Exception: return None

    signal.signal = _safe_signal
    if _orig_alarm is not None: signal.alarm = _safe_alarm
    if _orig_setitimer is not None: signal.setitimer = _safe_setitimer
    if _orig_siginterrupt is not None: signal.siginterrupt = _safe_siginterrupt


def _install_mp_stub():
    import queue as _queue
    fake_sync = types.ModuleType("multiprocessing.synchronize")

    class SemLock:
        def __init__(self, *a, **k): pass
        def acquire(self, *a, **k): return True
        def release(self): pass
        def __enter__(self): return self
        def __exit__(self, *a): return False

    fake_sync.SemLock = SemLock
    fake_sync.Lock = threading.Lock
    fake_sync.RLock = threading.RLock
    fake_sync.Semaphore = threading.Semaphore
    fake_sync.BoundedSemaphore = threading.BoundedSemaphore
    fake_sync.Event = threading.Event
    fake_sync.Condition = threading.Condition
    try:
        fake_sync.Barrier = threading.Barrier
    except Exception:
        class _Barrier:
            def __init__(self, *a, **k): pass
            def wait(self, *a, **k): return 0
        fake_sync.Barrier = _Barrier
    sys.modules["multiprocessing.synchronize"] = fake_sync

    class _Queue(_queue.Queue):
        def close(self): pass
        def join_thread(self): pass
        def cancel_join_thread(self): pass

    class _Process(threading.Thread):
        def __init__(self, group=None, target=None, name=None, args=(), kwargs=None, daemon=None):
            super().__init__(target=target, name=name, args=args, kwargs=kwargs or {}, daemon=daemon)
            self._target = target
            self._args = args
            self._kwargs = kwargs or {}
        def run(self):
            if self._target: self._target(*self._args, **self._kwargs)
        def terminate(self): pass
        @property
        def pid(self): return self.ident

    class _SharedValue:
        def __init__(self, value=0): self.value = value
        def get_lock(self): return threading.Lock()
        def get_obj(self): return self

    class _SharedArray(list):
        def __init__(self, size_or_initializer):
            if isinstance(size_or_initializer, int):
                super().__init__([0] * size_or_initializer)
            else:
                super().__init__(size_or_initializer)
        def get_lock(self): return threading.Lock()
        def get_obj(self): return self

    try:
        import multiprocessing as mp
        mp.synchronize = fake_sync
        mp.Lock = threading.Lock
        mp.RLock = threading.RLock
        mp.Semaphore = threading.Semaphore
        mp.BoundedSemaphore = threading.BoundedSemaphore
        mp.Event = threading.Event
        mp.Condition = threading.Condition
        if hasattr(fake_sync, "Barrier"): mp.Barrier = fake_sync.Barrier
        mp.Queue = _Queue
        mp.SimpleQueue = _Queue
        mp.JoinableQueue = _Queue
        mp.Process = _Process
        mp.current_process = threading.current_thread
        mp.active_children = lambda: []
        mp.cpu_count = lambda: os.cpu_count() or 1
        mp.Value = lambda typecode, value=0, lock=True: _SharedValue(value)
        mp.Array = lambda typecode, size_or_initializer, lock=True: _SharedArray(size_or_initializer)
        mp.freeze_support = lambda: None
        mp.set_start_method = lambda *a, **k: None
        mp.get_start_method = lambda *a, **k: "fork"
    except Exception:
        pass

    try:
        fake_pool = types.ModuleType("multiprocessing.pool")
        class _FakePool:
            def __init__(self, *a, **k): pass
            def map(self, fn, iterable, *a, **k): return [fn(x) for x in iterable]
            def imap(self, fn, iterable, *a, **k): return map(fn, iterable)
            def imap_unordered(self, fn, iterable, *a, **k): return map(fn, iterable)
            def starmap(self, fn, iterable, *a, **k): return [fn(*x) for x in iterable]
            def apply(self, fn, args=(), kwds=None): return fn(*args, **(kwds or {}))
            def apply_async(self, fn, args=(), kwds=None, callback=None):
                r = fn(*args, **(kwds or {}))
                if callback: callback(r)
                return types.SimpleNamespace(get=lambda timeout=None: r, ready=lambda: True)
            def close(self): pass
            def join(self): pass
            def terminate(self): pass
            def __enter__(self): return self
            def __exit__(self, *a): return False
        fake_pool.Pool = _FakePool
        fake_pool.ThreadPool = _FakePool
        sys.modules["multiprocessing.pool"] = fake_pool
    except Exception:
        pass
    return True


# ---------------- io bridge ----------------
class _Stream(io.TextIOBase):
    def __init__(self, cb): self._cb = cb
    def write(self, s):
        if s: self._cb(s)
        return len(s)
    def flush(self): pass


class _InputBridge(io.TextIOBase):
    def __init__(self):
        self._q = []
        self._ev = threading.Event()
        self._active = False
    def readline(self, *a):
        self._active = True
        self._ev.wait()
        self._ev.clear()
        self._active = False
        return (self._q.pop(0) if self._q else "") + "\n"
    def feed(self, l):
        self._q.append(l)
        self._ev.set()
    def is_active(self):
        return self._active


# ---------------- glass widgets ----------------
class GlassButton(Button):
    def __init__(self, tint=ACCENT, text_color=FG, radius=dp(12), selected=False, **kw):
        super().__init__(**kw)
        self.background_normal = ""
        self.background_color = (0, 0, 0, 0)
        self.color = text_color
        self._tint = tint
        self._radius = radius
        self._selected = selected
        self.halign = "center"
        self.valign = "middle"
        with self.canvas.before:
            self._c_bg = Color(1, 1, 1, 0.07)
            self._r_bg = RoundedRectangle(pos=self.pos, size=self.size, radius=[radius])
            self._c_bd = Color(tint[0], tint[1], tint[2], 0.45)
            self._l_bd = Line(rounded_rectangle=(self.x, self.y, self.width, self.height, radius), width=1.2)
        self.bind(pos=self._sync, size=self._sync_size, state=self._on_state)
        self._apply_visual()

    def _sync(self, *a):
        self._r_bg.pos = self.pos
        self._r_bg.size = self.size
        self._l_bd.rounded_rectangle = (self.x, self.y, self.width, self.height, self._radius)

    def _sync_size(self, *a):
        self._sync()
        try:
            self.text_size = (max(dp(20), self.width - dp(20)), None)
        except Exception:
            pass

    def _apply_visual(self):
        if self._selected:
            self._c_bg.rgba = (self._tint[0], self._tint[1], self._tint[2], 0.18)
            self._c_bd.rgba = (self._tint[0], self._tint[1], self._tint[2], 0.95)
        else:
            self._c_bg.rgba = (1, 1, 1, 0.07)
            self._c_bd.rgba = (self._tint[0], self._tint[1], self._tint[2], 0.45)

    def set_selected(self, sel):
        self._selected = sel
        self._apply_visual()

    def _on_state(self, *a):
        if self.state == "down":
            self._c_bg.rgba = (self._tint[0], self._tint[1], self._tint[2], 0.85)
            self.color = (0.05, 0.05, 0.05, 1)
        else:
            self._apply_visual()
            self.color = FG


class Card(BoxLayout):
    def __init__(self, bg=CARD, border=True, radius=dp(14), **kw):
        super().__init__(**kw)
        self._radius = radius
        with self.canvas.before:
            self._c1 = Color(*bg)
            self._r1 = RoundedRectangle(pos=self.pos, size=self.size, radius=[radius])
            if border:
                self._c2 = Color(*BORDER)
                self._l2 = Line(rounded_rectangle=(self.x, self.y, self.width, self.height, radius), width=1)
        self.bind(pos=self._sync, size=self._sync)
        self._border = border

    def _sync(self, *a):
        self._r1.pos = self.pos
        self._r1.size = self.size
        if self._border:
            self._l2.rounded_rectangle = (self.x, self.y, self.width, self.height, self._radius)


# ---------------- license gate ----------------
class LicenseGate(BoxLayout):
    def __init__(self, on_verify=None, **kw):
        super().__init__(orientation="vertical", padding=dp(16), spacing=dp(10), **kw)
        self.on_verify = on_verify
        self.selected_tier = "Free"
        with self.canvas.before:
            Color(*CARD)
            self._bg = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(18)])
            Color(*ACCENT)
            self._bd = Line(rounded_rectangle=(self.x, self.y, self.width, self.height, dp(18)), width=1.5)
        self.bind(pos=self._sync, size=self._sync)

        self.add_widget(Label(text="[b]AXIOM[/b]", markup=True, font_size=dp(24),
                              color=ACCENT, size_hint_y=None, height=dp(30)))
        self.add_widget(Label(text="Select plan and enter license", font_size=dp(12),
                              color=DIM, size_hint_y=None, height=dp(18)))

        # HWID row
        hwid_row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(6))
        hwid_row.add_widget(Label(text="Device ID", font_size=dp(12), color=DIM,
                                  size_hint_x=None, width=dp(78)))
        self.hwid_field = TextInput(
            text="...", readonly=True, multiline=False,
            background_color=(0, 0, 0, 0), foreground_color=ACCENT,
            cursor_color=ACCENT, font_size=dp(14)
        )
        hwid_row.add_widget(self.hwid_field)
        self.copy_btn = GlassButton(text="COPY", size_hint_x=None, width=dp(66),
                                    font_size=dp(12), bold=True, tint=ACCENT)
        self.copy_btn.bind(on_press=lambda x: self._copy_hwid())
        hwid_row.add_widget(self.copy_btn)
        self.add_widget(hwid_row)

        grid = GridLayout(cols=2, spacing=dp(8), size_hint_y=None)
        grid.bind(minimum_height=grid.setter("height"))
        self._tier_buttons = {}
        for t in ["Free", "Beginner", "Advanced", "Monster", "Ultimate", "Custom"]:
            b = GlassButton(text=t, font_size=dp(13), bold=True, size_hint_y=None,
                            height=dp(42), tint=ACCENT, selected=(t == "Free"))
            b.bind(on_press=lambda x, name=t: self.select_tier(name))
            grid.add_widget(b)
            self._tier_buttons[t] = b
        self.add_widget(grid)

        token_card = Card(orientation="vertical", bg=(0.05, 0.06, 0.08, 1),
                          padding=dp(6), size_hint_y=None, height=dp(56))
        self.token_inp = TextInput(
            hint_text="License token...", multiline=False,
            background_color=(0, 0, 0, 0), foreground_color=FG,
            cursor_color=ACCENT, hint_text_color=(0.45, 0.48, 0.55, 1),
            font_size=dp(13)
        )
        token_card.add_widget(self.token_inp)
        self.add_widget(token_card)

        self.status = Label(text="", font_size=dp(12), color=DIM,
                            size_hint_y=None, height=dp(20))
        self.add_widget(self.status)

        self.verify_btn = GlassButton(text="VERIFY", font_size=dp(14), bold=True,
                                      size_hint_y=None, height=dp(46), tint=OK)
        self.verify_btn.bind(on_press=lambda x: self._verify())
        self.add_widget(self.verify_btn)

    def _sync(self, *a):
        self._bg.pos = self.pos
        self._bg.size = self.size
        self._bd.rounded_rectangle = (self.x, self.y, self.width, self.height, dp(18))

    def set_hwid(self, hwid):
        try:
            self.hwid_field.text = hwid or "..."
        except Exception:
            pass

    def _copy_hwid(self):
        try:
            Clipboard.copy(self.hwid_field.text or "")
            self.set_status("Device ID copied", OK)
        except Exception:
            pass

    def select_tier(self, tier):
        self.selected_tier = tier
        for t, b in self._tier_buttons.items():
            b.set_selected(t == tier)

    def _verify(self):
        if self.on_verify:
            self.on_verify(self.selected_tier, self.token_inp.text)

    def set_status(self, msg, color=DIM):
        self.status.text = msg
        self.status.color = color

    def set_busy(self, busy):
        self.verify_btn.disabled = busy
        self.verify_btn.opacity = 0.5 if busy else 1
        for b in self._tier_buttons.values():
            b.disabled = busy
            b.opacity = 0.5 if busy else 1


# ---------------- main UI ----------------
class AxiomUI(BoxLayout):
    def __init__(self, **kw):
        super().__init__(orientation="vertical", padding=0, spacing=0, **kw)
        try:
            with self.canvas.before:
                Color(*BG)
                self._bg = Rectangle(pos=self.pos, size=self.size)
            self.bind(pos=self._rd, size=self._rd)

            self._stdout = sys.stdout
            self._stdin = sys.stdin
            self._bridge = _InputBridge()
            self._stdin_replaced = False
            self._run = threading.Event()
            self._hwid = None
            self._selected_tier = "Free"
            self._license_gate_visible = True
            self._license_ok = False
            self._line_buf = ""
            self._menu_items = []
            self._console_visible = False
            self._verifying = False
            self._last_menu_key = None
            self._menu_stack = []

            try:
                _install_signal_patch()
                _install_mp_stub()
            except Exception:
                pass

            self.license_layer = FloatLayout(size_hint_y=1)
            self.gate = LicenseGate(
                on_verify=self.verify_license,
                size_hint=(None, None),
                size=(dp(360), dp(500)),
                pos_hint={"center_x": 0.5, "center_y": 0.5}
            )
            self.license_layer.add_widget(self.gate)
            self.add_widget(self.license_layer)

            self.app_layer = BoxLayout(orientation="vertical", padding=dp(12),
                                       spacing=dp(8), size_hint_y=None,
                                       height=0, opacity=0, disabled=True)
            self.add_widget(self.app_layer)
            self._build_app_layer()

            Clock.schedule_once(self._post_start, 0.3)

        except Exception:
            self.out = TextInput(readonly=True, text="[!] UI init error:\n" + traceback.format_exc())
            self.add_widget(self.out)

    def _build_app_layer(self):
        # header: title + version on top, group name below
        hdr = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(78),
                        spacing=dp(2))
        top = BoxLayout(size_hint_y=None, height=dp(38))
        title = Label(text="[b]AXIOM[/b]  [color=#ffb060]v24.7[/color]",
                      markup=True, font_size=dp(22), color=ACCENT,
                      halign="left", valign="middle")
        title.bind(size=lambda l, *a: setattr(l, "text_size", l.size))
        top.add_widget(title)
        self.lic = Label(text="License: ...", font_size=dp(12), color=DIM,
                         halign="right", valign="middle", size_hint_x=0.55)
        self.lic.bind(size=lambda l, *a: setattr(l, "text_size", l.size))
        top.add_widget(self.lic)
        hdr.add_widget(top)

        grp = Label(text="A.N.T.H GROUP  ·  ALL RIGHTS RECEIVED 2027",
                    font_size=dp(11), color=GOLD,
                    halign="center", valign="middle", size_hint_y=None, height=dp(20))
        grp.bind(size=lambda l, *a: setattr(l, "text_size", l.size))
        hdr.add_widget(grp)

        self.app_layer.add_widget(hdr)

        # decorative gold line
        line_box = BoxLayout(size_hint_y=None, height=dp(2))
        with line_box.canvas.before:
            Color(*GOLD)
            self._accent = Rectangle(pos=line_box.pos, size=line_box.size)
        line_box.bind(pos=lambda l, *a: setattr(self._accent, "pos", l.pos),
                      size=lambda l, *a: setattr(self._accent, "size", l.size))
        self.app_layer.add_widget(line_box)

        # menu area (glass grid)
        self.menu_scroll = ScrollView(size_hint_y=1, do_scroll_x=False, bar_width=dp(3))
        self.menu_grid = GridLayout(cols=2, spacing=dp(10), size_hint_y=None, padding=dp(4))
        self.menu_grid.bind(minimum_height=self.menu_grid.setter("height"))
        self.menu_scroll.add_widget(self.menu_grid)
        self.app_layer.add_widget(self.menu_scroll)

        # console card
        self.console_card = Card(orientation="vertical", bg=CARD, padding=dp(8),
                                 spacing=dp(6), size_hint_y=None, height=0,
                                 opacity=0, disabled=True)
        self.console_out = TextInput(
            readonly=True,
            background_color=(0, 0, 0, 0),
            foreground_color=(0.88, 0.93, 0.98, 1),
            cursor_color=ACCENT,
            font_size=dp(12),
            do_wrap=True
        )
        self.console_card.add_widget(self.console_out)

        # input row
        input_row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(6))
        self.prompt_inp = TextInput(
            hint_text="input...", multiline=False,
            background_color=(0, 0, 0, 0), foreground_color=FG,
            cursor_color=ACCENT, hint_text_color=(0.45, 0.48, 0.55, 1),
            font_size=dp(13)
        )
        self.prompt_inp.bind(on_text_validate=self._send_prompt)
        input_row.add_widget(self.prompt_inp)
        self.console_card.add_widget(input_row)

        # nav row: BACK / HOME / SEND
        nav = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(6))
        back_btn = GlassButton(text="BACK", font_size=dp(12), bold=True,
                               size_hint_x=1, tint=ACCENT2)
        back_btn.bind(on_press=lambda x: self._nav_back())
        nav.add_widget(back_btn)

        home_btn = GlassButton(text="HOME", font_size=dp(12), bold=True,
                               size_hint_x=1, tint=ACCENT2)
        home_btn.bind(on_press=lambda x: self._nav_home())
        nav.add_widget(home_btn)

        send_btn = GlassButton(text="SEND", font_size=dp(12), bold=True,
                               size_hint_x=1, tint=ACCENT,
                               text_color=(0.05, 0.05, 0.05, 1))
        send_btn.bind(on_press=lambda x: self._send_prompt(self.prompt_inp))
        nav.add_widget(send_btn)

        self.console_card.add_widget(nav)
        self.app_layer.add_widget(self.console_card)

        self.stop_btn = GlassButton(text="STOP", size_hint_y=None, height=dp(40),
                                    font_size=dp(14), bold=True, tint=ERR)
        self.stop_btn.bind(on_press=lambda x: self.stop())
        self.app_layer.add_widget(self.stop_btn)

    def _rd(self, *a):
        try:
            self._bg.pos = self.pos
            self._bg.size = self.size
        except Exception:
            pass

    # ---------------- lifecycle ----------------
    def _post_start(self, dt):
        try:
            self._hwid = self._ensure_hwid()
            udir = self._udir()
            try: os.makedirs(udir, exist_ok=True)
            except Exception: pass
            os.environ["HOME"] = udir
            os.environ["AXIOM_HWID"] = self._hwid or ""
            self.gate.set_hwid(self._hwid)
        except Exception:
            self._hwid = "UNKNOWN"
            self.gate.set_hwid("UNKNOWN")

        saved = self._load_saved_license()
        if saved:
            tier = saved.get("tier", "Free")
            token = saved.get("token", "")
            self.gate.select_tier(tier)
            self.gate.token_inp.text = token
            self.gate.set_status("Checking saved license...", DIM)
            self.gate.set_busy(True)
            self._selected_tier = tier
            self._verifying = True
            self._start_tier(tier, token)
        else:
            self._show_license_gate("Enter Device ID and token", DIM)

    def _udir(self):
        try:
            return App.get_running_app().user_data_dir
        except Exception:
            return "/sdcard/.axiom"

    def _ensure_hwid(self):
        udir = self._udir()
        try: os.makedirs(udir, exist_ok=True)
        except Exception: pass
        p = os.path.join(udir, ".axiom_hwid")
        if os.path.exists(p):
            try:
                v = open(p).read().strip().upper()
                if v: return v
            except Exception: pass
        aid = None
        try:
            from jnius import autoclass
            S = autoclass("android.provider.Settings$Secure")
            act = autoclass("org.kivy.android.PythonActivity").mActivity
            aid = S.getString(act.getContentResolver(), S.ANDROID_ID)
        except Exception:
            pass
        h = hashlib.md5((aid or str(random.random())).encode()).hexdigest()[:8].upper()
        try: open(p, "w").write(h)
        except Exception: pass
        return h

    # ---------------- saved license ----------------
    def _license_path(self):
        return os.path.join(self._udir(), ".axiom_license.txt")

    def _save_license(self, tier, token):
        try:
            os.makedirs(self._udir(), exist_ok=True)
            open(self._license_path(), "w").write(json.dumps({"tier": tier, "token": token}))
        except Exception:
            pass

    def _load_saved_license(self):
        try:
            p = self._license_path()
            if os.path.exists(p):
                return json.loads(open(p).read())
        except Exception:
            pass
        return None

    def _clear_saved_license(self):
        try:
            p = self._license_path()
            if os.path.exists(p):
                os.remove(p)
        except Exception:
            pass

    # ---------------- license gate ----------------
    def _show_license_gate(self, msg="", color=DIM):
        self._license_gate_visible = True
        self._license_ok = False
        self._verifying = False
        self.license_layer.size_hint_y = 1
        self.license_layer.opacity = 1
        self.license_layer.disabled = False
        self.app_layer.size_hint_y = None
        self.app_layer.height = 0
        self.app_layer.opacity = 0
        self.app_layer.disabled = True
        self.gate.set_busy(False)
        self.gate.set_status(msg, color)
        self.menu_grid.clear_widgets()
        self.console_out.text = ""
        self._console_visible = False
        self._line_buf = ""
        self._menu_items = []
        self._menu_stack = []

    def _hide_license_gate(self):
        self._license_gate_visible = False
        self._license_ok = True
        self._verifying = False
        self.license_layer.size_hint_y = None
        self.license_layer.height = 0
        self.license_layer.opacity = 0
        self.license_layer.disabled = True
        self.app_layer.size_hint_y = 1
        self.app_layer.height = 0
        self.app_layer.opacity = 1
        self.app_layer.disabled = False
        self.gate.set_busy(False)
        hw = self._hwid[:8] if self._hwid else "?"
        self.lic.text = f"{self._selected_tier}  ·  {hw}"

    def verify_license(self, tier, token):
        token = (token or "").strip()
        if not token:
            self.gate.set_status("Enter license token", ERR)
            return
        self._selected_tier = tier
        self._save_license(tier, token)
        self.gate.set_status("Verifying...", DIM)
        self.gate.set_busy(True)
        self._verifying = True
        self._start_tier(tier, token)

    # ---------------- menu / console ----------------
    def _show_menu(self, items):
        self._hide_console()
        self._menu_stack.append(list(items))
        self.menu_grid.clear_widgets()
        for key, label in items:
            txt = (label or "").strip()
            if len(txt) > 34:
                txt = txt[:32] + "…"
            b = GlassButton(text=txt, font_size=dp(14), bold=True,
                            size_hint_y=None, height=dp(66), tint=ACCENT)
            b.bind(on_press=lambda x, k=key: self._on_menu_choice(k))
            self.menu_grid.add_widget(b)
        self.menu_scroll.size_hint_y = 1
        self.menu_scroll.opacity = 1
        self.menu_scroll.disabled = False

    def _on_menu_choice(self, key):
        try:
            self._last_menu_key = str(key)
            self._bridge.feed(str(key))
            self.menu_grid.clear_widgets()
            lbl = Label(text="...", color=DIM, font_size=dp(14),
                        size_hint_y=None, height=dp(80))
            self.menu_grid.add_widget(lbl)
        except Exception:
            pass

    def _nav_back(self):
        try:
            self._bridge.feed("0")
            self._menu_items = []
            self.menu_grid.clear_widgets()
            lbl = Label(text="...", color=DIM, font_size=dp(14),
                        size_hint_y=None, height=dp(80))
            self.menu_grid.add_widget(lbl)
        except Exception:
            pass

    def _nav_home(self):
        try:
            self._bridge.feed("Q")
            self._menu_items = []
            self._menu_stack = []
            self.menu_grid.clear_widgets()
            lbl = Label(text="...", color=DIM, font_size=dp(14),
                        size_hint_y=None, height=dp(80))
            self.menu_grid.add_widget(lbl)
        except Exception:
            pass

    def _show_console_line(self, line):
        try:
            if not self._console_visible:
                self._console_visible = True
                self.menu_scroll.size_hint_y = None
                self.menu_scroll.height = 0
                self.menu_scroll.opacity = 0
                self.menu_scroll.disabled = True
                self.console_card.size_hint_y = 1
                self.console_card.height = 0
                self.console_card.opacity = 1
                self.console_card.disabled = False
                self.console_out.text = ""
            cur = self.console_out.text
            if line.strip() == "" and cur.endswith("\n\n"):
                return
            self.console_out.text = cur + line + "\n"
            self.console_out.cursor = (0, len(self.console_out.text.splitlines()))
        except Exception:
            pass

    def _hide_console(self):
        self._console_visible = False
        self.console_card.size_hint_y = None
        self.console_card.height = 0
        self.console_card.opacity = 0
        self.console_card.disabled = True
        self.menu_scroll.size_hint_y = 1
        self.menu_scroll.height = 0
        self.menu_scroll.opacity = 1
        self.menu_scroll.disabled = False

    def _send_prompt(self, *a):
        try:
            if not self._stdin_replaced:
                return
            txt = self.prompt_inp.text
            self._bridge.feed(txt)
            self.prompt_inp.text = ""
            self.console_out.text += f"\n[>] {txt}\n"
        except Exception:
            pass

    # ---------------- output parser ----------------
    def _app(self, txt):
        try:
            Clock.schedule_once(lambda dt: self._app_ui(txt), 0)
        except Exception:
            pass

    def _app_ui(self, txt):
        try:
            clean = _ANSI_RE.sub("", txt)
            if not clean:
                return
            low = clean.lower()

            # license errors surface on gate
            if any(k in low for k in ("invalid license", "verify error", "invalid license signature", "license invalid", "signature mismatch")):
                self._clear_saved_license()
                self._show_license_gate("Invalid license", ERR)
                return

            # in-slim crash lines surfacing while verifying
            if self._license_gate_visible and self._verifying:
                for pat in ("[!] error:", "name '", "is not defined", "traceback", "no module named", "import failed", "patch #"):
                    if pat in low:
                        self.gate.set_busy(False)
                        self.gate.set_status(clean.strip().splitlines()[0][:70], ERR)
                        self._verifying = False
                        return

            self._line_buf += clean
            lines = self._line_buf.split("\n")
            self._line_buf = lines.pop() if lines else ""
            for raw in lines:
                self._process_line(raw)
        except Exception:
            pass

    def _process_line(self, raw):
        s = raw.strip()
        if not s:
            return

        if s.startswith("Enter License Token") or s.startswith("HWID:") or s.startswith("[+] License:") or s.startswith("[!] License"):
            if "[+] License:" in s:
                self._license_ok = True
            return

        if self._license_gate_visible and self._verifying:
            low = s.lower()
            if any(k in low for k in ("error", "exception", "traceback", "import failed", "no module named", "patch #", "not defined")):
                self.gate.set_busy(False)
                self.gate.set_status(s[:70], ERR)
                self._verifying = False
                return

        m = _MENU_SQ_RE.match(s) or _MENU_DOT_RE.match(s)
        if m:
            key = m.group(1)
            label = _NET_RE.sub("", m.group(2)).strip()
            self._menu_items.append((key, label))
            return

        if re.match(r'^[=\-_*~#\s]+$', s):
            return

        if s.startswith("Choice:"):
            if len(self._menu_items) >= 2:
                self._finalize_menu(list(self._menu_items))
                self._menu_items = []
            return

        if ("AXIOM ULTIMATE HUNTER" in s or "PROUDLY PRESENTED" in s or
            "A.N.T.H GROUP" in s or s.startswith("=== ") or s.startswith("Net:")):
            return

        if len(self._menu_items) >= 2:
            self._finalize_menu(list(self._menu_items))
            self._menu_items = []

        self._show_console_line(raw)

    def _finalize_menu(self, items):
        if self._license_gate_visible:
            self._hide_license_gate()
        self._show_menu(items)

    # ---------------- tier execution ----------------
    def _start_tier(self, tier, token):
        if self._run.is_set():
            return
        fn = TIER_MAP.get(tier)
        if not fn:
            self.gate.set_status("Unknown tier", ERR)
            self.gate.set_busy(False)
            self._verifying = False
            return
        threading.Thread(target=self._run_tier, args=(tier, fn, token), daemon=True).start()

    def _run_tier(self, tier, fn, token=None):
        _orig_expanduser = os.path.expanduser
        _orig_home = os.environ.get("HOME")
        try:
            self._run.set()
            try:
                _install_signal_patch()
                _install_mp_stub()
            except Exception:
                pass

            udir = self._udir()
            try: os.makedirs(udir, exist_ok=True)
            except Exception: pass
            os.environ["HOME"] = udir
            if self._hwid:
                os.environ["AXIOM_HWID"] = self._hwid

            def _expanduser(p):
                if p == "~": return udir
                if isinstance(p, str) and p.startswith("~/"):
                    return os.path.join(udir, p[2:])
                return _orig_expanduser(p)
            os.path.expanduser = _expanduser

            self._stdout = sys.stdout
            sys.stdout = _Stream(self._app)
            self._stdin = sys.stdin
            sys.stdin = self._bridge
            self._stdin_replaced = True

            if token:
                self._bridge.feed(token)

            try:
                import importlib
                modname = fn[:-3] if fn.endswith(".py") else fn
                mod = None
                try:
                    mod = importlib.import_module(modname)
                except Exception as imp_err:
                    import importlib.util
                    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), fn)
                    if os.path.isfile(path):
                        spec = importlib.util.spec_from_file_location("ax_slim", path)
                        mod = importlib.util.module_from_spec(spec)
                        spec.loader.exec_module(mod)
                    else:
                        if self._license_gate_visible:
                            self.gate.set_busy(False)
                            self.gate.set_status(f"Import failed: {imp_err}"[:64], ERR)
                            self._verifying = False
                        else:
                            self._show_console_line(f"[!] import failed: {imp_err}")
                        return

                ran = False
                for e in ("main", "run", "start"):
                    f = getattr(mod, e, None)
                    if callable(f):
                        f(); ran = True; break
                if not ran:
                    pass
            except SystemExit:
                if self._verifying:
                    self.gate.set_busy(False)
                    self.gate.set_status("License rejected", ERR)
                    self._verifying = False
            except Exception:
                if self._license_gate_visible and self._verifying:
                    self.gate.set_busy(False)
                    self.gate.set_status("License error", ERR)
                    self._verifying = False
                else:
                    self._show_console_line("[!] Exception:\n" + traceback.format_exc())
            finally:
                sys.stdout = self._stdout
                sys.stdin = self._stdin
                self._stdin_replaced = False
        except Exception:
            pass
        finally:
            try:
                os.path.expanduser = _orig_expanduser
                if _orig_home is None:
                    os.environ.pop("HOME", None)
                else:
                    os.environ["HOME"] = _orig_home
            except Exception:
                pass
            self._run.clear()

    def stop(self):
        try:
            if self._console_visible:
                self.console_out.text += "\n[!] STOP requested\n"
        except Exception:
            pass


class AxiomApp(App):
    def build(self):
        try:
            Window.clearcolor = BG
            self.title = "Axiom wallet monster"
            return AxiomUI()
        except Exception:
            lbl = Label(text="FATAL:\n" + traceback.format_exc(),
                        halign="left", valign="middle", font_size=dp(11))
            lbl.bind(size=lambda l, *a: setattr(l, "text_size", l.size))
            return lbl


if __name__ == "__main__":
    AxiomApp().run()
