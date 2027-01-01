import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from main import open_shop
from store import Problem, Store

BOSS = {"name": "Test Manager", "password": "test-password-1"}


class Case(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.store = Store(Path(self.dir.name) / "shop.db")

    def stock(self, code):
        return next(p["stock"] for p in self.store.products() if p["code"] == code)


class Selling(Case):
    def test_a_bill_takes_stock_and_cancelling_returns_it(self):
        bill = self.store.sell({"customer": "Asha", "lines": {"10242": 3, "10249": 1}}, "Ravi")
        self.assertEqual(bill["total"], 3 * 6100 + 9500)
        self.assertEqual(self.stock(10242), 230)
        self.store.cancel(bill["number"])
        self.assertEqual(self.stock(10242), 233)
        with self.assertRaises(Problem):
            self.store.cancel(bill["number"])

    def test_nothing_changes_when_one_item_runs_out(self):
        with self.assertRaisesRegex(Problem, "Only 290 left"):
            self.store.sell({"customer": "Asha", "lines": {"10242": 1, "10243": 291}}, "Ravi")
        self.assertEqual(self.stock(10242), 233)
        self.assertEqual(self.store.bills(), [])

    def test_bad_bills_are_refused(self):
        for lines in ({}, {"10242": 0}, {"10242": -1}, {"10242": "1.5"}, {"1": 1}, [1], None, {"10242": True}):
            with self.assertRaises(Problem, msg=lines):
                self.store.sell({"customer": "Asha", "lines": lines}, "Ravi")

    def test_old_bills_keep_their_price(self):
        number = self.store.sell({"customer": "Asha", "lines": {"10242": 1}}, "Ravi")["number"]
        self.store.save_product({"code": 10242, "name": "Cheese", "aisle": "Fridge", "stock": 5, "price": "70.5"})
        self.assertEqual(self.store.bills(number)[0]["lines"][0]["price"], 6100)
        self.assertEqual(next(p["price"] for p in self.store.products() if p["code"] == 10242), 7050)


class Staff(Case):
    def test_passwords_are_not_stored(self):
        self.store.save_staff(BOSS, first=True)
        self.assertNotIn(BOSS["password"].encode(), Path(self.store.file).read_bytes())
        self.assertEqual(self.store.check("emp0000", BOSS["password"])["role"], "Manager")
        for who, word in (("EMP0000", "wrong"), ("EMP9999", BOSS["password"])):
            with self.assertRaises(Problem):
                self.store.check(who, word)

    def test_the_last_manager_stays(self):
        me = self.store.save_staff(BOSS, first=True)
        with self.assertRaises(Problem):
            self.store.save_staff(BOSS, first=True)
        with self.assertRaises(Problem):
            self.store.remove_staff(me["id"])
        with self.assertRaises(Problem):
            self.store.save_staff({**me, "role": "Cashier"})


class Website(Case):
    def setUp(self):
        super().setUp()
        self.server = open_shop(self.store, 0)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def ask(self, path, data=None, cookie="", **headers):
        r = urllib.request.Request(f"http://127.0.0.1:{self.server.server_port}{path}", json.dumps(data).encode() if data is not None else None,
                                   {"Cookie": cookie, **({"X-Shop": "1"} if data is not None else {}), **headers})
        try:
            with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(r) as a:
                return a.status, a.read(), (a.headers["Set-Cookie"] or "").split(";")[0]
        except urllib.error.HTTPError as e:
            with e:
                return e.code, e.read(), ""

    def test_who_can_do_what(self):
        self.assertEqual(self.ask("/api/products")[0], 401)
        boss = self.ask("/api/setup", BOSS)[2]
        self.assertEqual(self.ask("/api/setup", BOSS)[0], 400)
        self.assertEqual(self.ask("/api/person", {"name": "C", "role": "Cashier", "password": "test-password-2"}, boss)[0], 200)
        till = self.ask("/api/login", {"id": "EMP0001", "password": "test-password-2"})[2]
        self.assertEqual(self.ask("/api/sell", {"customer": "A", "lines": {"10242": 1}}, till)[0], 200)
        for path, data in (("/api/staff", None), ("/api/bills", None), ("/api/stock", {"code": 10242, "more": 5}), ("/api/person", {"name": "X"}), ("/api/bill/cancel", {"number": 1})):
            self.assertEqual(self.ask(path, data, till)[0], 403, path)
        self.assertNotIn(b"cost", self.ask("/api/products", cookie=till)[1])
        self.assertNotIn(b"password", self.ask("/api/staff", cookie=boss)[1])
        self.ask("/api/logout", {}, till)
        self.assertEqual(self.ask("/api/products", cookie=till)[0], 401)

    def test_other_websites_and_files_are_refused(self):
        self.assertEqual(self.ask("/api/me", Host="evil.example")[0], 403)
        self.assertEqual(self.ask("/api/setup", BOSS, **{"X-Shop": "0"})[0], 403)
        for path in ("/../store.py", "/..%2fstore.py", "/database/shop.db", "/../database/shop.db"):
            self.assertEqual(self.ask(path)[0], 404, path)

    def test_guessing_is_slowed_down(self):
        self.store.save_staff(BOSS, first=True)
        for _ in range(10):
            self.ask("/api/login", {"id": "EMP0000", "password": "no"})
        self.assertIn(b"Too many", self.ask("/api/login", {"id": "EMP0000", "password": BOSS["password"]})[1])


if __name__ == "__main__":
    unittest.main()
