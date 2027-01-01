# Store Management System

A shop you run from your browser. Cashiers press a product on the shelf, it rides down the belt past the scanner, and the bill comes out of the printer. Managers look after the stock, the bills and the staff.

## Features

- **Till.** Press products on the shelves, or type a code or name. A barcode scanner that types the code and presses Enter should work too.
- **Bills.** Every bill is saved, can be printed on a receipt printer and can be found again by its number.
- **Stock goes down by itself.** You can't sell more than the shelf has.
- **Stock room.** Add, change and remove products, and top up with one press. The lowest stock comes first.
- **Old bills hang on a wall** with today's takings. Cancel a bill and its items go back on the shelf.
- **Staff badges.** Managers see everything. Cashiers see only the till.
- **Nothing to install** besides Python.

## How it works

```mermaid
flowchart TD
    B[Your browser] --> M[main.py checks who is logged in]
    M --> T[Till: make a bill]
    M --> G{Manager?}
    G -->|yes| S[Stock, bills and staff]
    G -->|no| X[Not allowed]
    T --> R[store.py checks the stock]
    S --> R
    R --> D[(database/shop.db)]
```

## Libraries

Only Python's own: `http.server` for the page, `sqlite3` for the database and `hashlib` for passwords.

## Before you run it

- **No database to import.** The program makes `database/shop.db` the first time it starts.
- **The first login creates the manager.** Type your name and choose a password. The manager then adds the cashiers.

## Start the project

You need Python 3.9 or newer.

```bash
git clone https://github.com/malharshah04/store-management-python.git
cd store-management-python
python main.py
```

1. Your browser opens http://localhost:8000.
2. The first time, type your name and choose a password. That makes you the manager, with staff number `EMP0000`.
3. Open **Staff** to add cashiers. Each one gets their own number.

### What to put where

| To do this | Do this |
| :-- | :-- |
| Start with your own products | Change `database/products.csv` before the first start |
| Change the port | `PORT` in `main.py` |
| Change the shop's name | The word `Store` in `web/index.html` and in `receipt` in `web/app.js` |
| Change colours | The `:root` line in `web/style.css` |
| Keep a copy of everything | Close the shop, then copy `database/shop.db` |
| Start again from nothing | Close the shop, then delete `database/shop.db` |

There are no keys to fill in.

## Database

`main.py` makes `database/shop.db` from [`database/schema.sql`](database/schema.sql) and `database/products.csv` the first time it starts. You don't run any SQL. The file is in `.gitignore`, so your staff and customers never reach GitHub.

```mermaid
erDiagram
    STAFF {
        text id PK
        text name
        text phone
        text address
        text role
        blob salt
        blob password
    }
    PRODUCT {
        int code PK
        text name
        text aisle
        text kind
        int stock
        int price
        int cost
        text supplier_phone
    }
    BILL {
        int number PK
        text made_at
        text customer
        text phone
        text cashier
        int total
        int cancelled
    }
    BILL_LINE {
        int bill PK
        int code PK
        text name
        int price
        int quantity
    }
    BILL ||--|{ BILL_LINE : has
    PRODUCT ||--o{ BILL_LINE : "is sold in"
```

The prices and stock in `products.csv` are sample data.

## Keeping it safe

- Passwords are stored as scrypt hashes, so nobody can read them in the database.
- The shop only answers on your own computer. Don't put it on the internet as it is.
- Ten wrong passwords lock the login for five minutes.

## Tests

```bash
python -m unittest tests.test_store
```

## Project structure

```
main.py        The web server and logins
store.py       Staff, products and bills
database/      The schema and the first products
web/           The page, the drawings and the fonts
tests/         Tests
```

## Credits

**Designed and built by [Malhar Shah](https://github.com/malharshah04).**

- Fonts: Lilita One, Figtree and Inconsolata, under the SIL Open Font License.

---

<p align="center">Made with love ❤️ by <a href="https://github.com/malharshah04">Malhar Shah</a></p>
