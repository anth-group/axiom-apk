# main.py - Axiom wallet monster v24.7 (final - inline menus + theme + license)
import os, sys, io, json, threading, hashlib, random, traceback, types, signal, re, time, builtins
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.filechooser import FileChooserListView
from kivy.uix.popup import Popup
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.core.clipboard import Clipboard
from kivy.metrics import dp
from kivy.graphics import Color, Rectangle, RoundedRectangle, Line

THEMES = {
    "dark": {
        "BG": (0.035, 0.040, 0.055, 1),
        "CARD": (0.075, 0.085, 0.110, 1),
        "FG": (0.93, 0.94, 0.97, 1),
        "DIM": (0.55, 0.58, 0.64, 1),
        "BORDER": (0.18, 0.20, 0.27, 1),
        "INPUT": (0.05, 0.06, 0.08, 1),
        "CONSOLE_FG": (0.88, 0.93, 0.98, 1),
    },
    "light": {
        "BG": (0.965, 0.968, 0.975, 1),
        "CARD": (1.0, 1.0, 1.0, 1),
        "FG": (0.10, 0.12, 0.16, 1),
        "DIM": (0.45, 0.48, 0.56, 1),
        "BORDER": (0.80, 0.83, 0.88, 1),
        "INPUT": (0.94, 0.95, 0.97, 1),
        "CONSOLE_FG": (0.10, 0.12, 0.16, 1),
    },
}

BG = THEMES["dark"]["BG"]
CARD = THEMES["dark"]["CARD"]
FG = THEMES["dark"]["FG"]
DIM = THEMES["dark"]["DIM"]
BORDER = THEMES["dark"]["BORDER"]
INPUT_BG = THEMES["dark"]["INPUT"]
CONSOLE_FG = THEMES["dark"]["CONSOLE_FG"]

ACCENT = (1.00, 0.48, 0.12, 1)
ACCENT2 = (1.00, 0.70, 0.30, 1)
OK = (0.30, 0.85, 0.45, 1)
ERR = (0.95, 0.35, 0.35, 1)
GOLD = (1.00, 0.80, 0.35, 1)

def _apply_theme(theme):
    global BG, CARD, FG, DIM, BORDER, INPUT_BG, CONSOLE_FG
    t = THEMES.get(theme, THEMES["dark"])
    BG, CARD, FG, DIM, BORDER, INPUT_BG, CONSOLE_FG = (
        t["BG"], t["CARD"], t["FG"], t["DIM"], t["BORDER"], t["INPUT"], t["CONSOLE_FG"]
    )

TIER_MAP = {
    "Free":     "Axiom_Free_Generic_slim.py",
    "Beginner": "Axiom_Beginner_Generic_slim.py",
    "Advanced": "Axiom_Advanced_Generic_slim.py",
    "Monster":  "Axiom_Monster_Generic_slim.py",
    "Ultimate": "Axiom_Ultimate_Generic_slim.py",
    "Custom":   "Axiom_Custom_Generic_slim.py",
}

_ANSI_RE = re.compile(r'(?:\x1b\[[0-9;?]*[A-Za-z])|(?:\x1b\([A-Za-z0-9])|(?:\[[0-9;]{1,3}m)')

_MENU_PATTERNS = [
    re.compile(r'^\s*\[([0-9A-Za-z]{1,3})\]\s+(.+?)\s*$'),
    re.compile(r'^\s*([0-9A-Za-z]{1,3})[\.\)]\s+(.+?)\s*$'),
    re.compile(r'^\s*([0-9A-Za-z]{1,3})\s*[-–—:]\s+(.+?)\s*$'),
    re.compile(r'^\s*[-–—•]\s*([0-9A-Za-z]{1,3})\s*[\.\)]?\s+(.+?)\s*$'),
]

# inline menu: چند گزینه در یک خط مثل "1. Check Seed  2. Check Private Key  0. Back"
_INLINE_MENU_RE = re.compile(
    r'([0-9A-Za-z]{1,3})[\.\)]\s+(.+?)(?=\s+[0-9A-Za-z]{1,3}[\.\)]\s+|\s*$)'
)
_NET_LINE_RE = re.compile(r'^\s*(Net|BSC|TRON|BTC|LTC|DOGE|SOL|ETH|ARB|BASE|OP|AVAX)\s*[:|]', re.I)
_NET_RE = re.compile(r'\s*\[Net:[^\]]*\]\s*$', re.I)
_CHOICE_RE = re.compile(r'^\s*(choice|select|enter choice|option)\b', re.I)
_TOKEN_RE = re.compile(r'eyJ[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+')

def _valid_menu_key(k):
    if not k:
        return False
    if k.isdigit() and len(k) <= 2:
        return True
    if len(k) == 1 and k.isalpha():
        return True
    return False

_MAIN_THREAD_IDENT = threading.main_thread().ident

# ---------------- SAFE path shim ----------------
_ORIG_OPEN = builtins.open
_ORIG_EXISTS = os.path.exists
_ORIG_MAKEDIRS = os.makedirs
_ORIG_LISTDIR = os.listdir
_ORIG_ISFILE = os.path.isfile
_ORIG_ISDIR = os.path.isdir
_ORIG_OS_OPEN = os.open
_ORIG_OS_MKDIR = os.mkdir
_ORIG_REMOVE = os.remove
_ORIG_RENAME = os.rename
_ORIG_STAT = os.stat
_SHIM_LIVE_DIR = None
_SHIM_INSTALLED = False

def _get_shim_live_dir():
    global _SHIM_LIVE_DIR
    if _SHIM_LIVE_DIR:
        return _SHIM_LIVE_DIR
    base = None
    try:
        base = App.get_running_app().user_data_dir
    except Exception:
        base = os.environ.get("AXIOM_LIVE_DIR") or "/sdcard/.axiom"
    _SHIM_LIVE_DIR = os.path.join(base, "live")
    try:
        _ORIG_MAKEDIRS(_SHIM_LIVE_DIR, exist_ok=True)
    except Exception:
        pass
    return _SHIM_LIVE_DIR

def _map_live_path(p):
    try:
        if isinstance(p, bytes):
            s = p.decode("utf-8", "ignore")
            m = _map_live_path(s)
            if m != s:
                return m.encode("utf-8")
            return p
        if not isinstance(p, str):
            return p
        if "_python_bundle" in p or p.endswith(".pyc") or "/files/app/" in p or "/files/app" in p:
            return p
        if p == "/sdcard/live":
            return _get_shim_live_dir()
        if p.startswith("/sdcard/live/"):
            rel = p[len("/sdcard/live/"):]
            return os.path.join(_get_shim_live_dir(), rel)
        if p == "/sdcard":
            return os.path.dirname(_get_shim_live_dir())
        if p.startswith("/sdcard/"):
            rel = p[len("/sdcard/"):]
            try: base = os.path.dirname(_get_shim_live_dir())
            except Exception: base = "/sdcard/.axiom"
            return os.path.join(base, rel)
    except Exception:
        return p
    return p

def _install_path_shim():
    global _SHIM_INSTALLED
    if _SHIM_INSTALLED:
        return
    _SHIM_INSTALLED = True
    def _open(file, *a, **k):
        return _ORIG_OPEN(_map_live_path(file), *a, **k)
    def _exists(p):
        return _ORIG_EXISTS(_map_live_path(p))
    def _makedirs(p, *a, **k):
        return _ORIG_MAKEDIRS(_map_live_path(p), *a, **k)
    def _listdir(p="."):
        return _ORIG_LISTDIR(_map_live_path(p))
    def _isfile(p):
        return _ORIG_ISFILE(_map_live_path(p))
    def _isdir(p):
        return _ORIG_ISDIR(_map_live_path(p))
    def _os_open(p, *a, **k):
        return _ORIG_OS_OPEN(_map_live_path(p), *a, **k)
    def _os_mkdir(p, *a, **k):
        return _ORIG_OS_MKDIR(_map_live_path(p), *a, **k)
    def _remove(p, *a, **k):
        return _ORIG_REMOVE(_map_live_path(p), *a, **k)
    def _rename(a, b):
        return _ORIG_RENAME(_map_live_path(a), _map_live_path(b))
    def _stat(p, *a, **k):
        return _ORIG_STAT(_map_live_path(p), *a, **k)
    builtins.open = _open
    os.path.exists = _exists
    os.makedirs = _makedirs
    os.listdir = _listdir
    os.path.isfile = _isfile
    os.path.isdir = _isdir
    os.open = _os_open
    os.mkdir = _os_mkdir
    os.remove = _remove
    os.rename = _rename
    os.stat = _stat

# ---------------- android patches ----------------
def _install_signal_patch():
    _orig_signal = signal.signal
    _orig_alarm = getattr(signal, "alarm", None)
    _orig_setitimer = getattr(signal, "setitimer", None)
    _orig_siginterrupt = getattr(signal, "siginterrupt", None)
    def _safe_signal(signum, handler):
        if threading.get_ident() != _MAIN_THREAD_IDENT: return signal.SIG_DFL
        try: return _orig_signal(signum, handler)
        except Exception: return signal.SIG_DFL
    def _safe_alarm(seconds):
        if threading.get_ident() != _MAIN_THREAD_IDENT: return 0
        try: return _orig_alarm(seconds)
        except Exception: return 0
    def _safe_setitimer(which, seconds, interval=0.0):
        if threading.get_ident() != _MAIN_THREAD_IDENT: return (0.0, 0.0)
        try: return _orig_setitimer(which, seconds, interval)
        except Exception: return (0.0, 0.0)
    def _safe_siginterrupt(signum, flag):
        if threading.get_ident() != _MAIN_THREAD_IDENT: return None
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
    try: fake_sync.Barrier = threading.Barrier
    except Exception:
        class _B:
            def __init__(self, *a, **k): pass
            def wait(self, *a, **k): return 0
        fake_sync.Barrier = _B
    sys.modules["multiprocessing.synchronize"] = fake_sync
    class _Q(_queue.Queue):
        def close(self): pass
        def join_thread(self): pass
        def cancel_join_thread(self): pass
    class _P(threading.Thread):
        def __init__(self, group=None, target=None, name=None, args=(), kwargs=None, daemon=None):
            super().__init__(target=target, name=name, args=args, kwargs=kwargs or {}, daemon=daemon)
            self._target = target; self._args = args; self._kwargs = kwargs or {}
        def run(self):
            if self._target: self._target(*self._args, **self._kwargs)
        def terminate(self): pass
        @property
        def pid(self): return self.ident
    class _V:
        def __init__(self, value=0): self.value = value
        def get_lock(self): return threading.Lock()
        def get_obj(self): return self
    class _A(list):
        def __init__(self, s):
            super().__init__([0]*s if isinstance(s, int) else list(s))
        def get_lock(self): return threading.Lock()
        def get_obj(self): return self
    try:
        import multiprocessing as mp
        mp.synchronize = fake_sync
        mp.Lock = threading.Lock; mp.RLock = threading.RLock
        mp.Semaphore = threading.Semaphore; mp.BoundedSemaphore = threading.BoundedSemaphore
        mp.Event = threading.Event; mp.Condition = threading.Condition
        if hasattr(fake_sync, "Barrier"): mp.Barrier = fake_sync.Barrier
        mp.Queue = _Q; mp.SimpleQueue = _Q; mp.JoinableQueue = _Q
        mp.Process = _P
        mp.current_process = threading.current_thread
        mp.active_children = lambda: []
        mp.cpu_count = lambda: os.cpu_count() or 1
        mp.Value = lambda tc, v=0, l=True: _V(v)
        mp.Array = lambda tc, s, l=True: _A(s)
        mp.freeze_support = lambda: None
        mp.set_start_method = lambda *a, **k: None
        mp.get_start_method = lambda *a, **k: "fork"
    except Exception: pass
    try:
        fake_pool = types.ModuleType("multiprocessing.pool")
        class _FP:
            def __init__(self, *a, **k): pass
            def map(self, f, it, *a, **k): return [f(x) for x in it]
            def imap(self, f, it, *a, **k): return map(f, it)
            def imap_unordered(self, f, it, *a, **k): return map(f, it)
            def starmap(self, f, it, *a, **k): return [f(*x) for x in it]
            def apply(self, f, args=(), kwds=None): return f(*args, **(kwds or {}))
            def apply_async(self, f, args=(), kwds=None, callback=None):
                r = f(*args, **(kwds or {}))
                if callback: callback(r)
                return types.SimpleNamespace(get=lambda timeout=None: r, ready=lambda: True)
            def close(self): pass
            def join(self): pass
            def terminate(self): pass
            def __enter__(self): return self
            def __exit__(self, *a): return False
        fake_pool.Pool = _FP; fake_pool.ThreadPool = _FP
        sys.modules["multiprocessing.pool"] = fake_pool
    except Exception: pass
    return True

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
        self._lock = threading.Lock()
    def readline(self, *a):
        self._active = True
        self._ev.wait(timeout=30.0)
        self._ev.clear()
        self._active = False
        with self._lock:
            return (self._q.pop(0) if self._q else "") + "\n"
    def feed(self, l):
        with self._lock:
            self._q.append(str(l))
        self._ev.set()
    def clear(self):
        try:
            with self._lock:
                self._q.clear()
        except Exception: pass
        try: self._ev.clear()
        except Exception: pass
    def is_active(self): return self._active

class GlassButton(Button):
    def __init__(self, tint=ACCENT, radius=dp(12), selected=False, text_color=None, **kw):
        super().__init__(**kw)
        self.background_normal = ""
        self.background_color = (0, 0, 0, 0)
        self._text_color = text_color if text_color is not None else FG
        self.color = self._text_color
        self._tint = tint; self._radius = radius; self._selected = selected
        self.halign = "center"; self.valign = "middle"
        with self.canvas.before:
            self._c_bg = Color(1, 1, 1, 0.07)
            self._r_bg = RoundedRectangle(pos=self.pos, size=self.size, radius=[radius])
            self._c_bd = Color(tint[0], tint[1], tint[2], 0.45)
            self._l_bd = Line(rounded_rectangle=(self.x, self.y, self.width, self.height, radius), width=1.2)
        self.bind(pos=self._sync, size=self._sync_size, state=self._on_state, disabled=self._on_disabled)
        self._apply_visual()

    def _sync(self, *a):
        self._r_bg.pos = self.pos; self._r_bg.size = self.size
        self._l_bd.rounded_rectangle = (self.x, self.y, self.width, self.height, self._radius)
    def _sync_size(self, *a):
        self._sync()
        try: self.text_size = (max(dp(20), self.width - dp(20)), None)
        except Exception: pass
    def _apply_visual(self):
        if self.disabled:
            self._c_bg.rgba = (1, 1, 1, 0.03)
            self._c_bd.rgba = (self._tint[0], self._tint[1], self._tint[2], 0.20)
            self.color = (self._text_color[0], self._text_color[1], self._text_color[2], 0.45)
            return
        if self._selected:
            self._c_bg.rgba = (self._tint[0], self._tint[1], self._tint[2], 0.18)
            self._c_bd.rgba = (self._tint[0], self._tint[1], self._tint[2], 0.95)
        else:
            self._c_bg.rgba = (1, 1, 1, 0.07)
            self._c_bd.rgba = (self._tint[0], self._tint[1], self._tint[2], 0.45)
        self.color = self._text_color
    def _on_disabled(self, *a):
        self._apply_visual()
    def set_selected(self, sel):
        self._selected = sel; self._apply_visual()
    def set_disabled(self, d):
        self.disabled = d; self._apply_visual()
    def _on_state(self, *a):
        if self.state == "down" and not self.disabled:
            self._c_bg.rgba = (self._tint[0], self._tint[1], self._tint[2], 0.85)
            self.color = (0.05, 0.05, 0.05, 1)
        else:
            self._apply_visual()

class Card(BoxLayout):
    def __init__(self, bg=None, border=True, radius=dp(14), **kw):
        super().__init__(**kw)
        self._radius = radius; self._border = border
        with self.canvas.before:
            self._c1 = Color(*(bg or CARD))
            self._r1 = RoundedRectangle(pos=self.pos, size=self.size, radius=[radius])
            if border:
                self._c2 = Color(*BORDER)
                self._l2 = Line(rounded_rectangle=(self.x, self.y, self.width, self.height, radius), width=1)
        self.bind(pos=self._sync, size=self._sync)
    def _sync(self, *a):
        self._r1.pos = self.pos; self._r1.size = self.size
        if self._border:
            self._l2.rounded_rectangle = (self.x, self.y, self.width, self.height, self._radius)

class LicenseGate(BoxLayout):
    def __init__(self, on_verify=None, on_theme=None, **kw):
        super().__init__(orientation="vertical", padding=dp(16), spacing=dp(10), **kw)
        self.on_verify = on_verify
        self.on_theme = on_theme
        self.selected_tier = "Free"
        self._last_verify_ts = 0.0
        with self.canvas.before:
            self._bg_color = Color(*CARD)
            self._bg = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(18)])
            self._bd_color = Color(*ACCENT)
            self._bd = Line(rounded_rectangle=(self.x, self.y, self.width, self.height, dp(18)), width=1.5)
        self.bind(pos=self._sync, size=self._sync)

        trow = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(8))
        trow.add_widget(Label(text="", size_hint_x=0.82))
        self.theme_btn = GlassButton(text="THEME", size_hint_x=None, width=dp(66),
                                     font_size=dp(11), bold=True, tint=ACCENT2)
        self.theme_btn.bind(on_press=lambda x: self._toggle_theme())
        trow.add_widget(self.theme_btn)
        self.add_widget(trow)

        self.add_widget(Label(text="[b]AXIOM[/b]", markup=True, font_size=dp(24),
                              color=ACCENT, size_hint_y=None, height=dp(30)))
        self.add_widget(Label(text="Select plan and enter license", font_size=dp(12),
                              color=DIM, size_hint_y=None, height=dp(18)))

        hwid_row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(6))
        hwid_row.add_widget(Label(text="Device ID", font_size=dp(12), color=DIM,
                                  size_hint_x=None, width=dp(78)))
        self.hwid_field = TextInput(text="...", readonly=True, multiline=False,
                                    background_color=(0, 0, 0, 0),
                                    foreground_color=ACCENT, cursor_color=ACCENT,
                                    font_size=dp(14))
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

        token_row = BoxLayout(size_hint_y=None, height=dp(56), spacing=dp(6))
        token_card = Card(orientation="vertical", bg=INPUT_BG, padding=dp(6),
                          size_hint_x=0.66)
        self.token_inp = TextInput(
            hint_text="License token...", multiline=False,
            background_color=(0, 0, 0, 0), foreground_color=FG,
            cursor_color=ACCENT, hint_text_color=(DIM[0], DIM[1], DIM[2], 1),
            font_size=dp(13),
            keyboard_suggestions=False,
            input_type='text', write_tab=False,
        )
        self.token_inp.bind(on_text_validate=lambda x: self._verify())
        self.token_inp.bind(focus=self._on_token_focus)
        token_card.add_widget(self.token_inp)
        token_row.add_widget(token_card)

        self.verify_btn = GlassButton(text="VERIFY", font_size=dp(13), bold=True,
                                      size_hint_x=0.34, tint=OK)
        self.verify_btn.bind(on_press=lambda x: self._verify())
        token_row.add_widget(self.verify_btn)
        self.add_widget(token_row)

        aux_row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
        self.paste_btn = GlassButton(text="PASTE", font_size=dp(12), bold=True,
                                     size_hint_x=0.5, tint=ACCENT2)
        self.paste_btn.bind(on_press=lambda x: self._paste_clipboard())
        aux_row.add_widget(self.paste_btn)
        self.load_btn = GlassButton(text="LOAD FILE", font_size=dp(12), bold=True,
                                    size_hint_x=0.5, tint=ACCENT2)
        self.load_btn.bind(on_press=lambda x: self._open_file_chooser())
        aux_row.add_widget(self.load_btn)
        self.add_widget(aux_row)

        self.status = Label(text="", font_size=dp(12), color=DIM,
                            size_hint_y=None, height=dp(40),
                            halign="center", valign="middle")
        self.status.bind(size=lambda l, *a: setattr(l, "text_size", l.size))
        self.add_widget(self.status)

        self._popup = None
        self._busy_timer = None

    def _sync(self, *a):
        self._bg.pos = self.pos; self._bg.size = self.size
        self._bd.rounded_rectangle = (self.x, self.y, self.width, self.height, dp(18))
    def _toggle_theme(self):
        try:
            if self.on_theme: self.on_theme()
        except Exception: pass
    def set_hwid(self, hwid):
        try: self.hwid_field.text = hwid or "..."
        except Exception: pass
    def _copy_hwid(self):
        try:
            Clipboard.copy(self.hwid_field.text or "")
            self.set_status("Device ID copied", OK)
        except Exception as e:
            self.set_status(f"Copy err: {str(e)[:40]}", ERR)
    def select_tier(self, tier):
        try:
            self.selected_tier = tier
            for t, b in self._tier_buttons.items(): b.set_selected(t == tier)
        except Exception: pass

    def _on_token_focus(self, inst, val):
        if val:
            try:
                Window.show_keyboard()
                Clock.schedule_once(lambda dt: Window.show_keyboard(), 0.1)
            except Exception:
                pass

    def _paste_clipboard(self):
        try:
            data = ""
            try:
                data = Clipboard.paste() or ""
            except Exception:
                data = ""
            if not data:
                try:
                    data = Clipboard.get("text/plain") or ""
                except Exception:
                    data = ""
            data = data.strip()
            if not data:
                self.set_status("Clipboard is empty", ERR)
                return
            token = self._extract_token(data) or data
            try:
                self.token_inp.text = token
            except Exception:
                pass
            self.set_status(f"Pasted ({len(token)} chars)", GOLD)
            Clock.schedule_once(lambda dt: self._verify(), 0.3)
        except Exception as e:
            self.set_status(f"Paste err: {str(e)[:40]}", ERR)

    def _extract_token(self, text):
        try:
            if not text:
                return None
            m = _TOKEN_RE.search(text)
            if m:
                return m.group(0).strip()
            lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
            if not lines:
                return None
            cand = max(lines, key=len)
            if len(cand) >= 40 and " " not in cand:
                return cand
            for i, ln in enumerate(lines):
                if ln.lower().startswith("token:"):
                    rest = ln[len("token:"):].strip()
                    if rest:
                        return rest
                    if i + 1 < len(lines):
                        return lines[i + 1]
        except Exception:
            pass
        return None

    def _open_file_chooser(self):
        def _do_open(*a):
            try:
                paths = []
                for p in ("/sdcard/Download", "/sdcard/Documents", "/sdcard"):
                    try:
                        if _ORIG_ISDIR(p):
                            paths.append(p)
                    except Exception:
                        continue
                try:
                    paths.append(App.get_running_app().user_data_dir)
                except Exception:
                    pass
                start = paths[0] if paths else "."
                chooser = FileChooserListView(
                    path=start,
                    filters=["*.txt", "*.TXT", "*.lic", "*.license", "*.json"],
                    size_hint=(0.95, 0.85),
                )
                content = BoxLayout(orientation="vertical", padding=dp(8), spacing=dp(8))
                content.add_widget(chooser)
                btns = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
                cancel = GlassButton(text="CANCEL", size_hint_x=0.5, tint=ERR, font_size=dp(13), bold=True)
                okb = GlassButton(text="LOAD", size_hint_x=0.5, tint=OK, font_size=dp(13), bold=True)
                btns.add_widget(cancel)
                btns.add_widget(okb)
                content.add_widget(btns)

                popup = Popup(title="Select license .txt file", content=content,
                              size_hint=(0.95, 0.9), title_size=dp(14))
                self._popup = popup

                def _close(*a):
                    try: popup.dismiss()
                    except Exception: pass
                    self._popup = None

                def _load(*a):
                    try:
                        sel = chooser.selection
                        if not sel:
                            self.set_status("Select a .txt file", ERR)
                            return
                        path = sel[0]
                        popup.dismiss()
                        self._popup = None
                        self._load_file(path)
                    except Exception as e:
                        self.set_status(f"Load err: {str(e)[:40]}", ERR)

                cancel.bind(on_press=_close)
                okb.bind(on_press=_load)
                popup.open()
            except Exception as e:
                self.set_status(f"Chooser err: {str(e)[:40]}", ERR)

        try:
            from android.permissions import request_permissions, Permission
            perms = []
            for name in ("READ_EXTERNAL_STORAGE", "WRITE_EXTERNAL_STORAGE", "MANAGE_EXTERNAL_STORAGE"):
                p = getattr(Permission, name, None)
                if p:
                    perms.append(p)
            if perms:
                request_permissions(perms, lambda p, g: Clock.schedule_once(_do_open, 0.2))
            else:
                _do_open()
        except Exception:
            _do_open()

    def _load_file(self, path):
        try:
            content = ""
            try:
                with open(path, "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read()
            except Exception:
                with _ORIG_OPEN(path, "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read()
            token = self._extract_token(content)
            if not token:
                self.set_status("No token found in file", ERR)
                return
            m_hwid = re.search(r'HWID[:\s]+([0-9A-Fa-f]{6,})', content)
            m_exp = re.search(r'Expires[:\s]+(.+)', content)
            hw_msg = f" | HWID: {m_hwid.group(1).upper()}" if m_hwid else ""
            exp_msg = f" | {m_exp.group(1).strip()}" if m_exp else ""
            self.token_inp.text = token
            try:
                m_tier = re.search(r'Tier[:\s]+(\w+)', content)
                if m_tier:
                    t = m_tier.group(1).strip().capitalize()
                    if t in self._tier_buttons:
                        self.select_tier(t)
            except Exception:
                pass
            self.set_status(f"Loaded ({len(token)} chars){hw_msg}{exp_msg}"[:70], GOLD)
            Clock.schedule_once(lambda dt: self._verify(), 0.3)
        except Exception as e:
            self.set_status(f"Read err: {str(e)[:40]}", ERR)

    def _verify(self):
        now = time.time()
        last = getattr(self, "_last_verify_ts", 0.0)
        if now - last < 0.6:
            return
        self._last_verify_ts = now
        try:
            self.set_status("click received...", GOLD)
        except Exception:
            pass
        try:
            try:
                self.token_inp.focus = False
                try: Window.hide_keyboard()
                except Exception: pass
            except Exception: pass
            token = (self.token_inp.text or "").strip()
            tier = self.selected_tier or "Free"
            if not token:
                self.set_status("Enter token first", ERR)
                return
            self.set_status(f"Processing ({len(token)} chars)...", GOLD)
            self.set_busy(True)
            if not self.on_verify:
                self.set_status("No verify handler", ERR)
                self.set_busy(False)
                return
            self.on_verify(tier, token)
        except Exception as e:
            try:
                self.set_status(f"Click err: {str(e)[:50]}", ERR)
                self.set_busy(False)
            except Exception:
                pass
    def set_status(self, msg, color=DIM):
        try:
            self.status.text = msg; self.status.color = color
        except Exception: pass

    def _do_set_busy(self, busy):
        try:
            self.verify_btn.set_disabled(busy)
            self.verify_btn.opacity = 1 if not busy else 0.5
            for b in self._tier_buttons.values():
                b.set_disabled(busy)
                b.opacity = 1 if not busy else 0.5
            self.paste_btn.set_disabled(busy)
            self.paste_btn.opacity = 1 if not busy else 0.5
            self.load_btn.set_disabled(busy)
            self.load_btn.opacity = 1 if not busy else 0.5
        except Exception:
            pass

    def set_busy(self, busy):
        try:
            if self._busy_timer is not None:
                try: self._busy_timer.cancel()
                except Exception: pass
                self._busy_timer = None
            self._do_set_busy(busy)
            if busy:
                self._busy_timer = threading.Timer(8.0, lambda: Clock.schedule_once(lambda dt: self._do_set_busy(False), 0))
                self._busy_timer.daemon = True
                self._busy_timer.start()
        except Exception:
            pass

class AxiomUI(BoxLayout):
    def __init__(self, theme="dark", **kw):
        _apply_theme(theme)
        self._theme = theme
        super().__init__(orientation="vertical", padding=0, spacing=0, **kw)
        try:
            with self.canvas.before:
                self._bg_color = Color(*BG)
                self._bg = Rectangle(pos=self.pos, size=self.size)
            self.bind(pos=self._rd, size=self._rd)

            self._stdout = sys.stdout; self._stdin = sys.stdin
            self._bridge = _InputBridge()
            self._stdin_replaced = False
            self._run = threading.Event()
            self._hwid = None
            self._selected_tier = "Free"
            self._pending_token = ""
            self._license_gate_visible = True
            self._license_ok = False
            self._verifying = False
            self._verify_start = 0.0
            self._line_buf = ""
            self._menu_items = []
            self._console_visible = False
            self._auto_verified = False

            try:
                _install_signal_patch(); _install_mp_stub(); _install_path_shim()
            except Exception: pass

            self.license_layer = FloatLayout(size_hint_y=1)
            self.gate = LicenseGate(on_verify=self.verify_license,
                                    on_theme=self.toggle_theme,
                                    size_hint=(None, None),
                                    size=(dp(400), dp(640)),
                                    pos_hint={"center_x": 0.5, "center_y": 0.5})
            self.license_layer.add_widget(self.gate)
            self.add_widget(self.license_layer)

            self.app_layer = BoxLayout(orientation="vertical", padding=dp(12),
                                       spacing=dp(8), size_hint_y=None,
                                       height=0, opacity=0, disabled=True)
            self.add_widget(self.app_layer)
            self._build_app_layer()

            Clock.schedule_once(self._post_start, 0.3)
            Clock.schedule_interval(self._watchdog, 1.0)
        except Exception:
            self.out = TextInput(readonly=True, text="[!] UI init error:\n" + traceback.format_exc())
            self.add_widget(self.out)

    def _build_app_layer(self):
        hdr = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(78), spacing=dp(2))
        top = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(6))
        title = Label(text="[b]AXIOM[/b]  [color=#ffb060]v24.7[/color]", markup=True,
                      font_size=dp(22), color=ACCENT, halign="left", valign="middle")
        title.bind(size=lambda l, *a: setattr(l, "text_size", l.size))
        top.add_widget(title)
        self.theme_btn = GlassButton(text="THEME", size_hint_x=None, width=dp(58),
                                     font_size=dp(10), bold=True, tint=ACCENT2)
        self.theme_btn.bind(on_press=lambda x: self.toggle_theme())
        top.add_widget(self.theme_btn)
        self.lic = Label(text="License: ...", font_size=dp(12), color=DIM,
                         halign="right", valign="middle", size_hint_x=0.4)
        self.lic.bind(size=lambda l, *a: setattr(l, "text_size", l.size))
        top.add_widget(self.lic)
        hdr.add_widget(top)

        grp = Label(text="A.N.T.H GROUP  ·  ALL RIGHTS RECEIVED 2027",
                    font_size=dp(11), color=GOLD, halign="center",
                    valign="middle", size_hint_y=None, height=dp(20))
        grp.bind(size=lambda l, *a: setattr(l, "text_size", l.size))
        hdr.add_widget(grp)
        self.app_layer.add_widget(hdr)

        line_box = BoxLayout(size_hint_y=None, height=dp(2))
        with line_box.canvas.before:
            Color(*GOLD); self._accent = Rectangle(pos=line_box.pos, size=line_box.size)
        line_box.bind(pos=lambda l, *a: setattr(self._accent, "pos", l.pos),
                      size=lambda l, *a: setattr(self._accent, "size", l.size))
        self.app_layer.add_widget(line_box)

        self.notification = Label(text="", font_size=dp(12), color=GOLD,
                                  size_hint_y=None, height=0, opacity=0,
                                  halign="center", valign="middle")
        self.notification.bind(size=lambda l, *a: setattr(l, "text_size", l.size))
        self.app_layer.add_widget(self.notification)

        self.menu_scroll = ScrollView(size_hint_y=1, do_scroll_x=False, bar_width=dp(3))
        self.menu_grid = GridLayout(cols=2, spacing=dp(10), size_hint_y=None, padding=dp(4))
        self.menu_grid.bind(minimum_height=self.menu_grid.setter("height"))
        self.menu_scroll.add_widget(self.menu_grid)
        self.app_layer.add_widget(self.menu_scroll)

        self.console_card = Card(orientation="vertical", bg=CARD, padding=dp(8),
                                 spacing=dp(6), size_hint_y=None, height=0,
                                 opacity=0, disabled=True)
        try:
            self._console_card_refs = (self.console_card._c1, self.console_card._c2)
        except Exception:
            self._console_card_refs = None
        self.console_out = TextInput(readonly=True, background_color=(0, 0, 0, 0),
                                     foreground_color=CONSOLE_FG, cursor_color=ACCENT,
                                     font_size=dp(12), do_wrap=True)
        self.console_card.add_widget(self.console_out)

        input_row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(6))
        self.prompt_inp = TextInput(hint_text="input...", multiline=False,
                                    background_color=(0, 0, 0, 0),
                                    foreground_color=FG, cursor_color=ACCENT,
                                    hint_text_color=(DIM[0], DIM[1], DIM[2], 1),
                                    font_size=dp(13),
                                    input_type='text')
        self.prompt_inp.bind(on_text_validate=self._send_prompt)
        self.prompt_inp.bind(focus=self._on_prompt_focus)
        input_row.add_widget(self.prompt_inp)
        self.console_card.add_widget(input_row)
        self.app_layer.add_widget(self.console_card)

        nav = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(6))
        back_btn = GlassButton(text="BACK", font_size=dp(12), bold=True, size_hint_x=1, tint=ACCENT2)
        back_btn.bind(on_press=lambda x: self._nav_back())
        nav.add_widget(back_btn)
        home_btn = GlassButton(text="HOME", font_size=dp(12), bold=True, size_hint_x=1, tint=ACCENT2)
        home_btn.bind(on_press=lambda x: self._nav_home())
        nav.add_widget(home_btn)
        send_btn = GlassButton(text="SEND", font_size=dp(12), bold=True, size_hint_x=1,
                               tint=ACCENT, text_color=(0.05, 0.05, 0.05, 1))
        send_btn.bind(on_press=lambda x: self._send_prompt(self.prompt_inp))
        nav.add_widget(send_btn)
        self.app_layer.add_widget(nav)

        self.stop_btn = GlassButton(text="STOP", size_hint_y=None, height=dp(40),
                                    font_size=dp(14), bold=True, tint=ERR)
        self.stop_btn.bind(on_press=lambda x: self.stop())
        self.app_layer.add_widget(self.stop_btn)

    def _on_prompt_focus(self, inst, val):
        if val:
            try:
                Window.show_keyboard()
                Clock.schedule_once(lambda dt: Window.show_keyboard(), 0.1)
            except Exception:
                pass

    def _rd(self, *a):
        try: self._bg.pos = self.pos; self._bg.size = self.size
        except Exception: pass

    def toggle_theme(self):
        try:
            new_theme = "light" if self._theme == "dark" else "dark"
            _apply_theme(new_theme)
            self._theme = new_theme

            try:
                self._bg_color.rgba = BG
            except Exception:
                pass
            try:
                Window.clearcolor = BG
            except Exception:
                pass

            try: self.lic.color = DIM
            except Exception: pass
            try: self.notification.color = GOLD
            except Exception: pass
            try: self.console_out.foreground_color = CONSOLE_FG
            except Exception: pass
            try:
                self.prompt_inp.foreground_color = FG
                self.prompt_inp.hint_text_color = (DIM[0], DIM[1], DIM[2], 1)
            except Exception: pass

            if self._console_card_refs:
                try:
                    c1, c2 = self._console_card_refs
                    c1.rgba = CARD
                    c2.rgba = BORDER
                except Exception:
                    pass

            try:
                self.gate._bg_color.rgba = CARD
            except Exception:
                pass
            try:
                self.gate.token_inp.foreground_color = FG
                self.gate.token_inp.hint_text_color = (DIM[0], DIM[1], DIM[2], 1)
            except Exception:
                pass
            try:
                self.gate.status.color = DIM
            except Exception:
                pass

            def _recolor(widget):
                try:
                    if isinstance(widget, GlassButton):
                        widget._text_color = FG
                        widget._apply_visual()
                    elif isinstance(widget, Label):
                        if widget.markup and "AXIOM" not in widget.text:
                            widget.color = DIM
                    for ch in widget.children:
                        _recolor(ch)
                except Exception:
                    pass

            _recolor(self)

            try:
                app = App.get_running_app()
                if hasattr(app, "_save_theme"):
                    app._save_theme(new_theme)
            except Exception:
                pass
        except Exception:
            pass

    def _watchdog(self, dt):
        try:
            if self._verifying and self._verify_start > 0:
                elapsed = time.time() - self._verify_start
                if elapsed > 60 and not self._run.is_set():
                    self.gate.set_busy(False)
                    hw = (self._hwid or "?")[:8]
                    self.gate.set_status(f"Timeout. HWID {hw}", ERR)
                    self._verifying = False
                    self._verify_start = 0
        except Exception: pass

    def _post_start(self, dt):
        try:
            self._hwid = self._ensure_hwid()
            udir = self._udir()
            try: os.makedirs(udir, exist_ok=True)
            except Exception: pass
            os.environ["HOME"] = udir
            os.environ["AXIOM_HWID"] = self._hwid or ""
            os.environ["AXIOM_LIVE_DIR"] = udir
            try: _get_shim_live_dir()
            except Exception: pass
            self.gate.set_hwid(self._hwid)
        except Exception:
            self._hwid = "UNKNOWN"; self.gate.set_hwid("UNKNOWN")

        saved = self._load_saved_license()
        if saved and saved.get("token"):
            tier = saved.get("tier", "Free")
            token = saved.get("token", "")
            try:
                self.gate.select_tier(tier)
                self.gate.token_inp.text = token
            except Exception: pass
            self.gate.set_status("Checking saved license...", GOLD)
            self.gate.set_busy(True)
            self._selected_tier = tier
            self._pending_token = token
            self._verifying = True
            self._verify_start = time.time()
            self._auto_verified = True
            Clock.schedule_once(lambda dt: self._start_tier_thread(tier, token), 0.5)
        else:
            self._show_license_gate(f"Enter token for HWID {(self._hwid or '?')[:8]}", DIM)

    def _start_tier_thread(self, tier, token):
        try:
            fn = TIER_MAP.get(tier)
            if not fn: return
            threading.Thread(target=self._run_tier, args=(tier, fn, token), daemon=True).start()
        except Exception: pass

    def _udir(self):
        try: return App.get_running_app().user_data_dir
        except Exception: return "/sdcard/.axiom"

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
        except Exception: pass
        h = hashlib.md5((aid or str(random.random())).encode()).hexdigest()[:8].upper()
        try: open(p, "w").write(h)
        except Exception: pass
        return h

    def _license_path(self): return os.path.join(self._udir(), ".axiom_license.txt")
    def _save_license(self, tier, token):
        try:
            os.makedirs(self._udir(), exist_ok=True)
            open(self._license_path(), "w").write(json.dumps({"tier": tier, "token": token}))
        except Exception: pass
    def _load_saved_license(self):
        try:
            p = self._license_path()
            if os.path.exists(p):
                return json.loads(open(p).read())
        except Exception: pass
        return None
    def _clear_saved_license(self):
        try:
            p = self._license_path()
            if os.path.exists(p): os.remove(p)
        except Exception: pass

    def _show_license_gate(self, msg="", color=DIM):
        self._license_gate_visible = True
        self._license_ok = False
        self._verifying = False
        self._verify_start = 0.0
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
        self._hide_console()

    def _hide_license_gate(self):
        self._license_gate_visible = False
        self._license_ok = True
        self._verifying = False
        self._verify_start = 0.0
        self.license_layer.size_hint_y = None
        self.license_layer.height = 0
        self.license_layer.opacity = 0
        self.license_layer.disabled = True
        self.app_layer.size_hint_y = 1
        self.app_layer.height = 0
        self.app_layer.opacity = 1
        self.app_layer.disabled = False
        self.gate.set_busy(False)
        hw = (self._hwid or "?")[:8]
        self.lic.text = f"{self._selected_tier}  ·  {hw}"

    def verify_license(self, tier, token):
        try:
            token = (token or "").strip()
            if not token:
                self.gate.set_status("Enter license token", ERR)
                self.gate.set_busy(False)
                return
            try:
                if self._run.is_set():
                    for k in ("Q", "q", "0"):
                        try: self._bridge.feed(k)
                        except Exception: pass
                    self._run.clear()
            except Exception: pass
            try: self._bridge.clear()
            except Exception: pass
            self._selected_tier = tier
            self._pending_token = token
            self._license_ok = False
            self._verifying = True
            self._verify_start = time.time()
            self._auto_verified = False
            self.gate.set_status(f"Verifying {tier}...", GOLD)
            self.gate.set_busy(True)
            fn = TIER_MAP.get(tier)
            if not fn:
                self.gate.set_status("Unknown tier", ERR)
                self.gate.set_busy(False)
                self._verifying = False
                self._verify_start = 0
                return
            threading.Thread(target=self._run_tier, args=(tier, fn, token), daemon=True).start()
        except Exception as e:
            try:
                self.gate.set_status(f"Verify err: {str(e)[:50]}", ERR)
                self.gate.set_busy(False)
            except Exception: pass
            self._verifying = False
            self._verify_start = 0

    def _set_menu_buttons(self, enabled):
        for ch in self.menu_grid.children:
            if isinstance(ch, GlassButton):
                ch.set_disabled(not enabled)

    def _show_menu(self, items):
        try:
            self._hide_console()
            self.menu_grid.clear_widgets()
            for key, label in items:
                txt = (label or "").strip()
                if len(txt) > 34: txt = txt[:32] + "…"
                b = GlassButton(text=txt, font_size=dp(14), bold=True, size_hint_y=None,
                                height=dp(66), tint=ACCENT)
                b._text_color = FG
                b._apply_visual()
                b.bind(on_press=lambda x, k=key: self._on_menu_choice(k))
                self.menu_grid.add_widget(b)
            self.menu_scroll.size_hint_y = 1
            self.menu_scroll.opacity = 1
            self.menu_scroll.disabled = False
        except Exception: pass

    def _on_menu_choice(self, key):
        try:
            self._bridge.feed(str(key))
            self._set_menu_buttons(False)
            self._show_notification(f"Running {key}...")
            Clock.schedule_once(lambda dt: self._set_menu_buttons(True), 3)
        except Exception: pass

    def _nav_back(self):
        try:
            self._bridge.feed("0")
            Clock.schedule_once(lambda dt: self._bridge.feed("b"), 0.4)
            self._menu_items = []
            self._line_buf = ""
            self._show_notification("Back")
            self._set_menu_buttons(False)
            Clock.schedule_once(lambda dt: self._set_menu_buttons(True), 2)
        except Exception: pass

    def _nav_home(self):
        try:
            self._bridge.feed("Q")
            Clock.schedule_once(lambda dt: self._bridge.feed("0"), 0.4)
            self._menu_items = []
            self._line_buf = ""
            self._show_notification("Home")
            self._set_menu_buttons(False)
            Clock.schedule_once(lambda dt: self._set_menu_buttons(True), 2)
        except Exception: pass

    def _show_notification(self, text):
        try:
            self.notification.text = text
            self.notification.height = dp(24)
            self.notification.opacity = 1
            Clock.schedule_once(lambda dt: self._hide_notification(), 3)
        except Exception: pass

    def _hide_notification(self, *a):
        try:
            self.notification.height = 0
            self.notification.opacity = 0
        except Exception: pass

    def _show_console_line(self, line):
        try:
            if not self._console_visible:
                self._console_visible = True
                self.menu_scroll.size_hint_y = None; self.menu_scroll.height = 0
                self.menu_scroll.opacity = 0; self.menu_scroll.disabled = True
                self.console_card.size_hint_y = 1; self.console_card.height = 0
                self.console_card.opacity = 1; self.console_card.disabled = False
                self.console_out.text = ""
            cur = self.console_out.text
            if line.strip() == "" and cur.endswith("\n\n"): return
            self.console_out.text = cur + line + "\n"
            self.console_out.cursor = (0, len(self.console_out.text.splitlines()))
        except Exception: pass

    def _hide_console(self):
        try:
            self._console_visible = False
            self.console_card.size_hint_y = None; self.console_card.height = 0
            self.console_card.opacity = 0; self.console_card.disabled = True
            self.menu_scroll.size_hint_y = 1; self.menu_scroll.height = 0
            self.menu_scroll.opacity = 1; self.menu_scroll.disabled = False
        except Exception: pass

    def _send_prompt(self, *a):
        try:
            if not self._stdin_replaced: return
            txt = self.prompt_inp.text
            self._bridge.feed(txt); self.prompt_inp.text = ""
            self.console_out.text += f"\n[>] {txt}\n"
        except Exception: pass

    def _app(self, txt):
        try: Clock.schedule_once(lambda dt: self._app_ui(txt), 0)
        except Exception: pass

    def _app_ui(self, txt):
        try:
            clean = _ANSI_RE.sub("", txt)
            if not clean: return
            low = clean.lower()

            if any(k in low for k in ("invalid license", "verify error",
                                      "invalid license signature", "signature mismatch",
                                      "license invalid", "license rejected",
                                      "license verification failed")):
                self._clear_saved_license()
                hw = (self._hwid or "?")[:8]
                self._show_license_gate(f"Invalid token for HWID {hw}", ERR)
                return

            if "[+] license:" in low:
                self._license_ok = True
                self._verifying = False
                self._verify_start = 0
                try:
                    if self._pending_token:
                        self._save_license(self._selected_tier, self._pending_token)
                except Exception:
                    pass

            self._line_buf += clean
            lines = self._line_buf.split("\n")
            self._line_buf = lines.pop() if lines else ""
            for raw in lines:
                self._process_line(raw)
        except Exception: pass

    def _match_menu(self, s):
        for rx in _MENU_PATTERNS:
            m = rx.match(s)
            if m:
                return m.group(1), m.group(2)
        return None

    def _process_line(self, raw):
        s = raw.strip()
        if not s:
            return

        if s.startswith("Enter License Token") or s.startswith("HWID:") or \
           s.startswith("[+] License:"):
            if "[+] License:" in s:
                self._license_ok = True
                self._verifying = False
                self._verify_start = 0
                try:
                    if self._pending_token:
                        self._save_license(self._selected_tier, self._pending_token)
                except Exception:
                    pass
            return

        if s.startswith("[!] License"):
            self._clear_saved_license()
            self.gate.set_busy(False)
            self.gate.set_status(s[:70], ERR)
            self._verifying = False
            self._verify_start = 0
            return

        if self._license_gate_visible and self._verifying:
            lw = s.lower()
            if any(k in lw for k in ("invalid", "error", "signature", "rejected",
                                     "denied", "failed", "missing", "no module")):
                self.gate.set_busy(False)
                self.gate.set_status(f"Failed: {s[:60]}", ERR)
                self._verifying = False
                self._verify_start = 0
                return

        if _NET_LINE_RE.match(s):
            if self._license_gate_visible:
                self.gate.set_status(s[:70], GOLD)
            else:
                self._show_console_line(raw)
            return

        inline_matches = list(_INLINE_MENU_RE.finditer(s))
        if len(inline_matches) >= 2:
            added_any = False
            for m in inline_matches:
                key = m.group(1)
                if not _valid_menu_key(key):
                    continue
                label = _NET_RE.sub("", m.group(2)).strip()
                lw = label.lower()
                if "hwid" in lw or "license" in lw:
                    continue
                self._menu_items.append((key, label))
                added_any = True
            if added_any and len(self._menu_items) >= 2:
                self._finalize_menu(list(self._menu_items))
                self._menu_items = []
            return

        mt = self._match_menu(s)
        if mt:
            key, label = mt
            if not _valid_menu_key(key):
                if self._license_gate_visible:
                    self.gate.set_status(s[:70], GOLD)
                else:
                    self._show_console_line(raw)
                return
            label = _NET_RE.sub("", label).strip()
            lw = label.lower()
            if "hwid" in lw or "license" in lw:
                if key in ("0", "Q", "q"):
                    self._menu_items.append((key, "Back"))
                    if len(self._menu_items) >= 2:
                        self._finalize_menu(list(self._menu_items))
                        self._menu_items = []
                return
            if any(k == key for k, _ in self._menu_items):
                if len(self._menu_items) >= 2:
                    self._finalize_menu(list(self._menu_items))
                    self._menu_items = []
            self._menu_items.append((key, label))
            if key in ("0", "Q", "q") or "back" in lw or "quit" in lw:
                if len(self._menu_items) >= 2:
                    self._finalize_menu(list(self._menu_items))
                    self._menu_items = []
            return

        if re.match(r'^[=\-_*~#\s]+$', s):
            return

        if _CHOICE_RE.match(s) or s.startswith("Choice:"):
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

        if self._license_gate_visible:
            self.gate.set_status(s[:70], GOLD)
        else:
            self._show_console_line(raw)

    def _finalize_menu(self, items):
        if self._license_gate_visible:
            self._hide_license_gate()
        self._show_menu(items)

    def _on_tier_end(self):
        try:
            if self._license_gate_visible:
                self.gate.set_busy(False)
                if self._verifying:
                    self._verifying = False
                    self._verify_start = 0
                    if not self._license_ok:
                        self.gate.set_status("Verification failed", ERR)
        except Exception: pass

    def _run_tier(self, tier, fn, token=None):
        _orig_expanduser = os.path.expanduser; _orig_home = os.environ.get("HOME")
        try:
            self._run.set()
            try:
                _install_signal_patch(); _install_mp_stub(); _install_path_shim()
            except Exception: pass
            udir = self._udir()
            try: os.makedirs(udir, exist_ok=True)
            except Exception: pass
            os.environ["HOME"] = udir
            os.environ["AXIOM_LIVE_DIR"] = udir
            if self._hwid: os.environ["AXIOM_HWID"] = self._hwid
            try:
                _get_shim_live_dir()
            except Exception: pass

            def _expanduser(p):
                if p == "~": return udir
                if isinstance(p, str) and p.startswith("~/"): return os.path.join(udir, p[2:])
                return _orig_expanduser(p)
            os.path.expanduser = _expanduser

            self._stdout = sys.stdout; sys.stdout = _Stream(self._app)
            self._stdin = sys.stdin; sys.stdin = self._bridge; self._stdin_replaced = True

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
                            self.gate.set_status(f"Import failed: {imp_err}"[:70], ERR)
                            self._verifying = False; self._verify_start = 0
                        else:
                            self._show_console_line(f"[!] import failed: {imp_err}")
                        return

                ran = False
                for e in ("main", "run", "start"):
                    f = getattr(mod, e, None)
                    if callable(f): f(); ran = True; break
            except SystemExit:
                if self._license_gate_visible:
                    self._verifying = False
                    self._verify_start = 0
                    if not self._menu_items:
                        if self._license_ok:
                            self.gate.set_status("Init failed", ERR)
                        else:
                            hw = (self._hwid or "?")[:8]
                            self.gate.set_status(f"Rejected. HWID {hw}", ERR)
            except Exception:
                if self._license_gate_visible:
                    self._verifying = False
                    self._verify_start = 0
                    hw = (self._hwid or "?")[:8]
                    self.gate.set_status(f"Error. HWID {hw}", ERR)
                else:
                    self._show_console_line("[!] Exception:\n" + traceback.format_exc())
            finally:
                sys.stdout = self._stdout; sys.stdin = self._stdin
                self._stdin_replaced = False
        except Exception: pass
        finally:
            try:
                os.path.expanduser = _orig_expanduser
                if _orig_home is None: os.environ.pop("HOME", None)
                else: os.environ["HOME"] = _orig_home
            except Exception: pass
            self._run.clear()
            try:
                Clock.schedule_once(lambda dt: self._on_tier_end(), 0)
            except Exception: pass

    def stop(self):
        try:
            if self._console_visible:
                self.console_out.text += "\n[!] STOP requested\n"
            else:
                self._show_notification("STOP")
        except Exception: pass

class AxiomApp(App):
    def on_start(self):
        try:
            Window.softinput_mode = 'pan'
        except Exception:
            pass

    def build(self):
        try:
            Window.clearcolor = BG
            self.title = "Axiom wallet monster"
            self._container = BoxLayout(orientation="vertical")
            theme = self._load_theme()
            self._container.add_widget(AxiomUI(theme=theme))
            return self._container
        except Exception:
            lbl = Label(text="FATAL:\n" + traceback.format_exc(), halign="left",
                        valign="middle", font_size=dp(11))
            lbl.bind(size=lambda l, *a: setattr(l, "text_size", l.size))
            return lbl

    def _theme_path(self):
        try: return os.path.join(self.user_data_dir, ".axiom_theme")
        except Exception: return "/sdcard/.axiom/.axiom_theme"

    def _load_theme(self):
        try:
            p = self._theme_path()
            if os.path.exists(p):
                t = open(p).read().strip()
                if t in THEMES: return t
        except Exception: pass
        return "dark"

    def _save_theme(self, theme):
        try:
            os.makedirs(self.user_data_dir, exist_ok=True)
            open(self._theme_path(), "w").write(theme)
        except Exception: pass

if __name__ == "__main__":
    AxiomApp().run()
