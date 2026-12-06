"""L2M - LREC to MP4 (WebView2 desktop UI).

A thin, frameless pywebview shell around ``l2m_engine``. All of the Arabic /
bidi text rendering is handled by the WebView2 (Chromium) engine, so mixed
Arabic/Latin/number strings lay out correctly. The app is fully offline; the
only network call is the optional support link opened from the Support button.
"""

from __future__ import annotations

import ctypes
import json
import os
import queue
import sys
import threading
import time
import webbrowser
from pathlib import Path

import webview

import l2m_engine as engine

GITHUB_URL = "https://github.com/qusielh/lrec-to-mp4-converter"
DEFAULT_SUPPORT = "https://l2m-platform.qusielh.workers.dev"

# WebView2 keeps a disk cache for the local HTTP server. Without a changing
# query string, an updated install can keep running last version's JavaScript:
# the server sends the new file, but the browser answers from cache. Keep this
# in step with the version in `version_info.txt` and `installer/L2M.iss`, and
# with the `?v=` values in `ui/index.html`.
APP_VERSION = "1.2.2"

FROZEN = getattr(sys, "frozen", False)
BASE = Path(sys._MEIPASS) if FROZEN else Path(__file__).resolve().parent
UI_DIR = BASE / "ui"

_PROC_T0 = time.perf_counter()


def _tmark(label):
    if os.environ.get("L2M_TIMING"):
        print("L2M-TIME %-16s %.3fs" % (label, time.perf_counter() - _PROC_T0),
              file=sys.stderr)


def _config_dir() -> str:
    d = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "L2M")
    os.makedirs(d, exist_ok=True)
    return d


def _config_file() -> str:
    return os.path.join(_config_dir(), "gui.json")


def _load_config() -> dict:
    try:
        # utf-8-sig accepts files written by older PowerShell/Notepad versions
        # that prepend a BOM; plain utf-8 would treat the BOM as invalid JSON.
        with open(_config_file(), "r", encoding="utf-8-sig") as fh:
            data = json.load(fh)
            return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _save_config(cfg: dict) -> None:
    path = _config_file()
    tmp = path + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(cfg, fh, ensure_ascii=False, indent=2)
        os.replace(tmp, path)
    except OSError:
        try:
            os.remove(tmp)
        except OSError:
            pass


# ----------------------------------------------------------------- clipboard
_CF_UNICODETEXT = 13
_GMEM_MOVEABLE = 0x0002


def _clipboard_set(text: str) -> bool:
    if os.name != "nt":
        return False
    try:
        u = ctypes.windll.user32
        k = ctypes.windll.kernel32
        k.GlobalAlloc.restype = ctypes.c_void_p
        k.GlobalAlloc.argtypes = [ctypes.c_uint, ctypes.c_size_t]
        k.GlobalLock.restype = ctypes.c_void_p
        k.GlobalLock.argtypes = [ctypes.c_void_p]
        k.GlobalUnlock.argtypes = [ctypes.c_void_p]
        k.GlobalFree.argtypes = [ctypes.c_void_p]
        u.SetClipboardData.restype = ctypes.c_void_p
        u.SetClipboardData.argtypes = [ctypes.c_uint, ctypes.c_void_p]
        u.OpenClipboard.argtypes = [ctypes.c_void_p]
        buf = ctypes.create_unicode_buffer(text or "")
        size = ctypes.sizeof(buf)
        handle = k.GlobalAlloc(_GMEM_MOVEABLE, size)
        if not handle:
            return False
        ptr = k.GlobalLock(handle)
        if not ptr:
            k.GlobalFree(handle)
            return False
        ctypes.memmove(ptr, buf, size)
        k.GlobalUnlock(handle)
        if not u.OpenClipboard(None):
            k.GlobalFree(handle)
            return False
        try:
            u.EmptyClipboard()
            u.SetClipboardData(_CF_UNICODETEXT, handle)
        finally:
            u.CloseClipboard()
        return True
    except Exception:
        return False


def _clipboard_get() -> str:
    if os.name != "nt":
        return ""
    try:
        u = ctypes.windll.user32
        k = ctypes.windll.kernel32
        k.GlobalLock.restype = ctypes.c_void_p
        k.GlobalLock.argtypes = [ctypes.c_void_p]
        k.GlobalUnlock.argtypes = [ctypes.c_void_p]
        u.GetClipboardData.restype = ctypes.c_void_p
        u.GetClipboardData.argtypes = [ctypes.c_uint]
        u.OpenClipboard.argtypes = [ctypes.c_void_p]
        if not u.OpenClipboard(None):
            return ""
        try:
            handle = u.GetClipboardData(_CF_UNICODETEXT)
            if not handle:
                return ""
            ptr = k.GlobalLock(handle)
            if not ptr:
                return ""
            try:
                return ctypes.c_wchar_p(ptr).value or ""
            finally:
                k.GlobalUnlock(handle)
        finally:
            u.CloseClipboard()
    except Exception:
        return ""


def _window_hwnd(window) -> int:
    """Return the real top-level HWND, or 0 when pywebview has not created it.

    The window title is not an identifier: another application (or a second
    instance) can use the same title, and dragging or rounding the wrong window
    is worse than doing neither. pywebview exposes the WinForms handle on
    ``window.native``, so the title is never used.
    """
    if os.name != "nt":
        return 0
    try:
        handle = getattr(getattr(window, "native", None), "Handle", None)
        if handle is not None:
            return int(handle.ToInt64())
    except Exception:
        pass
    return 0


def _round_window(hwnd: int) -> None:
    if os.name != "nt" or not hwnd:
        return
    try:
        pref = ctypes.c_int(2)  # DWMWCP_ROUND
        ctypes.windll.dwmapi.DwmSetWindowAttribute(
            ctypes.c_void_p(hwnd), 33, ctypes.byref(pref), ctypes.sizeof(pref))
    except Exception:
        pass


# --------------------------------------------------------------------- api
class Api:
    def __init__(self) -> None:
        cfg = _load_config()
        lang = cfg.get("lang")
        self.lang = "en" if str(lang).lower().startswith("en") else "ar"
        self.add_dir = cfg.get("add_dir") if isinstance(cfg.get("add_dir"), str) else ""
        self.convert_dir = (cfg.get("convert_dir")
                            if isinstance(cfg.get("convert_dir"), str) else "")
        support = cfg.get("support_url")
        # The config is a local text file; do not let a stray or edited value
        # hand an arbitrary scheme (file:, javascript:) to the default browser.
        self.support_url = (support if isinstance(support, str) and
                            support.lower().startswith(("https://", "http://"))
                            else DEFAULT_SUPPORT)
        self.files: list[dict] = []
        self.busy = False
        self.cancelled = False
        self._window = None
        self._events: queue.Queue = queue.Queue()
        self._thread = None

    # ---- config helpers
    def _persist(self, **kw) -> None:
        cfg = _load_config()
        cfg.update(kw)
        _save_config(cfg)

    # ---- events
    def _emit(self, ev: dict) -> None:
        self._events.put(ev)

    def poll_events(self):
        out = []
        for _ in range(400):
            try:
                out.append(self._events.get_nowait())
            except queue.Empty:
                break
        return out

    # ---- boot / language
    def boot(self):
        _tmark("boot() enter")
        _tmark("boot ready")
        return {
            "lang": self.lang,
            "files": [f["name"] for f in self.files],
            "out_dir": self._out_dir(),
        }

    def set_lang(self, lang: str):
        self.lang = "ar" if str(lang).lower().startswith("ar") else "en"
        self._persist(lang=self.lang)
        return self.lang

    # ---- file list
    def _names(self):
        return [f["name"] for f in self.files]

    def add_files(self):
        if self.busy:
            return self._names()
        directory = self.add_dir if self.add_dir and os.path.isdir(self.add_dir) else ""
        try:
            picked = self._window.create_file_dialog(
                webview.OPEN_DIALOG,
                directory=directory,
                allow_multiple=True,
                file_types=("LREC recordings (*.lrec)", "All files (*.*)"),
            )
        except Exception:
            picked = None
        if not picked:
            return [f["name"] for f in self.files]
        if isinstance(picked, str):
            picked = [picked]
        for src in picked:
            if not src:
                continue
            stem = os.path.splitext(os.path.basename(src))[0]
            self.files.append({"src": src, "name": stem})
        if picked:
            first = [p for p in picked if p]
            if first:
                self.add_dir = os.path.dirname(first[0])
                self._persist(add_dir=self.add_dir)
        return [f["name"] for f in self.files]

    def remove_file(self, index):
        if self.busy:
            return self._names()
        try:
            index = int(index)
        except (TypeError, ValueError):
            return [f["name"] for f in self.files]
        if 0 <= index < len(self.files):
            self.files.pop(index)
        return [f["name"] for f in self.files]

    def clear_files(self):
        if self.busy:
            return self._names()
        self.files = []
        return []

    def rename_file(self, index, name):
        if self.busy:
            try:
                index = int(index)
            except (TypeError, ValueError):
                return name
            if 0 <= index < len(self.files):
                return self.files[index]["name"]
            return name
        try:
            index = int(index)
        except (TypeError, ValueError):
            return name
        clean = engine.sanitize_name(str(name or ""))
        if 0 <= index < len(self.files):
            self.files[index]["name"] = clean
        return clean

    # ---- conversion
    def start(self):
        if self.busy:
            return {"ok": False, "reason": "busy"}
        if not self.files:
            return {"ok": False, "reason": "toast.nofiles"}
        self.busy = True
        self.cancelled = False
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        return {"ok": True}

    def cancel(self):
        if self.busy:
            self._emit({"type": "status", "key": "st.stopping"})
        self.cancelled = True
        proc = engine.CURRENT.get("proc")
        if proc is not None:
            try:
                proc.kill()
            except Exception:
                pass
        return True

    def _out_dir(self) -> str:
        if self.convert_dir and os.path.isdir(self.convert_dir):
            return self.convert_dir
        for f in self.files:
            d = os.path.dirname(f["src"])
            if d and os.path.isdir(d):
                return d
        return os.path.expanduser("~")

    def _run(self):
        ok = 0
        fail = 0
        out_dir = ""
        try:
            out_dir = self._out_dir()
            jobs = list(self.files)
            total = len(jobs)
            used = set()
            self._emit({"type": "clear-log"})
            self._emit({"type": "outdir", "path": out_dir})
            self._emit({"type": "busy", "on": True})
            self._emit({"type": "status", "key": "st.starting"})
            for i, job in enumerate(jobs):
                if self.cancelled:
                    break
                self._emit({"type": "status", "key": "st.converting",
                            "i": i + 1, "n": total})
                self._emit({"type": "fstate", "index": i, "state": "active"})
                base = job["name"]
                n = 1
                while True:
                    candidate = base if n == 1 else "%s_%d" % (base, n)
                    key = candidate.lower()
                    mp4 = os.path.join(out_dir, candidate + ".mp4")
                    txt = os.path.join(out_dir, candidate + ".txt")
                    if (key not in used and not os.path.exists(mp4)
                            and not os.path.exists(txt)):
                        break
                    n += 1
                used.add(key)
                out_path = os.path.join(out_dir, candidate + ".mp4")
                self._emit({"type": "filetitle", "text": candidate + ".mp4"})
                self._emit({"type": "progress", "frac": 0.0})
                try:
                    final_path = engine.convert_one(
                        job["src"],
                        out_path,
                        lambda line: self._emit({"type": "log", "line": line}),
                        lambda: self.cancelled,
                        lambda f, rem: self._emit({"type": "progress", "frac": f}),
                    )
                    ok += 1
                    self._emit({"type": "fstate", "index": i, "state": "done"})
                    if (final_path and
                            os.path.basename(final_path) != candidate + ".mp4"):
                        self._emit({"type": "log", "line": "Saved as %s" %
                                    os.path.basename(final_path)})
                except engine.Cancelled:
                    self._emit({"type": "fstate", "index": i, "state": ""})
                    break
                except Exception as exc:
                    fail += 1
                    self._emit({"type": "log", "line": "ERROR: %s" % exc})
                    self._emit({"type": "fstate", "index": i, "state": "fail"})
        except Exception as exc:
            fail += 1
            self._emit({"type": "log", "line": "ERROR: %s" % exc})
        finally:
            self._emit({"type": "progress",
                        "frac": 1.0 if not self.cancelled else 0.0})
            self._emit({"type": "filetitle", "text": ""})
            if self.cancelled:
                self._emit({"type": "status", "key": "st.stopped"})
                if ok or fail:
                    self._emit({"type": "toast", "key": "toast.stopped"})
            else:
                self._emit({"type": "status", "key": "st.alldone"})
                if fail:
                    self._emit({"type": "toast", "key": "toast.failed",
                                "ok": ok, "fail": fail, "kind": "bad"})
                else:
                    self._emit({"type": "toast", "key": "toast.done",
                                "ok": ok, "kind": "ok"})
            self.busy = False
            self._emit({"type": "busy", "on": False})
            if ok and out_dir:
                self.convert_dir = out_dir
                self._persist(convert_dir=out_dir)

    # ---- misc actions
    def choose_output_dir(self):
        if self.busy:
            return ""
        start = (
            self.convert_dir
            if self.convert_dir and os.path.isdir(self.convert_dir)
            else self._out_dir()
        )
        dialog = getattr(webview, "FileDialog", None)
        dialog_type = dialog.FOLDER if dialog else webview.FOLDER_DIALOG
        try:
            picked = self._window.create_file_dialog(
                dialog_type, directory=start)
        except Exception:
            return ""
        if isinstance(picked, (list, tuple)):
            picked = picked[0] if picked else ""
        if not picked or not os.path.isdir(picked):
            return ""
        self.convert_dir = picked
        self._persist(convert_dir=picked)
        return picked

    def open_folder(self):
        target = self._out_dir()
        try:
            os.startfile(target)
        except Exception:
            try:
                webbrowser.open("file:///" + target.replace("\\", "/"))
            except Exception:
                pass
        return True

    def open_support(self):
        try:
            webbrowser.open(self.support_url)
        except Exception:
            pass
        return True

    def open_github(self):
        try:
            webbrowser.open(GITHUB_URL)
        except Exception:
            pass
        return True

    def minimize(self):
        try:
            self._window.minimize()
        except Exception:
            pass
        return True

    def _shutdown(self, join_timeout: float = 3.0) -> None:
        """Stop the encoder and wait for the conversion thread to unwind.

        Without this, closing the window during a conversion leaves ffmpeg
        running and leaves the temporary frame folder behind.
        """
        self.cancelled = True
        proc = engine.CURRENT.get("proc")
        if proc is not None:
            try:
                proc.kill()
            except Exception:
                pass
        thread = self._thread
        if (thread is not None and thread.is_alive()
                and thread is not threading.current_thread()):
            thread.join(timeout=join_timeout)

    def close(self):
        self._shutdown()
        try:
            self._window.destroy()
        except Exception:
            os._exit(0)
        return True

    def on_window_closing(self):
        self._shutdown(join_timeout=2.0)
        return True

    def copy_text(self, text):
        return _clipboard_set(str(text or ""))

    def get_clipboard(self):
        return _clipboard_get()

# ------------------------------------------------------------------- launch
def _round_after_start(window):
    _tmark("after_start enter")
    time.sleep(0.4)
    _tmark("round+sleep done")
    _round_window(_window_hwnd(window))


def main():
    _t = [time.perf_counter()]
    def _mark(label):
        if os.environ.get("L2M_TIMING"):
            now = time.perf_counter()
            print("L2M-TIME %-16s %.3fs" % (label, now - _t[0]), file=sys.stderr)
            _t[0] = now
    api = Api()
    _mark("Api()")

    index = UI_DIR / "index.html"
    if not index.exists():
        sys.stderr.write("L2M: missing front end %s\n" % index)
        raise SystemExit(2)
    url = str(index) + "?v=" + APP_VERSION
    window = webview.create_window(
        "L2M",
        url=url,
        js_api=api,
        width=1000,
        height=780,
        min_size=(820, 700),
        frameless=True,
        easy_drag=False,
        background_color="#0e1322",
        text_select=False,
    )
    api._window = window
    window.events.closing += api.on_window_closing
    _mark("create_window()")
    webview.start(_round_after_start, window, gui="edgechromium",
                  private_mode=False,
                  storage_path=os.path.join(_config_dir(), "webview"),
                  debug=bool(os.environ.get("L2M_DEBUG")))


if __name__ == "__main__":
    main()
