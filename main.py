# main.py - AXIOM v24.7 Android Launcher
# fixes: signal.signal patch for non-main thread, full mp stub, stable HWID, UI
import os, sys, io, json, threading, hashlib, random, traceback, types, signal
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.graphics import Color, Rectangle, RoundedRectangle, Line

# ---------------- palette ----------------
BG      = (0.035, 0.040, 0.055, 1)
CARD    = (0.075, 0.085, 0.110, 1)
CARD2   = (0.095, 0.105, 0.135, 1)
FG      = (0.93, 0.94, 0.97, 1)
DIM     = (0.55, 0.58, 0.64, 1)
ACCENT  = (1.00, 0.48, 0.12, 1)
ACCENT2 = (1.00, 0.68, 0.28, 1)
OK      = (0.30, 0.85, 0.45, 1)
ERR     = (0.95, 0.35, 0.35, 1)
BORDER  = (0.16, 0.18, 0.24, 1)

TIER_MAP = {
    "Free":     "Axiom_Free_Generic_slim.py",
    "Beginner": "Axiom_Beginner_Generic_slim.py",
    "Advanced": "Axiom_Advanced_Generic_slim.py",
    "Monster":  "Axiom_Monster_Generic_slim.py",
    "Ultimate": "Axiom_Ultimate_Generic_slim.py",
    "Custom":   "Axiom_Custom_Generic_slim.py",
}

# ---------------- android signal fix ----------------
_MAIN_THREAD_IDENT = threading.main_thread().ident

def _install_signal_patch():
    """signal.signal() only works on the main thread. Make it a silent no-op elsewhere."""
    _orig_signal = signal.signal
    _orig_alarm = getattr(signal, "alarm", None)
    _orig_setitimer = getattr(signal, "setitimer", None)
    _orig_siginterrupt = getattr(signal, "siginterrupt", None)

    def _safe_signal(signum, handler):
        if threading.get_ident() != _MAIN_THREAD_IDENT:
            return signal.SIG_DFL
        try:
            return _orig_signal(signum, handler)
        except Exception:
            return signal.SIG_DFL

    def _safe_alarm(seconds):
        if threading.get_ident() != _MAIN_THREAD_IDENT:
            return 0
        try:
            return _orig_alarm(seconds)
        except Exception:
            return 0

    def _safe_setitimer(which, seconds, interval=0.0):
        if threading.get_ident() != _MAIN_THREAD_IDENT:
            return (0.0, 0.0)
        try:
            return _orig_setitimer(which, seconds, interval)
        except Exception:
            return (0.0, 0.0)

    def _safe_siginterrupt(signum, flag):
        if threading.get_ident() != _MAIN_THREAD_IDENT:
            return None
        try:
            return _orig_siginterrupt(signum, flag)
        except Exception:
            return None

    signal.signal = _safe_signal
    if _orig_alarm is not None:
        signal.alarm = _safe_alarm
    if _orig_setitimer is not None:
        signal.setitimer = _safe_setitimer
    if _orig_siginterrupt is not None:
        signal.siginterrupt = _safe_siginterrupt


# ---------------- android multiprocessing fix ----------------
def _install_mp_stub():
    """Android has no working sem_open. Replace multiprocessing primitives with threading equivalents."""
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
            if self._target:
                self._target(*self._args, **self._kwargs)
        def terminate(self):
            pass
        @property
        def pid(self):
            return self.ident

    class _SharedValue:
        def __init__(self, value=0):
            self.value = value
        def get_lock(self):
            return threading.Lock()
        def get_obj(self):
            return self

    class _SharedArray(list):
        def __init__(self, size_or_initializer):
            if isinstance(size_or_initializer, int):
                super().__init__([0] * size_or_initializer)
            else:
                super().__init__(size_or_initializer)
        def get_lock(self):
            return threading.Lock()
        def get_obj(self):
            return self

    try:
        import multiprocessing as mp
        mp.synchronize = fake_sync
        mp.Lock = threading.Lock
        mp.RLock = threading.RLock
        mp.Semaphore = threading.Semaphore
        mp.BoundedSemaphore = threading.BoundedSemaphore
        mp.Event = threading.Event
        mp.Condition = threading.Condition
        if hasattr(fake_sync, "Barrier"):
            mp.Barrier = fake_sync.Barrier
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
                if callback:
                    callback(r)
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


# ---------------- custom widgets ----------------
class Card(BoxLayout):
    def __init__(self, bg=CARD, border=True, radius=dp(14), **kw):
        super().__init__(**kw)
        self._bg_color = bg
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


class TierButton(Button):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.background_normal = ""
        self.background_color = (0, 0, 0, 0)
        self.color = FG
        with self.canvas.before:
            self._c = Color(*CARD2)
            self._r = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(10)])
        self.bind(pos=self._sync, size=self._sync, state=self._on_state)

    def _sync(self, *a):
        self._r.pos = self.pos
        self._r.size = self.size

    def _on_state(self, *a):
        if self.state == "down":
            self._c.rgba = ACCENT[:3] + (0.85,)
            self.color = (0.06, 0.06, 0.06, 1)
        else:
            self._c.rgba = CARD2
            self.color = FG


# ---------------- main UI ----------------
class AxiomUI(BoxLayout):
    def __init__(self, **kw):
        super().__init__(orientation="vertical", padding=dp(12), spacing=dp(10), **kw)
        try:
            with self.canvas.before:
                Color(*BG)
                self._bg = Rectangle(pos=self.pos, size=self.size)
            self.bind(pos=self._rd, size=self._rd)

            # -------- header --------
            header = BoxLayout(size_hint_y=None, height=dp(56), spacing=dp(8))
            title = Label(
                text="[b]AXIOM[/b]  [color=#ffb060]v24.7[/color]",
                markup=True, font_size=dp(22), color=ACCENT,
                halign="left", valign="middle"
            )
            title.bind(size=lambda l, *a: setattr(l, "text_size", l.size))
            header.add_widget(title)

            self.lic = Label(text="License: ...", font_size=dp(12),
                             color=DIM, halign="right", valign="middle", size_hint_x=0.55)
            self.lic.bind(size=lambda l, *a: setattr(l, "text_size", l.size))
            header.add_widget(self.lic)
            self.add_widget(header)

            # accent line
            line_box = BoxLayout(size_hint_y=None, height=dp(2))
            with line_box.canvas.before:
                Color(*ACCENT)
                self._accent = Rectangle(pos=line_box.pos, size=line_box.size)
            line_box.bind(pos=lambda l, *a: setattr(self._accent, "pos", l.pos),
                          size=lambda l, *a: setattr(self._accent, "size", l.size))
            self.add_widget(line_box)

            # -------- tiers --------
            tiers = GridLayout(cols=3, spacing=dp(8), size_hint_y=None)
            tiers.bind(minimum_height=tiers.setter("height"))
            for n in ["Free", "Beginner", "Advanced", "Monster", "Ultimate", "Custom"]:
                b = TierButton(text=n, font_size=dp(14), bold=True, size_hint_y=None, height=dp(50))
                b.bind(on_press=lambda x, name=n: self.launch(name))
                tiers.add_widget(b)
            self.add_widget(tiers)

            # -------- input --------
            input_card = Card(orientation="horizontal", bg=CARD, padding=dp(6),
                              spacing=dp(6), size_hint_y=None, height=dp(52))
            self.inp = TextInput(
                hint_text="input for script...", multiline=False,
                background_color=(0, 0, 0, 0), foreground_color=FG,
                cursor_color=ACCENT, hint_text_color=(0.45, 0.48, 0.55, 1),
                font_size=dp(14)
            )
            self.inp.bind(on_text_validate=self._send)
            input_card.add_widget(self.inp)

            send_btn = Button(text="SEND", size_hint_x=None, width=dp(78),
                              background_normal="", background_color=ACCENT,
                              color=(0.05, 0.05, 0.05, 1), font_size=dp(13), bold=True)
            send_btn.bind(on_press=lambda x: self._send(self.inp))
            input_card.add_widget(send_btn)
            self.add_widget(input_card)

            # -------- output --------
            out_card = Card(orientation="vertical", bg=CARD, padding=dp(8),
                            spacing=dp(4))
            self.out = TextInput(
                readonly=True,
                background_color=(0, 0, 0, 0),
                foreground_color=(0.88, 0.93, 0.98, 1),
                cursor_color=ACCENT,
                font_size=dp(12),
                do_wrap=True
            )
            out_card.add_widget(self.out)
            self.add_widget(out_card)

            # -------- stop --------
            stop_btn = Button(text="STOP", size_hint_y=None, height=dp(46),
                              background_normal="", background_color=(0.32, 0.10, 0.10, 1),
                              color=FG, font_size=dp(14), bold=True)
            stop_btn.bind(on_press=lambda x: self.stop())
            self.add_widget(stop_btn)

            # -------- runtime state --------
            self._stdout = sys.stdout
            self._stdin = sys.stdin
            self._bridge = _InputBridge()
            self._stdin_replaced = False
            self._run = threading.Event()
            self._hwid = None

            # نصب پچ‌ها قبل از هر import احتمالی slim
            try:
                _install_signal_patch()
                _install_mp_stub()
            except Exception:
                pass

            Clock.schedule_once(self._post_start, 0.3)
            Clock.schedule_interval(lambda dt: self._check_lic(), 5)

        except Exception:
            self.out = TextInput(readonly=True, text="[!] UI init error:\n" + traceback.format_exc())
            self.add_widget(self.out)

    def _rd(self, *a):
        try:
            self._bg.pos = self.pos
            self._bg.size = self.size
        except Exception:
            pass

    # ---------------- app lifecycle ----------------
    def _post_start(self, dt):
        try:
            self._hwid = self._ensure_hwid()
            udir = self._udir()
            try:
                os.makedirs(udir, exist_ok=True)
            except Exception:
                pass
            os.environ["HOME"] = udir
            os.environ["AXIOM_HWID"] = self._hwid or ""
        except Exception:
            self._hwid = "UNKNOWN"
        try:
            self._check_lic()
        except Exception:
            self.lic.text = "License: err"
            self.lic.color = ERR

    def _udir(self):
        try:
            return App.get_running_app().user_data_dir
        except Exception:
            return "/sdcard/.axiom"

    def _ensure_hwid(self):
        udir = self._udir()
        try:
            os.makedirs(udir, exist_ok=True)
        except Exception:
            pass
        p = os.path.join(udir, ".axiom_hwid")
        if os.path.exists(p):
            try:
                v = open(p).read().strip().upper()
                if v:
                    return v
            except Exception:
                pass
        aid = None
        try:
            from jnius import autoclass
            S = autoclass("android.provider.Settings$Secure")
            act = autoclass("org.kivy.android.PythonActivity").mActivity
            aid = S.getString(act.getContentResolver(), S.ANDROID_ID)
        except Exception:
            pass
        h = hashlib.md5((aid or str(random.random())).encode()).hexdigest()[:8].upper()
        try:
            open(p, "w").write(h)
        except Exception:
            pass
        return h

    # ---------------- license ----------------
    def _find_lic(self):
        for d in (self._udir(), "/sdcard/live/", "/sdcard/"):
            if not d or not os.path.isdir(d):
                continue
            try:
                for fn in os.listdir(d):
                    if fn.startswith("license_") and fn.endswith(".txt"):
                        return os.path.join(d, fn)
                lp = os.path.join(d, ".axiom_license.json")
                if os.path.exists(lp):
                    return lp
            except Exception:
                continue
        return None

    def _check_lic(self):
        try:
            lp = self._find_lic()
            if not lp:
                self.lic.text = "License: none"
                self.lic.color = DIM
                return
            raw = open(lp, "rb").read()
            try:
                data = json.loads(raw.decode("utf-8"))
            except Exception:
                data = {"tier": "raw", "hwid": "?"}
            tier = data.get("tier", "?")
            hwid = str(data.get("hwid", "?"))
            self.lic.text = f"{tier}  ·  {hwid[:8]}"
            self.lic.color = OK if (self._hwid and hwid.upper() == self._hwid) else ERR
        except Exception:
            self.lic.text = "License: error"
            self.lic.color = ERR

    # ---------------- ui logging ----------------
    def _send(self, *a):
        try:
            if not self._stdin_replaced:
                self._app("[!] no running script\n")
                return
            self._bridge.feed(self.inp.text)
            self.inp.text = ""
        except Exception:
            self._app("[!] send error\n")

    def _app(self, txt):
        try:
            Clock.schedule_once(lambda dt: self._app_ui(txt), 0)
        except Exception:
            pass

    def _app_ui(self, txt):
        try:
            cur = self.out.text + txt
            if len(cur) > 200000:
                cur = cur[-180000:]
            self.out.text = cur
            self.out.cursor = (0, len(cur.splitlines()))
        except Exception:
            pass

    # ---------------- tier execution ----------------
    def launch(self, tier):
        try:
            if self._run.is_set():
                self._app(f"[!] {tier} already running. STOP first.\n")
                return
            fn = TIER_MAP.get(tier)
            if not fn:
                self._app(f"[!] unknown tier {tier}\n")
                return
            threading.Thread(target=self._run_tier, args=(tier, fn), daemon=True).start()
        except Exception:
            self._app("[!] launch error:\n" + traceback.format_exc())

    def _run_tier(self, tier, fn):
        _orig_expanduser = os.path.expanduser
        _orig_home = os.environ.get("HOME")
        try:
            self._run.set()
            self._app(f"\n===== {tier} ({fn}) =====\n")

            # اعمال مجدد پچ‌ها قبل از import slim
            try:
                _install_signal_patch()
                _install_mp_stub()
            except Exception:
                pass

            udir = self._udir()
            try:
                os.makedirs(udir, exist_ok=True)
            except Exception:
                pass
            os.environ["HOME"] = udir
            if self._hwid:
                os.environ["AXIOM_HWID"] = self._hwid

            def _expanduser(p):
                if p == "~":
                    return udir
                if isinstance(p, str) and p.startswith("~/"):
                    return os.path.join(udir, p[2:])
                return _orig_expanduser(p)
            os.path.expanduser = _expanduser

            self._stdout = sys.stdout
            sys.stdout = _Stream(self._app)
            self._stdin = sys.stdin
            sys.stdin = self._bridge
            self._stdin_replaced = True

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
                        self._app(f"[!] import failed: {imp_err}\n")
                        self._app(f"[!] tried module '{modname}' and file '{path}'\n")
                        try:
                            here = os.path.dirname(os.path.abspath(__file__))
                            self._app(f"[*] dir listing ({here}):\n")
                            for f in sorted(os.listdir(here)):
                                self._app(f"    {f}\n")
                        except Exception as le:
                            self._app(f"[!] listdir failed: {le}\n")
                        return

                ran = False
                for e in ("main", "run", "start"):
                    f = getattr(mod, e, None)
                    if callable(f):
                        f()
                        ran = True
                        break
                if not ran:
                    self._app("[*] module loaded (no main/run/start entrypoint)\n")
            except SystemExit as e:
                self._app(f"[*] SystemExit: {e}\n")
            except Exception:
                self._app("[!] Exception:\n" + traceback.format_exc())
            finally:
                sys.stdout = self._stdout
                sys.stdin = self._stdin
                self._stdin_replaced = False
                self._app(f"===== {tier} finished =====\n")
        except Exception:
            self._app("[!] runner fatal:\n" + traceback.format_exc())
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
            self._app("[!] STOP requested\n" if self._run.is_set() else "[*] nothing to stop\n")
        except Exception:
            pass


class AxiomApp(App):
    def build(self):
        try:
            Window.clearcolor = BG
            self.title = "AXIOM"
            return AxiomUI()
        except Exception:
            lbl = Label(text="FATAL:\n" + traceback.format_exc(),
                        halign="left", valign="middle", font_size=dp(11))
            lbl.bind(size=lambda l, *a: setattr(l, "text_size", l.size))
            return lbl


if __name__ == "__main__":
    AxiomApp().run()
