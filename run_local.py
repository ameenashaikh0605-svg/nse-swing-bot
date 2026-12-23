"""Run the swing bot on your own computer instead of GitHub Actions.

    python run_local.py setup     save the Telegram bot token and chat id (encrypted on Windows), send a test message
    python run_local.py           keep running: tracker every 15 minutes 09:15-15:45 IST, screener at 11:00 and
                                  13:00, summary at 16:00 (weekdays). Leave the window open.
    python run_local.py once      run the tracker (and any screener slot that is due) once, then stop

The first start copies the latest picks (state/positions.json, state/runs.json) from GitHub, so open positions
carry on. After that the files on this computer are the only copy, and nothing is pushed to GitHub.
"""

import base64
import ctypes
import datetime as dt
import json
import os
import subprocess
import sys
import time
import traceback
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
STATE_DIR = os.path.join(HERE, "state")
SECRETS = os.path.join(HERE, "telegram_secrets.bin")
RAW = "https://raw.githubusercontent.com/ameenashaikh0605-svg/nse-swing-bot/main/state/"
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
SCREENER_AT = [dt.time(11, 0), dt.time(13, 0), dt.time(16, 0)]
TRACK_FROM, TRACK_TO = dt.time(9, 15), dt.time(15, 45)


# ───────────── Telegram details, encrypted with Windows DPAPI (plain JSON elsewhere) ─────────────
class _Blob(ctypes.Structure):
    _fields_ = [("cbData", ctypes.c_uint32), ("pbData", ctypes.POINTER(ctypes.c_char))]


def _dpapi(data: bytes, protect: bool) -> bytes:
    if os.name != "nt":
        return data
    crypt = ctypes.windll.crypt32
    src = _Blob(len(data), ctypes.cast(ctypes.create_string_buffer(data, len(data)), ctypes.POINTER(ctypes.c_char)))
    out = _Blob()
    fn = crypt.CryptProtectData if protect else crypt.CryptUnprotectData
    if not fn(ctypes.byref(src), None, None, None, None, 0, ctypes.byref(out)):
        raise OSError("Windows could not encrypt/decrypt the Telegram details")
    res = ctypes.string_at(out.pbData, out.cbData)
    ctypes.windll.kernel32.LocalFree(out.pbData)
    return res


def save_secrets(token: str, chat: str) -> None:
    raw = json.dumps({"token": token, "chat": chat}).encode()
    with open(SECRETS, "wb") as f:
        f.write(base64.b64encode(_dpapi(raw, True)))


def load_secrets() -> dict:
    try:
        with open(SECRETS, "rb") as f:
            return json.loads(_dpapi(base64.b64decode(f.read()), False))
    except (OSError, ValueError):
        return {}


def use_secrets() -> bool:
    s = load_secrets()
    if not s.get("token"):
        return False
    os.environ["TELEGRAM_BOT_TOKEN"], os.environ["TELEGRAM_CHAT_ID"] = s["token"], str(s["chat"])
    return True


# ───────────── state from GitHub, once ─────────────
def first_copy() -> None:
    os.makedirs(STATE_DIR, exist_ok=True)
    marker = os.path.join(STATE_DIR, ".local")
    if os.path.exists(marker):
        return
    for name in ("positions.json", "runs.json"):
        try:
            req = urllib.request.Request(RAW + name + f"?t={int(time.time())}", headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=30) as r:
                body = r.read()
            json.loads(body)
            with open(os.path.join(STATE_DIR, name), "wb") as f:
                f.write(body)
            print(f"Copied the latest {name} from GitHub.")
        except Exception as e:
            print(f"Could not copy {name} from GitHub ({e}); using the one in this folder.")
    with open(marker, "w") as f:
        f.write(dt.datetime.now(IST).isoformat())


# ───────────── running the two jobs ─────────────
def job(module: str) -> None:
    print(f"\n[{dt.datetime.now(IST):%d %b %H:%M}] python -m {module}")
    r = subprocess.run([sys.executable, "-m", module], cwd=HERE)
    if r.returncode:
        print(f"{module} stopped with code {r.returncode}")


def due_slots(now: dt.datetime, done: set) -> list:
    """Screener slots to run now: the 11:00 and 13:00 scans within 50 minutes, the 16:00 summary until midnight
    (it also expires old picks and applies time exits, so it must not be skipped when the laptop starts late)."""
    late = {t: dt.time(23, 59) for t in SCREENER_AT}
    late.update({t: (dt.datetime.combine(now.date(), t) + dt.timedelta(minutes=50)).time() for t in SCREENER_AT[:-1]})
    return [t for t in SCREENER_AT if t <= now.time() <= late[t] and (now.date(), t) not in done]


def loop(once: bool = False) -> None:
    if not use_secrets():
        sys.exit("Telegram details missing. Run SETUP-SWING-BOT.bat first.")
    first_copy()
    done, last_track = set(), None
    print("Swing bot running on this computer. Leave this window open (minimised is fine).")
    while True:
        now = dt.datetime.now(IST)
        try:
            if now.weekday() < 5:
                for t in due_slots(now, done):
                    done.add((now.date(), t))
                    job("swing.screener")       # the screener itself skips holidays and repeated slots
                if TRACK_FROM <= now.time() <= TRACK_TO and (last_track is None or now - last_track >= dt.timedelta(minutes=15)):
                    last_track = now
                    job("swing.tracker")
        except Exception:
            traceback.print_exc()
        if once:
            return
        time.sleep(30)


def setup() -> None:
    print("Swing Trade bot: Telegram details (saved encrypted on this computer only).")
    print("They are the same values as the GitHub secrets TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID.")
    token = input("Bot token (from @BotFather): ").strip()
    chat = input("Chat id: ").strip()
    save_secrets(token, chat)
    use_secrets()
    sys.path.insert(0, HERE)
    from swing import telegram
    ok = telegram.send("✅ Swing bot now runs on your laptop. Picks and alerts as before.")
    print("Test message sent. Check Telegram." if ok else "Test message FAILED: check the token and chat id.")


if __name__ == "__main__":
    arg = (sys.argv[1:] or [""])[0]
    if arg == "setup":
        setup()
    else:
        loop(once=arg == "once")
