# Store Management System

A desktop program for running a shop. Admins manage stock, employees and invoices. Employees create bills for customers.

![Home screen](main.png)

## How it works

```mermaid
flowchart TD
    M[main.py] --> E[Employee login]
    M --> A[Admin login]
    E --> B[Create a bill]
    E --> F[Search old bills]
    A --> I[Manage stock]
    A --> P[Manage employees]
    A --> V[View invoices]
    B --> D[(store.db)]
    F --> D
    I --> D
    P --> D
    V --> D
```

## Libraries

Only Python's built-in libraries: `tkinter` for the windows and `sqlite3` for the database. On Ubuntu, install tkinter with `sudo apt install python3-tk`.

## Start the project

You need Python 3.8 or newer. The windows are designed for a 1366 x 768 screen.

```bash
git clone https://github.com/malharshah04/semester-4-miniproject-py.git
cd semester-4-miniproject-py
python main.py
```

| Login | Username | Password |
| :-- | :-- | :-- |
| Admin | `EMP0000` | `admin` |
| Employee | `EMP0001` | `employee` |

These are demo logins. Passwords are stored as plain text, so don't use real ones.

## Database

The SQLite database is already included at `Database/store.db`, so there is nothing to set up.

```mermaid
erDiagram
    EMPLOYEE {
        text emp_id PK
        text name
        text contact_num
        text address
        text aadhar_num
        text password
        text designation
    }
    RAW_INVENTORY {
        int product_id PK
        text product_name
        text product_cat
        text product_subcat
        int stock
        real mrp
        real cost_price
        text vendor_phn
    }
    BILL {
        text bill_no PK
        text date
        text customer_name
        text customer_no
        text bill_details
    }
```

### Where the database goes

Keep `store.db` in the `Database` folder and run `python main.py` from the project folder, because the code looks for `./Database/store.db`. There is no server, user or password to set.

### Full schema

These are all the tables. You don't need to paste this anywhere, because `Database/store.db` already has them.

<details>
<summary>Show the SQL</summary>

```sql
CREATE TABLE "bill" (
	"bill_no"	TEXT NOT NULL,
	"date"	TEXT NOT NULL,
	"customer_name"	TEXT NOT NULL,
	"customer_no"	TEXT NOT NULL,
	"bill_details"	TEXT,
	PRIMARY KEY("bill_no")
);

CREATE TABLE inventory (product_id INTEGER PRIMARY KEY AUTOINCREMENT, product_name TEXT, product_cat TEXT, product_subcat TEXT, stock INTEGER, cp REAL, sp REAL, totalcp REAL, totalsp REAL, assumed_profit INTEGER, vendor TEXT, vendor_phoneno INTEGER);

CREATE TABLE raw_inventory (product_id INTEGER PRIMARY KEY UNIQUE NOT NULL, product_name TEXT, product_cat TEXT, product_subcat TEXT, stock INTEGER, mrp REAL, cost_price REAL, vendor_phn TEXT);

CREATE TABLE employee (emp_id TEXT NOT NULL, name TEXT NOT NULL, contact_num TEXT, address TEXT, aadhar_num TEXT, password TEXT NOT NULL, designation TEXT, PRIMARY KEY (emp_id));
```

</details>

## Credits

The original code names `macaw` as its author.

---

<p align="center">Made with love ❤️ by <a href="https://github.com/malharshah04">Malhar Shah</a></p>
