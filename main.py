"""Opens the shop in your browser. Run: python main.py"""

import json
import secrets
import sqlite3
import threading
import time
import webbrowser
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from store import ROOT, Problem, Store

PORT = 8000
DAY = 12 * 60 * 60
KINDS = {".html": "text/html; charset=utf-8", ".css": "text/css", ".js": "text/javascript", ".woff2": "font/woff2"}
FILES = {p.relative_to(ROOT / "web").as_posix(): p for p in (ROOT / "web").rglob("*") if p.suffix in KINDS}


class Shop(BaseHTTPRequestHandler):
    store: Store
    logins: dict = {}   # login token -> (staff number, when it ends)
    wrong: list = []    # when wrong passwords were typed
    server_version, sys_version = "Shop", ""

    def log_message(self, *_):
        pass

    def send(self, data, status=200, kind="application/json", cookie=None):
        body = data if isinstance(data, bytes) else json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'")
        self.send_header("Cache-Control", "no-store" if kind == "application/json" else "no-cache")
        if cookie is not None:
            self.send_header("Set-Cookie", f"till={cookie}; HttpOnly; SameSite=Strict; Path=/; Max-Age={DAY if cookie else 0}")
        self.end_headers()
        self.wfile.write(body)

    def token(self):
        till = SimpleCookie(self.headers.get("Cookie", "")).get("till")
        return till.value if till else ""

    def me(self):
        staff_id, ends = self.logins.get(self.token(), (None, 0))
        return self.store.person(staff_id) if ends > time.time() else None

    def log_in(self, person):
        token = secrets.token_urlsafe(32)
        self.logins[token] = (person["id"], time.time() + DAY)
        self.send(person, cookie=token)

    def from_here(self) -> bool:
        return (self.headers.get("Host") or "").rsplit(":", 1)[0] in ("localhost", "127.0.0.1")

    def do_GET(self):
        if not self.from_here():
            return self.send({"error": "Not allowed"}, 403)
        path = self.path.split("?")[0]
        if not path.startswith("/api/"):
            file = FILES.get(path[1:] or "index.html")
            return self.send(file.read_bytes(), 200, KINDS[file.suffix]) if file else self.send({"error": "Not found"}, 404)
        self.answer(path[5:], None)

    def do_POST(self):
        # Another website can't send this header, so it can't use your login.
        if not self.from_here() or self.headers.get("X-Shop") != "1":
            return self.send({"error": "Not allowed"}, 403)
        try:
            size = int(self.headers.get("Content-Length") or 0)
            data = json.loads(self.rfile.read(size)) if 0 < size <= 100_000 else None
        except ValueError:
            data = None
        if not isinstance(data, dict):
            return self.send({"error": "That could not be read"}, 400)
        self.answer(self.path[5:], data)

    def answer(self, name, data):
        try:
            self.route(name, data)
        except Problem as e:
            self.send({"error": str(e)}, 400)
        except sqlite3.Error as e:
            print("Database:", e)
            self.send({"error": "The database could not be used. Close other programs that have it open."}, 500)

    def route(self, name, data):
        store, me, post = self.store, self.me(), data is not None
        if name == "me" and not post:
            return self.send({"new": store.is_new(), "me": me})
        if name == "setup" and post:
            return self.log_in(store.save_staff(data, first=True))
        if name == "login" and post:
            now = time.time()
            self.wrong[:] = [t for t in self.wrong if t > now - 300]
            if len(self.wrong) >= 10:
                raise Problem("Too many wrong passwords. Wait five minutes.")
            try:
                person = store.check(data.get("id", ""), data.get("password", ""))
            except Problem:
                self.wrong.append(now)
                raise
            return self.log_in(person)
        if not me:
            return self.send({"error": "Log in first"}, 401)
        boss = me["role"] == "Manager"
        if name == "logout" and post:
            self.logins.pop(self.token(), None)
            return self.send({}, cookie="")
        if name == "products" and not post:
            return self.send(store.products(boss))
        if name == "sell" and post:
            return self.send(store.sell(data, me["name"]))
        if name == "bill" and post:
            return self.send(store.bills(data.get("number", ""))[0])
        if not boss:
            return self.send({"error": "Only a manager can do that"}, 403)
        if not post:
            lists = {"bills": store.bills, "staff": store.staff}
            return self.send(lists[name]()) if name in lists else self.send({"error": "Not found"}, 404)
        jobs = {
            "product": lambda: store.save_product(data),
            "stock": lambda: store.add_stock(data.get("code"), data.get("more")),
            "product/remove": lambda: store.remove_product(data.get("code")),
            "person": lambda: store.save_staff(data),
            "person/remove": lambda: self.fire(data.get("id"), me),
            "bill/cancel": lambda: store.cancel(data.get("number")),
        }
        return self.send({"done": jobs[name]()}) if name in jobs else self.send({"error": "Not found"}, 404)

    def fire(self, staff_id, me):
        if staff_id == me["id"]:
            raise Problem("You can't remove yourself")
        self.store.remove_staff(staff_id)


def open_shop(store, port):
    return ThreadingHTTPServer(("127.0.0.1", port), type("Open", (Shop,), {"store": store, "logins": {}, "wrong": []}))


if __name__ == "__main__":
    shop = open_shop(Store(), PORT)
    print(f"The shop is open at http://localhost:{PORT} (Ctrl+C to close)")
    threading.Timer(0.5, webbrowser.open, [f"http://localhost:{PORT}"]).start()
    try:
        shop.serve_forever()
    except KeyboardInterrupt:
        print("\nClosed")
