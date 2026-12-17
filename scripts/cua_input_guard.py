"""Computer Use input guard for Windows: is synthetic input blocked, and if so, why?

Symptom: Hermes `computer_use` reports "SendInput inserted only 0 of N events ... higher
integrity level (UIPI)". In practice UIPI is usually NOT the cause — check integrity levels first.

What it does:
  1) reports integrity level of Hermes / cua-driver / Unity / Unity Hub processes
     (S-1-16-8192 = Medium = normal; S-1-16-12288 = High/elevated),
  2) reports RUNASADMIN compatibility flags for the same,
  3) probes SendInput with a harmless F24 key pair: 2 = input delivered, 0 = blocked
     (system-wide BlockInput held by another automation/remote-desktop helper),
  4) with --fix: calls BlockInput(FALSE) and re-probes.

Limits (learned on real machine, 2026-12-17): BlockInput(FALSE) only succeeds when called by
the thread that blocked input; if another process holds the block it may return False until that
process releases it (it clears by itself when the blocking thread exits). Keyboard/mouse via
`mouse_event`/`keybd_event` are a fallback path that ignores SendInput blocking (see motf_input.py).

Usage:
  python cua_input_guard.py          # diagnose only
  python cua_input_guard.py --fix    # try to clear the block
  python cua_input_guard.py --json
"""
from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import json
import sys

adv = ctypes.WinDLL("advapi32", use_last_error=True)
k32 = ctypes.WinDLL("kernel32", use_last_error=True)
u32 = ctypes.WinDLL("user32", use_last_error=True)

adv.ConvertSidToStringSidW.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_wchar_p)]
adv.ConvertSidToStringSidW.restype = wt.BOOL
adv.GetTokenInformation.argtypes = [wt.HANDLE, ctypes.c_int, ctypes.c_void_p, wt.DWORD, ctypes.POINTER(wt.DWORD)]
adv.GetTokenInformation.restype = wt.BOOL
adv.OpenProcessToken.argtypes = [wt.HANDLE, wt.DWORD, ctypes.POINTER(wt.HANDLE)]
adv.OpenProcessToken.restype = wt.BOOL
k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
k32.OpenProcess.restype = wt.HANDLE


class SA(ctypes.Structure):
    _fields_ = [("Sid", ctypes.c_void_p), ("Attributes", wt.DWORD)]


class ML(ctypes.Structure):
    _fields_ = [("Label", SA)]


def integrity(pid: int) -> str:
    h = k32.OpenProcess(0x1000, False, pid)
    if not h:
        return "n/a"
    tok = wt.HANDLE()
    if not adv.OpenProcessToken(h, 8, ctypes.byref(tok)):
        return "n/a"
    size = wt.DWORD(0)
    adv.GetTokenInformation(tok, 25, None, 0, ctypes.byref(size))
    buf = ctypes.create_string_buffer(size.value)
    if not adv.GetTokenInformation(tok, 25, buf, size, ctypes.byref(size)):
        return "n/a"
    tml = ctypes.cast(buf, ctypes.POINTER(ML)).contents
    s = ctypes.c_wchar_p()
    if not adv.ConvertSidToStringSidW(tml.Label.Sid, ctypes.byref(s)):
        return "n/a"
    rid = (s.value or "").rsplit("-", 1)[-1]
    names = {"8192": "Medium", "12288": "High (elevated)", "4096": "Low", "16384": "System"}
    return f"{s.value} ({(names.get(rid, rid))})"


class KI(ctypes.Structure):
    _fields_ = [("wVk", wt.WORD), ("wScan", wt.WORD), ("dwFlags", wt.DWORD),
                ("time", wt.DWORD), ("dwExtraInfo", ctypes.c_void_p)]


class MI(ctypes.Structure):
    _fields_ = [("dx", wt.LONG), ("dy", wt.LONG), ("mouseData", wt.DWORD),
                ("dwFlags", wt.DWORD), ("time", wt.DWORD), ("dwExtraInfo", ctypes.c_void_p)]


class U(ctypes.Union):
    _fields_ = [("mi", MI), ("ki", KI)]


class INP(ctypes.Structure):
    _fields_ = [("type", wt.DWORD), ("u", U)]


u32.SendInput.argtypes = [wt.UINT, ctypes.POINTER(INP), ctypes.c_int]
u32.SendInput.restype = wt.UINT


def probe_input() -> int:
    """Return number of inserted events for a harmless F24 down/up pair (2 = ok, 0 = blocked)."""
    a = (INP * 2)()
    a[0].type = 1
    a[0].u.ki = KI(0x87, 0, 0, 0, None)
    a[1].type = 1
    a[1].u.ki = KI(0x87, 0, 0x0002, 0, None)
    return int(u32.SendInput(2, a, ctypes.sizeof(INP)))


def diagnose() -> dict:
    out = {"probe": probe_input(), "processes": [], "runasadmin_flags": []}
    try:
        import psutil
        for p in psutil.process_iter(["pid", "name"]):
            n = (p.info["name"] or "").lower()
            if n in ("hermes.exe", "cua-driver.exe", "unity.exe", "unity hub.exe", "python.exe"):
                if n == "python.exe" and not any(x in " ".join(p.cmdline() or []).lower() for x in ("hermes", "mcp")):
                    continue
                out["processes"].append({"pid": p.info["pid"], "name": p.info["name"], "il": integrity(p.info["pid"])})
    except Exception as e:  # pragma: no cover
        out["psutil_error"] = str(e)
    try:
        import winreg
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                             r"Software\Microsoft\Windows NT\CurrentVersion\AppCompatFlags\Layers")
        i = 0
        while True:
            try:
                name, val, _ = winreg.EnumValue(key, i)
            except OSError:
                break
            if "RUNASADMIN" in str(val).upper():
                out["runasadmin_flags"].append(name)
            i += 1
    except OSError:
        pass
    return out


def main() -> None:
    fix = "--fix" in sys.argv
    report = diagnose()
    if report["probe"] == 0 and fix:
        cleared = bool(u32.BlockInput(False))
        report["blockinput_clear"] = cleared
        report["probe_after_fix"] = probe_input()
    if "--json" in sys.argv:
        print(json.dumps(report, ensure_ascii=False, indent=1))
    else:
        for p in report.get("processes", []):
            print(f"{p['pid']:>7} {p['name']:<16} {p['il']}")
        print("RUNASADMIN flags:", report.get("runasadmin_flags") or "none")
        print("SendInput probe:", report["probe"], "(2 = ok, 0 = blocked)")
        if "probe_after_fix" in report:
            print("after BlockInput(FALSE):", report["probe_after_fix"], "cleared:", report.get("blockinput_clear"))
        if report["probe"] == 0 and not fix:
            print("RESULT=blocked -> run with --fix; if it stays blocked, a remote-desktop helper (e.g. RustDesk RuntimeBroker imports BlockInput) or stuck automation on this desktop holds the block until its thread exits")


if __name__ == "__main__":
    main()
