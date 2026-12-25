# main.py - AXIOM v24.7 Android Launcher (stable HWID + crash-safe)
import os, sys, io, json, threading, hashlib, random, traceback
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.graphics import Color, Rectangle

BG=(0.06,0.07,0.09,1); FG=(0.92,0.92,0.95,1); ACCENT=(0.95,0.55,0.15,1)
DIM=(0.55,0.58,0.62,1); ERR=(0.95,0.35,0.35,1); OK=(0.35,0.85,0.45,1)

TIER_MAP={
    "Free":"Axiom_Free_Generic_slim.py",
    "Beginner":"Axiom_Beginner_Generic_slim.py",
    "Advanced":"Axiom_Advanced_Generic_slim.py",
    "Monster":"Axiom_Monster_Generic_slim.py",
    "Ultimate":"Axiom_Ultimate_Generic_slim.py",
    "Custom":"Axiom_Custom_Generic_slim.py",
}

class _Stream(io.TextIOBase):
    def __init__(self, cb): self._cb=cb
    def write(self, s):
        if s: self._cb(s)
        return len(s)
    def flush(self): pass

class _InputBridge(io.TextIOBase):
    def __init__(self):
        self._q=[]; self._ev=threading.Event(); self._active=False
    def readline(self,*a):
        self._active=True; self._ev.wait(); self._ev.clear(); self._active=False
        return (self._q.pop(0) if self._q else "")+"\n"
    def feed(self,l): self._q.append(l); self._ev.set()
    def is_active(self): return self._active

class AxiomUI(BoxLayout):
    def __init__(self, **kw):
        super().__init__(orientation="vertical", padding=dp(12), spacing=dp(8), **kw)
        try:
            with self.canvas.before:
                Color(*BG); self._bg=Rectangle(pos=self.pos, size=self.size)
            self.bind(pos=self._rd, size=self._rd)

            header=BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(8))
            t=Label(text="[b]AXIOM[/b] v24.7", markup=True, font_size=dp(20),
                    color=ACCENT, halign="left", valign="middle")
            t.bind(size=lambda l,*a:setattr(l,"text_size",l.size))
            header.add_widget(t)
            self.lic=Label(text="License: ...", font_size=dp(12), color=DIM,
                           halign="right", valign="middle", size_hint_x=0.5)
            self.lic.bind(size=lambda l,*a:setattr(l,"text_size",l.size))
            header.add_widget(self.lic)
            self.add_widget(header)

            tiers=GridLayout(cols=3, spacing=dp(6), size_hint_y=None)
            tiers.bind(minimum_height=tiers.setter("height"))
            for n in ["Free","Beginner","Advanced","Monster","Ultimate","Custom"]:
                b=Button(text=n, size_hint_y=None, height=dp(46),
                         background_color=(0.14,0.15,0.19,1), color=FG,
                         font_size=dp(14), bold=True)
                b.bind(on_press=lambda x,name=n:self.launch(name))
                tiers.add_widget(b)
            self.add_widget(tiers)

            row=BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(6))
            self.inp=TextInput(hint_text="input for script",
                               multiline=False, background_color=(0.11,0.12,0.15,1),
                               foreground_color=FG, cursor_color=ACCENT,
                               font_size=dp(13))
            self.inp.bind(on_text_validate=self._send)
            row.add_widget(self.inp)
            sb=Button(text="Send", size_hint_x=None, width=dp(70),
                      background_color=(0.14,0.15,0.19,1), color=FG, font_size=dp(13))
            sb.bind(on_press=lambda x:self._send(self.inp))
            row.add_widget(sb)
            self.add_widget(row)

            self.out=TextInput(readonly=True,
                               background_color=(0.04,0.05,0.06,1),
                               foreground_color=(0.88,0.92,0.96,1),
                               font_size=dp(12))
            self.add_widget(self.out)

            st=Button(text="STOP", size_hint_y=None, height=dp(40),
                      background_color=(0.35,0.1,0.1,1), color=FG,
                      font_size=dp(14), bold=True)
            st.bind(on_press=lambda x:self.stop())
            self.add_widget(st)

            self._stdout=sys.stdout; self._stdin=sys.stdin
            self._bridge=_InputBridge(); self._stdin_replaced=False
            self._run=threading.Event()
            self._hwid=None

            Clock.schedule_once(self._post_start, 0.3)
            Clock.schedule_interval(lambda dt:self._check_lic(), 5)
        except Exception:
            self.out.text = "[!] UI init error:\n" + traceback.format_exc()

    def _rd(self,*a):
        try:
            self._bg.pos=self.pos; self._bg.size=self.size
        except Exception:
            pass

    def _post_start(self, dt):
        try:
            self._hwid = self._ensure_hwid()
            # HOME را از همان ابتدا به مسیر دائمی اپ ست می‌کنیم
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
        p=os.path.join(udir,".axiom_hwid")
        if os.path.exists(p):
            try:
                v = open(p).read().strip().upper()
                if v:
                    return v
            except Exception:
                pass
        aid=None
        try:
            from jnius import autoclass
            S=autoclass("android.provider.Settings$Secure")
            act=autoclass("org.kivy.android.PythonActivity").mActivity
            aid=S.getString(act.getContentResolver(),S.ANDROID_ID)
        except Exception:
            pass
        h=hashlib.md5((aid or str(random.random())).encode()).hexdigest()[:8].upper()
        try:
            open(p,"w").write(h)
        except Exception:
            pass
        return h

    def _find_lic(self):
        for d in (self._udir(), "/sdcard/live/", "/sdcard/"):
            if not d or not os.path.isdir(d):
                continue
            try:
                for fn in os.listdir(d):
                    if fn.startswith("license_") and fn.endswith(".txt"):
                        return os.path.join(d, fn)
                lp=os.path.join(d, ".axiom_license.json")
                if os.path.exists(lp):
                    return lp
            except Exception:
                continue
        return None

    def _check_lic(self):
        try:
            lp=self._find_lic()
            if not lp:
                self.lic.text="License: none"; self.lic.color=DIM; return
            raw=open(lp,"rb").read()
            try:
                data=json.loads(raw.decode("utf-8"))
            except Exception:
                data={"tier":"raw","hwid":"?"}
            tier = data.get("tier","?")
            hwid = str(data.get("hwid","?"))
            self.lic.text = f"{tier} ({hwid[:8]})"
            if self._hwid and hwid.upper() == self._hwid:
                self.lic.color = OK
            else:
                self.lic.color = ERR
        except Exception:
            self.lic.text="License: error"; self.lic.color=ERR

    def _send(self,*a):
        try:
            if not self._stdin_replaced:
                self._app("[!] no running script\n"); return
            self._bridge.feed(self.inp.text); self.inp.text=""
        except Exception:
            self._app("[!] send error\n")

    def _app(self,txt):
        try:
            Clock.schedule_once(lambda dt:self._app_ui(txt),0)
        except Exception:
            pass

    def _app_ui(self,txt):
        try:
            cur=self.out.text+txt
            if len(cur)>200000: cur=cur[-180000:]
            self.out.text=cur
            self.out.cursor=(0,len(cur.splitlines()))
        except Exception:
            pass

    def launch(self,tier):
        try:
            if self._run.is_set():
                self._app(f"[!] {tier} already running. STOP first.\n"); return
            fn=TIER_MAP.get(tier)
            if not fn:
                self._app(f"[!] unknown tier {tier}\n"); return
            threading.Thread(target=self._run_tier,args=(tier,fn),daemon=True).start()
        except Exception:
            self._app("[!] launch error:\n"+traceback.format_exc())

    def _run_tier(self,tier,fn):
        _orig_expanduser = os.path.expanduser
        _orig_home = os.environ.get("HOME")
        try:
            self._run.set()
            self._app(f"\n===== {tier} ({fn}) =====\n")

            # --- مهم: هدایت ~ به مسیر دائمی اپ تا HWID و لایسنس ثابت بمونن ---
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

            self._stdout=sys.stdout; sys.stdout=_Stream(self._app)
            self._stdin=sys.stdin; sys.stdin=self._bridge; self._stdin_replaced=True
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

                ran=False
                for e in ("main","run","start"):
                    f=getattr(mod,e,None)
                    if callable(f):
                        f(); ran=True; break
                if not ran:
                    self._app("[*] module loaded (no main/run/start entrypoint)\n")
            except SystemExit as e:
                self._app(f"[*] SystemExit: {e}\n")
            except Exception:
                self._app("[!] Exception:\n"+traceback.format_exc())
            finally:
                sys.stdout=self._stdout; sys.stdin=self._stdin
                self._stdin_replaced=False
                self._app(f"===== {tier} finished =====\n")
        except Exception:
            self._app("[!] runner fatal:\n"+traceback.format_exc())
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
            Window.clearcolor=BG
            self.title="AXIOM"
            return AxiomUI()
        except Exception:
            from kivy.uix.label import Label
            lbl = Label(text="FATAL:\n"+traceback.format_exc(), halign="left", valign="middle", font_size=dp(11))
            lbl.bind(size=lambda l,*a: setattr(l,"text_size",l.size))
            return lbl

if __name__=="__main__":
    AxiomApp().run()
