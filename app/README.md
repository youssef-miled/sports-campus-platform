# Sports Campus Platform

Booking of padel courts and football fields, cafeteria pre-ordering, player matchmaking and
administration of a sports campus. Mini-project of the course *Software Design and Architecture* (HIDE).

## Architecture
Layered architecture (Presentation, Business, Persistence, Data) inside one Django application,
deployed as 3-tier (browser, Django/Gunicorn server, PostgreSQL). See `docs/` for the class, component,
deployment and sequence diagrams.

Each Django app is one component of the component diagram, and each app follows the same layers:

| Layer | File | Role |
|---|---|---|
| Presentation | `views.py` + `templates/` | Pages. Calls only the services. |
| Business | `services.py` | The rules and use cases (interfaces IBooking, IOrdering, ...). |
| Persistence | `models.py` | Django ORM models (the entities of the class diagram). |
| Data | PostgreSQL (SQLite in development) | Storage. |

Apps: `accounts`, `booking`, `fnb_ordering`, `matchmaking`, `administration`, `notification`.

## Functional requirements implemented
| Requirement | App | Main use cases |
|---|---|---|
| Facility Booking | `booking` | List free slots, book (no double booking), cancel, price by peak/off-peak |
| F&B Pre-Ordering | `fnb_ordering` | Order with pickup time, state tracking PLACED > IN_PREPARATION > READY > PICKED_UP |
| Player Matchmaking | `matchmaking` | Open a lobby on a booking, join, leave, suggestions by sport and level |
| Admin Management | `administration` | Revenue analytics, peak hour utilization, maintenance logs |
| Accounts (supporting) | `accounts` | Register, log in (hashed passwords), roles |

## Design patterns
1. **Strategy** - `booking/pricing.py`: `PricingStrategy`, `PeakPricing`, `OffPeakPricing`; used by `Court.calculate_rental_price()`.
2. **Observer** - `fnb_ordering/observers.py` (`OrderObserver`), `Order` is the subject (`attach`, `notify`),
   `notification/services.py` (`NotificationService`) is the observer, attached in `notification/apps.py`.

## Run it
```bash
python -m venv venv
venv\Scripts\activate            # Windows   (Linux/Mac: source venv/bin/activate)
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo       # demo accounts, courts, slots, menu
python manage.py runserver
```
Open http://127.0.0.1:8000

| Role | Email | Password |
|---|---|---|
| Administrator | admin@campus.tn | Admin1234 |
| F&B staff | staff@campus.tn | Staff1234 |
| Player (beginner) | ali@campus.tn | Player123 |
| Player (intermediate) | sara@campus.tn | Player123 |
| Player (advanced) | omar@campus.tn | Player123 |

## Run the tests
```bash
python manage.py test
```

## PostgreSQL (deployment)
```bash
pip install "psycopg[binary]"
set POSTGRES_DB=sports_campus_db  &  set POSTGRES_USER=postgres  &  set POSTGRES_PASSWORD=...
python manage.py migrate
gunicorn sports_campus.wsgi
```
