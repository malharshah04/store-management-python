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

## Credits

The original code names `macaw` as its author.

---

<p align="center">Made with love ❤️ by <a href="https://github.com/malharshah04">Malhar Shah</a></p>
