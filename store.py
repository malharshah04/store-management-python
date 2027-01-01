"""Everything the shop can do: staff, products and bills, kept in one SQLite file."""

import csv
import hashlib
import hmac
import re
import secrets
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).parent
MOST = 9_999_999


class Problem(Exception):
    """Something the person at the till can fix. The message is shown to them."""


def hashed(password: str, salt: bytes) -> bytes:
    return hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)


def text(data, key, name, longest=80, needed=True) -> str:
    value = " ".join(str(data.get(key) or "").split())
    if needed and not value:
        raise Problem(f"Fill in the {name}")
    if len(value) > longest:
        raise Problem(f"The {name} is too long")
    return value


def phone(data, needed=False) -> str:
    value = re.sub(r"[\s-]", "", str(data.get("phone") or ""))
    if (value or needed) and not re.fullmatch(r"(\+91)?[6-9]\d{9}", value):
        raise Problem("A phone number has 10 digits and starts with 6, 7, 8 or 9")
    return value


def whole(value, name) -> int:
    if isinstance(value, bool) or not re.fullmatch(r"\d{1,7}", str(value).strip()):
        raise Problem(f"The {name} must be a whole number")
    return int(value)


def paise(value, name) -> int:
    if not re.fullmatch(r"\d{1,7}(\.\d{1,2})?", str(value).strip()):
        raise Problem(f"The {name} must be an amount such as 45 or 45.50")
    rupees, _, rest = str(value).strip().partition(".")
    return int(rupees) * 100 + int(rest.ljust(2, "0"))


class Store:
    def __init__(self, file=ROOT / "database" / "shop.db"):
        self.file = str(file)
        new = not Path(file).exists()
        with self.open() as db:
            if new:
                db.executescript((ROOT / "database" / "schema.sql").read_text())
                with open(ROOT / "database" / "products.csv", newline="", encoding="utf-8") as f:
                    for r in csv.DictReader(f):
                        db.execute("INSERT INTO product VALUES (?,?,?,?,?,?,?,?)", (
                            int(r["code"]), r["name"], r["aisle"], r["kind"], int(r["stock"]), paise(r["price"], "price"),
                            paise(r["cost"], "cost") if r["cost"] else None, r["supplier_phone"]))

    @contextmanager
    def open(self, write=False):
        db = sqlite3.connect(self.file, isolation_level=None, timeout=10)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        try:
            if write:
                db.execute("BEGIN IMMEDIATE")
            yield db
            if write:
                db.execute("COMMIT")
        except BaseException:
            if db.in_transaction:
                db.execute("ROLLBACK")
            raise
        finally:
            db.close()

    # Staff

    def is_new(self) -> bool:
        with self.open() as db:
            return not db.execute("SELECT 1 FROM staff").fetchone()

    def check(self, staff_id, password):
        with self.open() as db:
            row = db.execute("SELECT * FROM staff WHERE id = ?", (str(staff_id).strip().upper(),)).fetchone()
        # A wrong number takes as long as a wrong password, so numbers can't be guessed.
        same = hmac.compare_digest(hashed(str(password)[:200], row["salt"] if row else b"nobody"), row["password"] if row else b"")
        if not row or not same:
            raise Problem("That staff number and password don't match")
        return self.badge(row)

    @staticmethod
    def badge(row) -> dict:
        return {k: row[k] for k in ("id", "name", "phone", "address", "role")}

    def person(self, staff_id):
        with self.open() as db:
            row = db.execute("SELECT * FROM staff WHERE id = ?", (staff_id,)).fetchone()
        return self.badge(row) if row else None

    def staff(self) -> list:
        with self.open() as db:
            return [self.badge(r) for r in db.execute("SELECT * FROM staff ORDER BY role DESC, id")]

    def save_staff(self, data, first=False) -> dict:
        name, number, address = text(data, "name", "name"), phone(data), text(data, "address", "address", 200, False)
        role = "Manager" if first else data.get("role")
        if role not in ("Manager", "Cashier"):
            raise Problem("Choose manager or cashier")
        password, staff_id = str(data.get("password") or ""), str(data.get("id") or "")
        if (password or not staff_id) and not 8 <= len(password) <= 200:
            raise Problem("Use a password of 8 letters or more")
        with self.open(write=True) as db:
            if first and db.execute("SELECT 1 FROM staff").fetchone():
                raise Problem("The shop already has a manager")
            if staff_id:
                old = db.execute("SELECT role FROM staff WHERE id = ?", (staff_id,)).fetchone()
                if not old:
                    raise Problem("That person is no longer on the staff")
                if old["role"] == "Manager" and role != "Manager":
                    self._keep_a_manager(db)
                db.execute("UPDATE staff SET name=?, phone=?, address=?, role=? WHERE id=?", (name, number, address, role, staff_id))
                if password:
                    salt = secrets.token_bytes(16)
                    db.execute("UPDATE staff SET salt=?, password=? WHERE id=?", (salt, hashed(password, salt), staff_id))
            else:
                last = db.execute("SELECT MAX(CAST(SUBSTR(id, 4) AS INTEGER)) FROM staff").fetchone()[0]
                staff_id, salt = f"EMP{(-1 if last is None else last) + 1:04}", secrets.token_bytes(16)
                db.execute("INSERT INTO staff VALUES (?,?,?,?,?,?,?)", (staff_id, name, number, address, role, salt, hashed(password, salt)))
        return self.person(staff_id)

    @staticmethod
    def _keep_a_manager(db):
        if db.execute("SELECT COUNT(*) FROM staff WHERE role = 'Manager'").fetchone()[0] < 2:
            raise Problem("The shop needs at least one manager")

    def remove_staff(self, staff_id):
        with self.open(write=True) as db:
            row = db.execute("SELECT role FROM staff WHERE id = ?", (staff_id,)).fetchone()
            if row and row["role"] == "Manager":
                self._keep_a_manager(db)
            db.execute("DELETE FROM staff WHERE id = ?", (staff_id,))

    # Products

    def products(self, everything=False) -> list:
        with self.open() as db:
            rows = [dict(r) for r in db.execute("SELECT * FROM product ORDER BY aisle, kind, name")]
        if not everything:  # What the shop paid is for the manager only.
            for r in rows:
                del r["cost"], r["supplier_phone"]
        return rows

    def save_product(self, data) -> int:
        cost = str(data.get("cost") or "").strip()
        row = (text(data, "name", "name"), text(data, "aisle", "aisle", 30), text(data, "kind", "kind", 40, False), whole(data.get("stock"), "stock"),
               paise(data.get("price"), "price"), paise(cost, "cost") if cost else None, phone(data))
        with self.open(write=True) as db:
            if data.get("code"):
                code = whole(data["code"], "code")
                if not db.execute("UPDATE product SET name=?, aisle=?, kind=?, stock=?, price=?, cost=?, supplier_phone=? WHERE code=?", (*row, code)).rowcount:
                    raise Problem("That product is no longer in the shop")
                return code
            return db.execute("INSERT INTO product (name, aisle, kind, stock, price, cost, supplier_phone) VALUES (?,?,?,?,?,?,?)", row).lastrowid

    def add_stock(self, code, more):
        """Adds to what is there now, so a sale made meanwhile isn't lost."""
        with self.open(write=True) as db:
            if isinstance(more, bool) or not isinstance(more, int) or abs(more) > MOST:
                raise Problem("The stock must be a whole number")
            if not db.execute("UPDATE product SET stock = stock + ? WHERE code = ? AND stock + ? BETWEEN 0 AND ?", (more, whole(code, "code"), more, MOST)).rowcount:
                raise Problem("The stock can't go below zero")

    def remove_product(self, code):
        with self.open(write=True) as db:
            db.execute("DELETE FROM product WHERE code = ?", (whole(code, "code"),))

    # Bills

    def sell(self, data, cashier: str) -> dict:
        """Checks the stock, makes the bill and takes the items off the shelf, all or nothing."""
        name, number, lines = text(data, "customer", "customer's name"), phone(data), data.get("lines")
        if not isinstance(lines, dict) or not 1 <= len(lines) <= 200:
            raise Problem("Put something on the belt first")
        wanted = sorted((whole(c, "code"), whole(q, "quantity")) for c, q in lines.items())
        with self.open(write=True) as db:
            made, total = [], 0
            for code, quantity in wanted:
                p = db.execute("SELECT * FROM product WHERE code = ?", (code,)).fetchone()
                if not p or not quantity:
                    raise Problem("One of these products is no longer in the shop")
                if p["stock"] < quantity:
                    raise Problem(f"Only {p['stock']} left of {p['name']}")
                db.execute("UPDATE product SET stock = stock - ? WHERE code = ?", (quantity, code))
                made.append((code, p["name"], p["price"], quantity))
                total += p["price"] * quantity
            bill = db.execute("INSERT INTO bill (made_at, customer, phone, cashier, total) VALUES (?,?,?,?,?)",
                              (datetime.now().strftime("%Y-%m-%d %H:%M"), name, number, cashier, total)).lastrowid
            db.executemany("INSERT INTO bill_line VALUES (?,?,?,?,?)", [(bill, *m) for m in made])
        return self.bills(bill)[0]

    def bills(self, number=None) -> list:
        with self.open() as db:
            where, values = ("WHERE number = ?", (whole(number, "bill number"),)) if number is not None else ("", ())
            bills = [dict(r) for r in db.execute(f"SELECT * FROM bill {where} ORDER BY number DESC LIMIT 300", values)]
            for b in bills:
                b["lines"] = [dict(r) for r in db.execute("SELECT code, name, price, quantity FROM bill_line WHERE bill = ?", (b["number"],))]
        if number is not None and not bills:
            raise Problem(f"There is no bill {number}")
        return bills

    def cancel(self, number):
        """Marks the bill as cancelled and puts the items back on the shelf."""
        with self.open(write=True) as db:
            number = whole(number, "bill number")
            if not db.execute("UPDATE bill SET cancelled = 1 WHERE number = ? AND cancelled = 0", (number,)).rowcount:
                raise Problem("That bill is already cancelled")
            for r in db.execute("SELECT code, quantity FROM bill_line WHERE bill = ?", (number,)).fetchall():
                db.execute("UPDATE product SET stock = stock + ? WHERE code = ?", (r["quantity"], r["code"]))
