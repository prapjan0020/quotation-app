#!/usr/bin/env python3
"""เซิร์ฟเวอร์โปรแกรมทำใบเสนอราคา สำหรับเครื่อง NUC / คอมในร้าน

ใช้แค่ Python 3.8+ ไม่ต้องติดตั้งอะไรเพิ่ม
  python3 server.py                 # เปิดที่พอร์ต 8080
  PORT=8080 APP_PIN=1234 python3 server.py   # ตั้ง PIN กันคนอื่นในวง Wi-Fi

- เสิร์ฟหน้าแอปจากโฟลเดอร์เดียวกับไฟล์นี้
- เก็บใบเสนอราคาและคลังสินค้าไว้ในโฟลเดอร์ data/ (สำรองแค่โฟลเดอร์นี้ก็พอ)
"""
import json, os, re, sys, threading, tempfile, hmac
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = os.environ.get("DATA_DIR", os.path.join(ROOT, "data"))
PORT = int(os.environ.get("PORT", "8080"))
PIN = os.environ.get("APP_PIN", "")
COLLS = {"q": "quotes.json", "c": "catalog.json"}
ID_RE = re.compile(r"^[A-Za-z0-9_\-.~:@+]{1,120}$")
MAX_BODY = 400_000
LOCK = threading.Lock()
FAILS = {}  # IP -> [จำนวนครั้งที่ใส่ PIN ผิด, เวลาเริ่มนับ]
import time
os.makedirs(DATA, exist_ok=True)


def read_coll(c):
    try:
        with open(os.path.join(DATA, COLLS[c]), encoding="utf-8") as f:
            v = json.load(f)
            return v if isinstance(v, dict) else {}
    except (FileNotFoundError, ValueError):
        return {}


def write_coll(c, items):
    fd, tmp = tempfile.mkstemp(dir=DATA, suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False)
    os.replace(tmp, os.path.join(DATA, COLLS[c]))


class Handler(SimpleHTTPRequestHandler):
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map,
                      ".webmanifest": "application/manifest+json", ".js": "text/javascript", ".svg": "image/svg+xml"}

    def __init__(self, *a, **k):
        super().__init__(*a, directory=ROOT, **k)

    def log_message(self, fmt, *args):
        pass

    def end_headers(self):
        if self.path.startswith("/api/") or self.path in ("/", "/index.html", "/sw.js"):
            self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def _json(self, code, obj):
        body = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _api(self):
        parts = self.path.split("?")[0].strip("/").split("/")
        if parts[:1] != ["api"]:
            return None
        if parts[1:] == ["ping"]:
            return ("ping", None, None)
        if PIN:
            # ผ่าน Cloudflare Tunnel ใช้ IP จริงของผู้ใช้จาก CF-Connecting-IP
            ip = self.headers.get("CF-Connecting-IP") or self.client_address[0]
            now = time.time()
            with LOCK:
                n, t0 = FAILS.get(ip, (0, now))
                if now - t0 > 900:
                    n, t0 = 0, now
                if n >= 10:
                    self._json(429, {"error": "too many tries"})
                    return False
            if not hmac.compare_digest(self.headers.get("X-Pin", ""), PIN):
                with LOCK:
                    FAILS[ip] = (n + 1, t0)
                self._json(401, {"error": "pin"})
                return False
            with LOCK:
                FAILS.pop(ip, None)
        if len(parts) >= 2 and parts[1] in COLLS:
            ident = parts[2] if len(parts) == 3 else None
            if ident is not None and not ID_RE.match(ident):
                self._json(400, {"error": "bad id"})
                return False
            return ("coll", parts[1], ident)
        self._json(404, {"error": "not found"})
        return False

    def do_GET(self):
        r = self._api()
        if r is None:
            # ไม่ให้เปิดไฟล์ข้อมูลและไฟล์ระบบผ่านเว็บ
            p = self.path.split("?")[0]
            if p.startswith("/data") or p.startswith("/.git") or p.endswith(".py"):
                return self._json(404, {"error": "not found"})
            return super().do_GET()
        if r is False:
            return
        kind, c, ident = r
        if kind == "ping":
            return self._json(200, {"ok": True, "pin": bool(PIN)})
        with LOCK:
            items = read_coll(c)
        self._json(200, {"items": items})

    def do_PUT(self):
        r = self._api()
        if not r or r[0] != "coll" or not r[2]:
            return r is False or self._json(405, {"error": "method"})
        n = int(self.headers.get("Content-Length") or 0)
        if n <= 0 or n > MAX_BODY:
            return self._json(413, {"error": "too large"})
        try:
            body = json.loads(self.rfile.read(n).decode("utf-8"))
            assert isinstance(body, dict)
        except Exception:
            return self._json(400, {"error": "bad json"})
        with LOCK:
            items = read_coll(r[1])
            items[r[2]] = body
            write_coll(r[1], items)
        self._json(200, {"ok": True})

    def do_DELETE(self):
        r = self._api()
        if not r or r[0] != "coll" or not r[2]:
            return r is False or self._json(405, {"error": "method"})
        with LOCK:
            items = read_coll(r[1])
            items.pop(r[2], None)
            write_coll(r[1], items)
        self._json(200, {"ok": True})


if __name__ == "__main__":
    srv = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    print(f"โปรแกรมทำใบเสนอราคา เปิดที่ http://<IP ของเครื่องนี้>:{PORT}  ข้อมูลอยู่ที่ {DATA}" + ("  (มี PIN)" if PIN else ""), flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        sys.exit(0)
