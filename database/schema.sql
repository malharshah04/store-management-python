-- main.py runs this file by itself the first time. Money is stored in paise (1 rupee = 100 paise).

CREATE TABLE staff (
    id        TEXT PRIMARY KEY,                 -- EMP0001
    name      TEXT NOT NULL,
    phone     TEXT NOT NULL DEFAULT '',
    address   TEXT NOT NULL DEFAULT '',
    role      TEXT NOT NULL CHECK (role IN ('Manager', 'Cashier')),
    salt      BLOB NOT NULL,
    password  BLOB NOT NULL                     -- scrypt, never the password itself
);

CREATE TABLE product (
    code      INTEGER PRIMARY KEY,
    name      TEXT NOT NULL,
    aisle     TEXT NOT NULL,                    -- Fridge, Freezer, Pantry, Basket
    kind      TEXT NOT NULL DEFAULT '',         -- Dairy, Grain
    stock     INTEGER NOT NULL CHECK (stock >= 0),
    price     INTEGER NOT NULL CHECK (price >= 0),
    cost      INTEGER,
    supplier_phone TEXT NOT NULL DEFAULT ''
);

CREATE TABLE bill (
    number    INTEGER PRIMARY KEY AUTOINCREMENT,
    made_at   TEXT NOT NULL,
    customer  TEXT NOT NULL,
    phone     TEXT NOT NULL DEFAULT '',
    cashier   TEXT NOT NULL,
    total     INTEGER NOT NULL,
    cancelled INTEGER NOT NULL DEFAULT 0
);

-- The name and price are copied, so an old bill stays right when a price changes.
CREATE TABLE bill_line (
    bill      INTEGER NOT NULL REFERENCES bill(number),
    code      INTEGER NOT NULL,
    name      TEXT NOT NULL,
    price     INTEGER NOT NULL,
    quantity  INTEGER NOT NULL CHECK (quantity > 0),
    PRIMARY KEY (bill, code)
);
