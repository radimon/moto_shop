# Moto Shop — Motorcycle Parts Store & Maintenance Tracker

A three-tier web application that helps motorcycle owners find parts that actually fit their bike, order them online, and keep a record of every service.

Course project · Department of Computer Science and Engineering, National Chung Hsing University (Fall 2026) · Team 5

**Register your bike → see only compatible parts → place an order → admin ships it → log the service**

| | |
|---|---|
| **Stack** | HTML / CSS / JavaScript (Bootstrap 5) · Python FastAPI · MariaDB (InnoDB) |
| **Scale** | 16 tables · 19 foreign keys · 32 REST endpoints · 14 pages |
| **Highlights** | Transactional checkout with row locks · JWT + role-based access · Email verification · Order status state machine · Live order sync (polling) · Index tuning verified with EXPLAIN on 100k orders |

---

## Features

| Module | What it does |
|---|---|
| Accounts | Sign up with password-strength rules, verify email with a 6-digit code (Gmail SMTP), log in with JWT; customer and admin roles |
| My Garage | Register one or more motorcycles (brand, model, plate number) |
| Parts Catalog | Filter by compatible model, category, manufacturer, or keyword; paginated |
| Favorites & Reviews | Save parts; rate and review them (one review per user per part) |
| Cart & Orders | Checkout runs in a single transaction that locks stock, so the last item can never be sold twice |
| Maintenance Log | Record date, mileage, replaced parts, and cost; dates cannot be in the future, mileage cannot go backwards, and every part must fit the bike |
| Admin Panel | Manage parts, prices, and stock; filter orders by status and move them through `pending → paid → shipped → completed` (cancel restocks automatically) |
| Live Sync | Order pages poll every 5 seconds, so a status change made by the admin appears on the customer's screen without a refresh; polling pauses in background tabs and stops when the page is left |

## Architecture

![System architecture](docs/architecture_en.png)

| Tier | Technology | Responsibility |
|---|---|---|
| Presentation | HTML, CSS, JavaScript, Bootstrap 5 | 14 pages; calls the API with `fetch`; JWT stored in `localStorage` |
| Application | Python, FastAPI, Uvicorn | 32 REST endpoints, validation, auth, business rules, transactions; also serves the frontend |
| Data | MariaDB 13 (InnoDB, utf8mb4) | Foreign keys, unique constraints, indexes, row-level locking |

The frontend never touches the database. Because the backend serves both the pages and the API from one origin, the site works unchanged from `localhost`, a LAN IP, or a public Cloudflare Tunnel URL.

## Database Design

![ERD](docs/ERD.png)

16 tables in four groups. Full DDL: [`database/schema.sql`](database/schema.sql) · Seed data: [`database/seed.sql`](database/seed.sql)

| Group | Tables |
|---|---|
| Accounts | `Users`, `Email_verifications` |
| Vehicles | `Brands`, `Motorcycle_models`, `User_vehicles` |
| Parts | `Manufacturers`, `Categories`, `Parts`, `Part_fitments`, `Favorites`, `Reviews` |
| Orders & maintenance | `Orders`, `Order_items`, `Maintenance_records`, `Maintenance_items`, `Service_types` |

Key design decisions:

- **Junction tables for M:N** (`Part_fitments`, `Favorites`, `Order_items`) with composite primary keys.
- **Price snapshot:** `Order_items.unit_price` stores the price at checkout, so later price changes never alter past orders.
- **No cascading deletes on purpose:** all foreign keys use `NO ACTION`. Orders and service records are history, so the API refuses (409) to delete a part or vehicle that is still referenced and suggests an alternative (e.g. set stock to 0).
- **Normalized to 3NF**, with the price snapshot and stored totals as deliberate, documented exceptions.

## Performance

Measured on MariaDB 13 with 100,004 generated orders ([`database/perf/`](database/perf)):

| Query | Plan (before → after) | Rows read | Time |
|---|---|---|---|
| Admin: filter orders by status | `ALL → ref` with new index `(order_status, created_at)` | ~100,000 → 3,057 | 86.4 → 7.3 ms (~12×) |
| Login: find user by email | `ALL → const` via `UNIQUE(email)` | 2,002 → 1 | 1.02 → 0.26 ms (~4×) |
| Customer: list own orders | `index → ref` via the foreign-key index | 96,146 → 54 | 101.0 → 0.75 ms (~134×) |

Full EXPLAIN screenshots and analysis: [`docs/performance_security_report.pdf`](docs/performance_security_report.pdf) (Traditional Chinese).

## Security

- **SQL injection:** every query is parameterized (`%s` placeholders via PyMySQL).
- **Passwords:** bcrypt with per-password salt; at least 8 characters with 3 of 4 character classes, checked on both client and server.
- **Auth:** JWT (HS256, 120-minute expiry). Missing or invalid tokens return 401; customers calling admin endpoints get 403; users can only access their own vehicles, orders, and records.
- **Account enumeration:** login and resend-code return the same message whether or not an email exists.
- **Secrets:** database password, JWT secret, and Gmail App Password live only in `backend/.env`, which is git-ignored.

## API

32 endpoints in 8 modules (Auth, Catalog, Admin, Garage, Favorites, Reviews, Orders, Maintenance) plus a health check. A few examples:

| Method | Endpoint | Access | Description |
|---|---|---|---|
| `POST` | `/api/auth/login` | Public | Log in and receive a JWT |
| `GET` | `/api/parts?model_id=3&page=1` | Public | Parts compatible with a model, paginated |
| `POST` | `/api/orders` | Customer | Create an order (transaction + `SELECT … FOR UPDATE`) |
| `PATCH` | `/api/orders/{id}/status` | Admin | Advance or cancel an order |
| `POST` | `/api/vehicles/{id}/maintenance` | Customer | Add a service record |

- Full specification with real request/response examples: [`docs/api_doc.md`](docs/api_doc.md) (Traditional Chinese)
- Interactive docs (Swagger UI) once the backend is running: `http://localhost:8000/docs`

## Getting Started

### Prerequisites

- Python 3.11+
- MariaDB 10.6+
- A SQL client such as HeidiSQL (optional)

### 1. Database

From the repository root, in the MariaDB client:

```sql
CREATE DATABASE moto_shop CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE moto_shop;
SOURCE database/schema.sql;
SOURCE database/seed.sql;
```

(Or open the two files in HeidiSQL and run them in order.)

> **macOS / Linux:** the SQL uses mixed-case table names (`Orders`). Add `lower_case_table_names=1` under `[mysqld]` in the MariaDB config and restart MariaDB **before** creating the database. Windows needs no change.

### 2. Backend

```bash
cd backend
python -m venv .venv

# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env        # Windows: copy .env.example .env
```

Edit `.env`:

| Key | Notes |
|---|---|
| `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME` | Database connection. A dedicated user with rights on `moto_shop` only is recommended over `root` |
| `JWT_SECRET` | Generate with `python -c "import secrets; print(secrets.token_hex(32))"` |
| `JWT_EXPIRE_MINUTES` | Default 120 |
| `SMTP_USER`, `SMTP_PASSWORD` | Optional. Leave empty in development and verification codes are printed in the backend terminal as `[DEV] Verification code for ...`. For real email, use a Gmail address and a 16-character [App Password](https://myaccount.google.com/apppasswords) (requires 2-Step Verification) |

### 3. Run

```bash
uvicorn main:app --host 0.0.0.0 --port 8000
```

| URL | |
|---|---|
| `http://localhost:8000` | The website (served by the backend) |
| `http://localhost:8000/docs` | Swagger UI |
| `http://localhost:8000/api/health` | Health check: `{"status": "ok", "database": "connected", "tables": 16, ...}` |

### 4. Access from other devices (optional)

```bash
cloudflared tunnel --url http://localhost:8000
```

This prints a temporary `https://xxxx.trycloudflare.com` URL that phones and other computers can open. No router or firewall changes are needed. The URL changes on every run.

### Demo accounts (from `seed.sql`)

| Role | Email | Password |
|---|---|---|
| Admin | `admin@example.com` | `Admin@1234` |
| Customer | `edwin@example.com` | `Edwin@2026` |

Both are already email-verified. To see live sync, log in as the customer in one window and as the admin in another (or an incognito window), place an order, then mark it as paid from the admin panel.

## Repository Structure

```
moto_shop/
├── backend/
│   ├── main.py            App entry: CORS, routers, serves the frontend
│   ├── db.py              Connection and transaction helpers
│   ├── security.py        bcrypt, JWT, role checks
│   ├── email_sender.py    Gmail SMTP
│   ├── routers/           auth, catalog, garage, favorites, reviews, orders, maintenance, admin
│   └── .env.example
├── frontend/
│   ├── *.html             14 pages
│   ├── css/style.css
│   └── js/                config.js (API base), api.js, ui.js (shared UI + polling), one script per page
├── database/
│   ├── schema.sql         DDL (16 tables, FKs, indexes)
│   ├── seed.sql           Sample data and demo accounts
│   └── perf/              Bulk data, EXPLAIN before/after, cleanup
└── docs/                  Design spec, API spec, performance & security report, ERD, diagrams, Gantt chart
```

## Documentation

| Document | Content |
|---|---|
| [`docs/design_spec.pdf`](docs/design_spec.pdf) | System & database design specification: WBS, architecture, ERD, data dictionary, delete rules, 3NF |
| [`docs/api_doc.md`](docs/api_doc.md) | All 32 endpoints with real request/response examples |
| [`docs/performance_security_report.pdf`](docs/performance_security_report.pdf) | Index tuning (EXPLAIN), SQL injection, bcrypt, 401/403 tests |
| [`docs/project_plan_v3.pdf`](docs/project_plan_v3.pdf) | Original project plan (Nov 12, 2026) |

The documents are written in Traditional Chinese.

## Timeline

![Gantt chart](docs/gantt.png)

| Milestone | Date |
|---|---|
| Project plan submitted | Nov 12, 2026 |
| Core features complete | Dec 4, 2026 |
| Final demo | Dec 22, 2026 |

## Team

| Member | Role |
|---|---|
| 梁仲龍 | Team lead · Frontend lead (UI design, pages, integration) |
| 黃冠穎 Edwin Huang | Database design · Backend core (API, auth, transactions) · System integration · Performance & security testing |
| 謝國瑋 | Requirements & feature ideas · System testing |
| 邱恩哲 | Requirements & feature ideas · System testing |
