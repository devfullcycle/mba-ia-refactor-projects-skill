# Refactoring playbook (Phase 3)

Each transformation `T-NN` fixes the anti-pattern `AP-NN` with the same number in the catalog.

## Contents

- How to use
- CRITICAL: T-01 parameterized queries · T-02 environment config · T-03 safe serialization · T-04 password hashing · T-05 real authentication · T-06 split the God Class
- HIGH: T-07 move logic to the right layer · T-08 dependency injection · T-09 secure configuration
- MEDIUM: T-10 eliminate N+1 · T-11 central validation · T-12 centralized errors · T-13 remove duplication · T-14 transaction · T-15 update APIs
- LOW: T-16 constants · T-17 names · T-18 dead code · T-19 logging · T-20 simplify conditionals

## How to use

- The examples use Python/Flask or Node.js/Express and a fictitious domain. **Copy the idea, not the code:** adapt it to the project's language, libraries and names.
- The library APIs in the examples may not match the project's version. Use the ones confirmed in Context7.
- Apply only the transformations that have a matching finding in the approved report.
- Items marked **Contract** change what the client sees and must be listed under `Contract changes` in the report.

---

## CRITICAL

### T-01: Parameterized queries

**Before**
```python
def find_by_name(db, name):
    return db.execute("SELECT * FROM books WHERE name = '" + name + "'").fetchall()
```

**After**
```python
def find_by_name(db, name):
    return db.execute("SELECT id, name FROM books WHERE name = ?", (name,)).fetchall()
```

Optional filters: build only the structure; values always go as parameters.

```python
def search(db, term=None, max_price=None):
    clauses, params = [], []
    if term:
        clauses.append("name LIKE ?")
        params.append(f"%{term}%")
    if max_price is not None:
        clauses.append("price <= ?")
        params.append(max_price)
    where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
    return db.execute(f"SELECT id, name, price FROM books{where}", params).fetchall()
```

- The placeholder varies by driver: `?`, `%s`, `$1`, `:name`.
- Column names and sort directions do not accept placeholders: choose them from a fixed list.
- **Contract:** an endpoint that runs SQL or code it receives has no safe version. Remove it.

### T-02: Configuration through environment variables

**Before**
```javascript
const config = { dbPass: "r3al-passw0rd", gatewayKey: "pk_live_abc", port: 3000 };
```

**After**
```javascript
function loadConfig(env = process.env) {
    const required = ["DB_PASS", "GATEWAY_KEY"];
    const missing = required.filter((name) => !env[name]);
    if (missing.length > 0 && env.NODE_ENV === "production") {
        throw new Error(`Missing environment variables: ${missing.join(", ")}`);
    }
    return {
        dbPass: env.DB_PASS,
        gatewayKey: env.GATEWAY_KEY,
        port: Number(env.PORT) || 3000,
    };
}
```

**Load the `.env` file.** Reading `process.env` or `os.environ` does not read the file. Unless the framework or the start command already does it, load it in the entry point, before the config is read:

```javascript
const fs = require("node:fs");
const path = require("node:path");

const envFile = path.join(__dirname, ".env");
if (fs.existsSync(envFile)) process.loadEnvFile(envFile);
```

```python
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).with_name(".env"))
```

- Point to the project root, where `.env.example` is: adjust the path if the entry point is in a subdirectory such as `src/`.
- `process.loadEnvFile` requires Node.js 20.12 or later; in older versions, use the `dotenv` package. In Python, add `python-dotenv` to the manifest, pinned like the other dependencies.
- The file is optional, and variables already set in the environment take precedence over it. Both examples behave this way.
- Explain in the project's README how to create `.env` from `.env.example`.
- In development, a missing signing key can be generated at startup (`secrets.token_hex(32)`), with a warning in the log.
- Create `.env.example` with names only and confirm that `.env` is in `.gitignore`.
- Warn the user: secrets that were ever in Git remain in its history and must be rotated.

### T-03: Safe serialization

**Before**
```python
def reader_to_dict(reader):
    return {"id": reader["id"], "name": reader["name"], "password": reader["password"]}
```

**After**
```python
PUBLIC_READER_FIELDS = ("id", "name")

def serialize_reader(reader):
    return {field: reader[field] for field in PUBLIC_READER_FIELDS}
```

- List the allowed fields instead of removing the forbidden ones: a new field does not leak by oversight.
- In logs, record identifiers, never the sensitive data. If the card is needed, only the last 4 digits.
- **Contract:** the sensitive field leaves the response. The others remain.

### T-04: Proper password hashing

**Before**
```python
import hashlib

def hash_password(raw):
    return hashlib.md5(raw.encode()).hexdigest()
```

**After**
```python
from werkzeug.security import check_password_hash, generate_password_hash

def hash_password(raw):
    return generate_password_hash(raw)

def verify_password(stored, raw):
    return check_password_hash(stored, raw)
```

Node.js, with no new dependency:

```javascript
const crypto = require("node:crypto");

function hashPassword(raw) {
    const salt = crypto.randomBytes(16).toString("hex");
    return `${salt}:${crypto.scryptSync(raw, salt, 64).toString("hex")}`;
}

function verifyPassword(stored, raw) {
    const [salt, hash] = stored.split(":");
    const expected = Buffer.from(hash, "hex");
    return crypto.timingSafeEqual(expected, crypto.scryptSync(raw, salt, 64));
}
```

- Some Python builds lack `hashlib.scrypt`, Werkzeug's default, and raise `AttributeError`. In that case, use `generate_password_hash(raw, method="pbkdf2:sha256")`. Verification does not change.
- Login now fetches the user by email and verifies the password in code, not in the `WHERE`.
- **Existing records:** identify the format. If the old value matches at login, store the new hash. Update the seeds too.
- Check that the column fits the new length.

### T-05: Real authentication

**Before**
```python
def login_response(user):
    return {"token": "fake-token-" + str(user["id"])}
```

**After**
```python
from functools import wraps

from flask import current_app, g, jsonify, request
from itsdangerous import BadSignature, URLSafeTimedSerializer

TOKEN_MAX_AGE_SECONDS = 3600

def _serializer():
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt="auth")

def create_token(user):
    return _serializer().dumps({"id": user["id"], "role": user["role"]})

def require_role(*roles):
    def decorator(handler):
        @wraps(handler)
        def wrapper(*args, **kwargs):
            token = request.headers.get("Authorization", "").removeprefix("Bearer ")
            try:
                g.user = _serializer().loads(token, max_age=TOKEN_MAX_AGE_SECONDS)
            except BadSignature:
                return jsonify({"error": "Not authenticated"}), 401
            if roles and g.user["role"] not in roles:
                return jsonify({"error": "Access denied"}), 403
            return handler(*args, **kwargs)
        return wrapper
    return decorator
```

- `itsdangerous` already ships with Flask. In other stacks, use the JWT or session library recommended by the framework.
- `removeprefix` requires Python 3.9 or later.
- Ignore a `role` sent by anyone who is not an administrator.
- **Contract:** replacing the fake token with a signed one keeps the response format. Requiring the token does change the contract: apply it only to the approved routes, starting with administrative and destructive ones. Make sure there is a way to create the first administrator.

### T-06: Split the God Class

**Before**
```javascript
class Manager {
    constructor() { this.db = openDatabase(); }
    setupRoutes(app) {
        app.get("/books/:id", (req, res) => {
            this.db.get("SELECT * FROM books WHERE id = ?", [req.params.id], (err, book) => {
                if (!book) return res.status(404).json({ error: "Book not found" });
                res.json(book);
            });
        });
    }
}
```

**After**
```javascript
// models/book.model.js: data only
class BookModel {
    constructor(db) { this.db = db; }
    findById(id) {
        return this.db.get("SELECT id, title FROM books WHERE id = ?", [id]);
    }
}

// controllers/book.controller.js: flow only
class BookController {
    constructor(bookModel) { this.bookModel = bookModel; }
    show = async (req, res) => {
        const book = await this.bookModel.findById(req.params.id);
        if (!book) return res.status(404).json({ error: "Book not found" });
        res.json(book);
    };
}

// routes/book.routes.js: binding only
function registerBookRoutes(app, controller, asyncHandler) {
    app.get("/books/:id", asyncHandler(controller.show));
}

// app.js: assembles everything
function buildApp({ express, db, asyncHandler }) {
    const app = express();
    registerBookRoutes(app, new BookController(new BookModel(db)), asyncHandler);
    return app;
}
```

- Extract one domain at a time, in the order model → controller → route, and test before the next one.
- Here `db.get` returns a Promise. For a callback-based driver, create a single adapter with `util.promisify`.
- `asyncHandler` is in T-12.

---

## HIGH

### T-07: Move logic to the right layer

**Business rules: before**
```python
def close_invoice(request, db):
    items = request.get_json()["items"]
    total = sum(i["price"] * i["qty"] for i in items)
    if total > 1000:
        total = total * 0.9
    db.execute("INSERT INTO invoices (total) VALUES (?)", (total,))
    print("EMAIL: invoice created")
    return {"total": total}, 201
```

**Business rules: after**
```python
DISCOUNT_THRESHOLD = 1000
DISCOUNT_RATE = 0.10

def calculate_total(items):
    subtotal = sum(item["price"] * item["qty"] for item in items)
    if subtotal > DISCOUNT_THRESHOLD:
        return subtotal * (1 - DISCOUNT_RATE)
    return subtotal

class InvoiceService:
    def __init__(self, invoice_model, notifier):
        self.invoice_model = invoice_model
        self.notifier = notifier

    def close(self, items):
        total = calculate_total(items)
        invoice_id = self.invoice_model.create(total)
        self.notifier.invoice_created(invoice_id)
        return {"total": total}

class InvoiceController:
    def __init__(self, service):
        self.service = service

    def close(self, payload):
        return self.service.close(payload["items"]), 201
```

**Data access: before**
```python
def register_book_routes(app, db):
    @app.get("/books/available")
    def available_books():
        rows = db.execute("SELECT id, title FROM books WHERE stock > 0").fetchall()
        return {"books": [dict(row) for row in rows]}
```

**Data access: after**
```python
class BookModel:
    def __init__(self, db):
        self.db = db

    def find_available(self):
        return self.db.execute("SELECT id, title FROM books WHERE stock > 0").fetchall()

class BookController:
    def __init__(self, book_model):
        self.book_model = book_model

    def available(self):
        return {"books": [dict(row) for row in self.book_model.find_available()]}

def register_book_routes(app, controller):
    app.add_url_rule("/books/available", "available_books", controller.available)
```

- With an ORM the move is the same: `Book.query...` or `session.execute(...)` goes into a model method named after what it returns.
- A model that builds responses goes the other way: it returns data or raises a domain error, and the controller or error handler (T-12) picks the status.
- Move the rule without changing the result, including rounding and boundaries (`>` or `>=`). If the rule looks wrong, report it instead of silently fixing it.

### T-08: Dependency injection instead of global state

**Before**
```python
import sqlite3

connection = None

def get_db():
    global connection
    if connection is None:
        connection = sqlite3.connect("app.db", check_same_thread=False)
    return connection
```

**After**
```python
import sqlite3

from flask import current_app, g

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DB_PATH"])
        g.db.row_factory = sqlite3.Row
    return g.db

def close_db(_error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()

def init_app(app):
    app.teardown_appcontext(close_db)

class BookModel:
    def __init__(self, db_provider):
        self._db = db_provider

    def count(self):
        return self._db().execute("SELECT COUNT(*) FROM books").fetchone()[0]
```

- Use one connection per request or a pool; in the entry point, `BookModel(get_db)`.
- **`:memory:` database:** each new connection creates an empty database. Keep a single connection, created in the entry point and injected.
- **Branching by type (OCP):** when AP-08 reports it, replace the chain with a map such as `NOTIFIERS = {"email": send_email, "sms": send_sms}`. A new case becomes a new entry. Keep the original behavior for unknown types.
- **LSP and ISP:** prefer composition to a subclass that disables inherited behavior, and pass only the function or object the consumer uses.
- Global cache that is never read: remove it. If it is read: wrap it in a class with a size limit.

### T-09: Secure runtime configuration

**Before**
```python
from flask import Flask
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
```

**After**
```python
import os

from flask import Flask
from flask_cors import CORS

def create_app():
    app = Flask(__name__)
    origins = os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")
    CORS(app, origins=origins)
    return app

if __name__ == "__main__":
    create_app().run(
        host=os.getenv("HOST", "127.0.0.1"),
        port=int(os.getenv("PORT", "5000")),
        debug=os.getenv("FLASK_DEBUG", "0") == "1",
    )
```

- Preserve the original default port.
- **Contract:** restricting CORS or the host can block current clients and container use. List it in the report.

---

## MEDIUM

### T-10: Eliminate N+1

**Before**
```python
def list_loans(db):
    loans = db.execute("SELECT id, reader_id FROM loans").fetchall()
    result = []
    for loan in loans:
        reader = db.execute("SELECT name FROM readers WHERE id = ?", (loan["reader_id"],)).fetchone()
        result.append({"id": loan["id"], "reader": reader["name"] if reader else None})
    return result
```

**After**
```python
def list_loans(db):
    rows = db.execute(
        """
        SELECT loans.id, readers.name AS reader
        FROM loans
        LEFT JOIN readers ON readers.id = loans.reader_id
        ORDER BY loans.id
        """
    ).fetchall()
    return [{"id": row["id"], "reader": row["reader"]} for row in rows]
```

- Use `LEFT JOIN` when the original code handled a missing related record.
- In a one-to-many relationship, group the rows by parent id in memory and keep parents without children.
- With an ORM: eager loading (`joinedload`, `include`, `with`).
- Consecutive counts: a single query with `GROUP BY`, filling missing categories with 0.

### T-11: Central validation

**Before**
```javascript
function createLoan(req, res) {
    if (!req.body.bookId || !req.body.days) return res.status(400).json({ error: "Invalid data" });
    saveLoan(req.body.bookId, req.body.days.toFixed(0));
}
```

**After**
```javascript
class ValidationError extends Error {
    constructor(message) {
        super(message);
        this.status = 400;
    }
}

function parsePositiveInt(value, field) {
    if (!Number.isInteger(value) || value <= 0) {
        throw new ValidationError(`${field} must be a positive integer`);
    }
    return value;
}

function validateLoan(body) {
    const data = body ?? {};
    return {
        bookId: parsePositiveInt(data.bookId, "bookId"),
        days: parsePositiveInt(data.days, "days"),
    };
}
```

- Use the same validator for creation and update. In a partial update, validate only the fields sent.
- If the project already has a validation library (`marshmallow`, `pydantic`, `zod`, `joi`), use it.
- Keep the original messages where they exist.
- **Contract:** if clients can send a number as text (`"2"`) and that used to work, keep accepting it.

### T-12: Centralized error handling

**Before**
```python
from flask import jsonify

def get_book(model, book_id):
    try:
        return jsonify(model.find(book_id)), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500
```

**After**
```python
import logging

from flask import jsonify
from werkzeug.exceptions import HTTPException

logger = logging.getLogger(__name__)

class AppError(Exception):
    status = 400

class NotFoundError(AppError):
    status = 404

def register_error_handlers(app):
    @app.errorhandler(AppError)
    def handle_app_error(error):
        return jsonify({"error": str(error)}), error.status

    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        return jsonify({"error": error.description}), error.code

    @app.errorhandler(Exception)
    def handle_unexpected(error):
        logger.exception("Unhandled error")
        return jsonify({"error": "Internal error"}), 500
```

Express:

```javascript
const asyncHandler = (handler) => (req, res, next) =>
    Promise.resolve(handler(req, res, next)).catch(next);

function errorHandler(err, req, res, next) {
    if (res.headersSent) return next(err);
    const status = err.status ?? 500;
    if (status >= 500) console.error(err);
    res.status(status).json({ error: status >= 500 ? "Internal error" : err.message });
}
```

- In Express 4, an error in an `async` handler does not reach the middleware without `asyncHandler`. Express 5 already forwards it.
- Register `errorHandler` after all routes, with its 4 parameters.
- An error thrown inside a driver callback escapes both: convert data access to Promises first.
- Keep the keys already used in the error response (`error`, `erro`, `message`).

### T-13: Remove duplication

**Before**
```python
def list_all(loans, today):
    return [{"id": l["id"], "late": l["due"] < today and l["status"] != "returned"} for l in loans]

def list_by_reader(loans, reader_id, today):
    return [
        {"id": l["id"], "late": l["due"] < today and l["status"] != "returned"}
        for l in loans if l["reader_id"] == reader_id
    ]
```

**After**
```python
def is_late(loan, today):
    return loan["due"] < today and loan["status"] != "returned"

def serialize_loan(loan, today):
    return {"id": loan["id"], "late": is_late(loan, today)}

def list_loans(loans, today, reader_id=None):
    return [
        serialize_loan(loan, today)
        for loan in loans
        if reader_id is None or loan["reader_id"] == reader_id
    ]
```

- Before unifying, compare the copies line by line. A difference may be a bug or an intentional rule: when in doubt, preserve it and report it.
- If a correct but unused function already exists, use it.

### T-14: Transactional writes

**Before**
```python
def lend(db, book_id, reader_id):
    book = db.execute("SELECT stock FROM books WHERE id = ?", (book_id,)).fetchone()
    if book["stock"] < 1:
        raise ValueError("Out of stock")
    db.execute("INSERT INTO loans (book_id, reader_id) VALUES (?, ?)", (book_id, reader_id))
    db.commit()
    db.execute("UPDATE books SET stock = stock - 1 WHERE id = ?", (book_id,))
    db.commit()
```

**After**
```python
def lend(db, book_id, reader_id):
    with db:
        updated = db.execute(
            "UPDATE books SET stock = stock - 1 WHERE id = ? AND stock >= 1", (book_id,)
        )
        if updated.rowcount == 0:
            raise ValueError("Out of stock")
        db.execute("INSERT INTO loans (book_id, reader_id) VALUES (?, ?)", (book_id, reader_id))
```

- In Python's `sqlite3`, `with db` commits at the end and rolls back on an exception. In other stacks, use the equivalent feature of the driver or ORM.
- The stock condition lives in the `UPDATE` itself, which prevents overselling under concurrent requests.
- **Single shared connection (common in Node.js with SQLite):** two requests can mix statements in the same transaction. Queue the transactions or use one connection for each.
- Do not make slow external calls inside the transaction.
- Deletion with dependents: choose between blocking, cascading or deactivating. If financial history could be deleted, ask the user. In SQLite, foreign keys are only enforced with `PRAGMA foreign_keys = ON` on each connection.

### T-15: Update deprecated APIs

**Before**
```python
from datetime import datetime

def find_book(Book, book_id):
    return Book.query.get(book_id)

def now():
    return datetime.utcnow()
```

**After**
```python
from datetime import datetime, timezone

def find_book(db, Book, book_id):
    return db.session.get(Book, book_id)

def utc_now():
    return datetime.now(timezone.utc).replace(tzinfo=None)
```

- `replace(tzinfo=None)` keeps dates without a time zone, compatible with those already stored and with the response format. Comparing dates with and without a time zone raises `TypeError`.
- In a column's `default=`, pass the function (`default=utc_now`), not its result.
- If the change requires upgrading a dependency, tell the user first.

---

## LOW

### T-16: Named constants

**Before**
```javascript
const fee = (days) => (days > 30 ? days * 0.5 : days * 0.2);
```

**After**
```javascript
const LONG_DELAY_DAYS = 30;
const LONG_DELAY_DAILY_FEE = 0.5;
const STANDARD_DAILY_FEE = 0.2;

function calculateFee(days) {
    const dailyFee = days > LONG_DELAY_DAYS ? LONG_DELAY_DAILY_FEE : STANDARD_DAILY_FEE;
    return days * dailyFee;
}
```

- The name explains the meaning, not the value: `LONG_DELAY_DAYS`, never `THIRTY`.
- Repeated statuses and roles become an enum or a single constant, used in both validation and business rules.

### T-17: Descriptive names

**Before**
```javascript
function register(req) {
    const u = req.body.usr;
    const e = req.body.eml;
    return { u, e };
}
```

**After**
```javascript
function register(req) {
    const { usr: userName, eml: email } = req.body;
    return { userName, email };
}
```

- Translate the names on input and keep the JSON fields (`usr`, `eml`), which are part of the contract. If the returned object becomes the response, its keys are too.

### T-18: Remove dead code

**Before**
```python
import json
import os
import sys

def db_path():
    return os.getenv("DB_PATH", "app.db")
```

**After**
```python
import os

def db_path():
    return os.getenv("DB_PATH", "app.db")
```

- Search for the name across the whole project before deleting, including tests, scripts and use by string.
- Unused dependency: remove it from the manifest and lockfile through the package manager, then reinstall and start the application.

### T-19: Structured logging

**Before**
```python
def on_created(reader):
    print("Reader created: " + reader["email"])
```

**After**
```python
import logging

logger = logging.getLogger(__name__)

def on_created(reader):
    logger.info("Reader created: id=%s", reader["id"])
```

- Configure level and format once, in the entry point.
- In Node.js, use the logger already installed. If there is none, a small `logger` module over `console` avoids a new dependency.
- A `print` that simulates sending an email or SMS is not logging: it becomes an injected notifier (T-07).

### T-20: Simplify conditionals

**Before**
```python
def is_late(loan, today):
    if loan["due"]:
        if loan["due"] < today:
            if loan["status"] != "returned":
                return True
            else:
                return False
        else:
            return False
    else:
        return False
```

**After**
```python
def is_late(loan, today):
    if not loan["due"] or loan["status"] == "returned":
        return False
    return loan["due"] < today
```

- Preserve the return type: `return a and b` can return `None` or text instead of a boolean and change the JSON.
