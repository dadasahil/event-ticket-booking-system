# Event Ticket Booking System

A full-stack application for discovering events, booking tickets, and managing event inventory. The existing project now includes a FastAPI API, SQLAlchemy models and Alembic migrations, JWT authentication, event and booking workflows, a React customer interface, and an administrator dashboard.

## Problem statement

Event attendees need one place to find upcoming events, compare ticket availability and prices, reserve seats, and review or cancel eligible bookings. Event administrators need protected tools to publish and update events while keeping seat counts consistent with confirmed bookings.

## Features

- Public event discovery, filtering, search, and event details.
- Account registration and sign-in with Argon2id password hashing and short-lived JWT access tokens.
- Authenticated booking history and cancellation of eligible bookings.
- Conditional inventory updates to protect seat availability during concurrent booking requests.
- Admin-only event creation, editing, deletion when no booking history exists, and seat additions.
- Admin-only JPEG, PNG, and WebP event poster uploads, with image previews and official ticket page links.
- Seventeen fictional upcoming sample listings across Music, Conference, Sports, Theatre, and Film, with photographic posters.
- Admin dashboard with database-backed event, booking, and availability totals.
- Versioned database schema changes managed by Alembic.

## Technology stack

| Area | Technologies |
| --- | --- |
| Frontend | React 18, JavaScript, HTML5, CSS3, React Router, Tailwind CSS, Vite |
| Backend | Python, FastAPI, Pydantic, SQLAlchemy |
| Database | PostgreSQL |
| Migrations | Alembic |
| Tests | Pytest, Vitest, React Testing Library |
| Version control | Git |

Public repository: [dadasahil/event-ticket-booking-system](https://github.com/dadasahil/event-ticket-booking-system) (`main`). Deployment is outside this local assessment verification.

## Architecture overview

The React application calls the `/api` routes exposed by FastAPI. API handlers validate requests with Pydantic schemas and delegate data work through services and repositories. SQLAlchemy sessions connect to PostgreSQL using environment settings. Alembic owns schema changes; the application does not create tables during normal startup. The frontend separates page views, reusable components, authentication hooks, and API services.

## Project structure

```text
ticket_Event/
├── backend/
│   ├── app/
│   │   ├── api/           # HTTP routes
│   │   ├── core/           # Authentication configuration and security helpers
│   │   ├── db/            # Database URL, engine, session, and declarative base
│   │   ├── models/        # SQLAlchemy User, Event, and Booking models
│   │   ├── repositories/ # Database query layer
│   │   ├── schemas/       # Request and response schemas
│   │   └── services/      # Application use cases
│   ├── tests/             # Backend automated tests
│   ├── scripts/           # Explicit local maintenance commands, including demo event seeding
│   ├── static/            # Original demo poster art and local poster upload storage
│   ├── alembic/           # Versioned database migration scripts
│   ├── alembic.ini        # Alembic paths and logging (no credentials)
│   ├── .env.example       # Safe template for local database settings
│   ├── main.py            # FastAPI application entry point
│   └── requirements.txt   # Python dependencies
├── docs/
│   └── screenshots/       # Sign-in and sign-out screen captures
├── frontend/
│   ├── src/
│   │   ├── components/    # Shared layout, auth frame, route guards, and UI
│   │   ├── hooks/         # Authentication state and reusable hooks
│   │   ├── pages/         # Customer and administrator screens, including sign-in/out
│   │   ├── services/      # API clients for each feature area
│   │   ├── App.jsx        # Route table
│   │   ├── index.css      # Tailwind directives and global styles
│   │   └── main.jsx       # React browser entry point
│   ├── index.html
│   ├── package.json
│   ├── postcss.config.js
│   ├── tailwind.config.js
│   └── vite.config.js
└── prompts/               # Save complete AI conversation histories here
```

## Requirements

- Python 3.10 or newer
- Node.js 20.19+ or 22.12+ and npm

## Run the backend

From the project root, create and activate a virtual environment, install dependencies, and start the API:

```powershell
cd backend
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
uvicorn main:app --reload
```

Before using migrations, create a PostgreSQL database and a local database user. For example, connect to PostgreSQL as an administrator with `psql -U postgres`, then run:

```sql
-- Run this only if the ticket_app role does not already exist.
CREATE ROLE ticket_app WITH LOGIN PASSWORD 'choose-a-local-password';

-- Create these only if they do not already exist.
CREATE DATABASE ticket_booking OWNER ticket_app;
CREATE DATABASE ticket_booking_test OWNER ticket_app;
```

Update `backend/.env` with the database values. Keep `.env` private; it is excluded by `.gitignore`. The backend loads this file relative to the backend source, so FastAPI and Alembic find the same settings even when commands start from another working directory. `DB_HOST` and `DB_PORT` default to `127.0.0.1` and `5432` if omitted. The example uses placeholder credentials and is safe to commit. Passwords containing URL-special characters are handled safely by the SQLAlchemy URL builder.

### Database environment variables and precedence

`DATABASE_URL` is optional and takes precedence whenever it is non-empty. It must be a PostgreSQL URL; the application normalizes its driver to `postgresql+psycopg` for psycopg 3. Put cloud TLS settings such as `?sslmode=require` in this URL. When `DATABASE_URL` is absent or empty, the application builds a URL from `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, and `DB_PASSWORD`; `DB_HOST` and `DB_PORT` have the local defaults above. `DB_SSLMODE` is optional in this fallback mode and is added as the PostgreSQL `sslmode` query option when set. `DB_SSLMODE` does not override or alter a non-empty `DATABASE_URL`. FastAPI and Alembic call the same configuration function. Never commit `.env` or print its values.

### Start the app with local PostgreSQL on Windows

The local `.env` may also contain a cloud `DATABASE_URL`. To make sure local development uses the local PostgreSQL database instead, open one PowerShell terminal in `backend/` and run:

```powershell
.\start_local.ps1
```

This command deliberately clears `DATABASE_URL` for that API process, checks that the resolved target is the local `ticket_booking` database, and starts FastAPI on port `8002`. It creates a private local JWT signing key the first time it runs; that key is ignored by Git and is never printed. The configured `DB_*` values in `backend/.env` must point to your local PostgreSQL server. The general `uvicorn main:app --reload` command above uses Uvicorn's default port `8000`; use the startup script when you need the documented local PostgreSQL app on `8002`.

In a second terminal, start the frontend on its configured local port:

```powershell
cd frontend
npm run dev -- --host 127.0.0.1 --port 5175 --strictPort
```

Open `http://127.0.0.1:5175`. `frontend/.env.local` should set `VITE_API_BASE_URL=http://127.0.0.1:8002/api`. The backend allows this local origin. Sign in with the password used when the account was registered; PostgreSQL's login password is separate unless you chose to reuse it.

The SQLAlchemy engine is created lazily, so the basic health endpoint can start without connecting to PostgreSQL. Tables are not created automatically during application startup. Use `/api/health/db` when you need a read-only connectivity check.

## Database migrations

Alembic records schema changes as versioned Python migration scripts. This gives the team a reviewable history and lets developers upgrade or downgrade database schemas in a controlled way. The initial migration creates the User, Event, and Booking tables; later migrations constrain user roles and booking statuses and add optional poster and official ticket page links while preserving existing records. The Event model also retains its existing `organizer_id` relationship and optional `description` field.

Run commands from the backend directory. First create the local settings file and install dependencies if you have not already done so:

```powershell
cd backend
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
python -m pip install -r requirements.txt
```

Edit `.env` with the PostgreSQL database name, user, password, host, and port, then apply all migrations:

```powershell
alembic upgrade head
```

After applying the current migrations and changing SQLAlchemy models, create a new migration, review the generated file, and apply it:

```powershell
alembic revision --autogenerate -m "describe the schema change"
alembic upgrade head
```

Inspect the migration history and the current database revision with:

```powershell
alembic history --verbose
alembic current
```

Revert one migration with:

```powershell
alembic downgrade -1
```

The latest event-media migration is additive on upgrade. Downgrading it removes the `poster_url` and `official_url` columns and therefore their saved links; back up or export those values first if you need to downgrade.

Downgrading the initial migration removes its tables and their data. Use downgrades only when that data can be discarded or restored from a backup. A normal upgrade does not drop existing user or event tables or rows.

### PostgreSQL integration tests

The 12 PostgreSQL integration tests must use a dedicated database whose name ends in `_test`. They create and remove a uniquely named schema in that database, leaving the development database and its `public` schema untouched. Create `ticket_booking_test` with owner `ticket_app` if it does not already exist. Tests fail safely if the configured database name does not match `POSTGRES_TEST_DB_NAME`.

To verify Alembic on the disposable test database, run these commands from `backend`. The downgrade removes the test database's tables, so do not substitute the development database name:

```powershell
$env:DB_NAME = "ticket_booking_test"
alembic upgrade head
alembic downgrade base
alembic upgrade head
Remove-Item Env:DB_NAME
```

Then run the backend suite with the PostgreSQL integration tests enabled:

```powershell
$env:POSTGRES_TEST_DB_NAME = "ticket_booking_test"
.\.venv\Scripts\python.exe -m pytest
Remove-Item Env:POSTGRES_TEST_DB_NAME
```

Without `POSTGRES_TEST_DB_NAME`, those PostgreSQL-specific tests are skipped; the rest of the backend suite still runs.

## Authentication

Authentication logic is separated into password/JWT security helpers, request/response schemas, a user repository, authentication services, API routes, and reusable current-user/admin dependencies.

Passwords are validated to 12–128 characters and stored only as Argon2id hashes. Hashes are never returned by the API. Login returns the same `401` response for an unknown email and an incorrect password. Registration normalizes email addresses and always assigns the `user` role; role fields supplied by a client are rejected.

JWT access tokens use HS256 with the user's database ID as the `sub` claim, plus `iat` and `exp`. The algorithm is restricted to HS256, expiration and signature are checked, and protected routes load the user from the database on each request. This means deleted users lose access even if they still have an unexpired token. `/api/auth/me` demonstrates the reusable Bearer-token dependency. `require_admin` checks the current database role for future administrator-only endpoints.

### Google sign-in

The login and registration pages also support Google Identity Services. A verified Google account signs into an existing linked account or creates a regular user account automatically. The backend verifies Google's signed ID token before trusting its email; the browser never sends a password to this app for Google sign-in. Existing accounts with the same verified email are linked. New Google users receive the normal `user` role; admin access remains controlled by the database role.

To enable the button:

1. Create an OAuth 2.0 client in Google Cloud Console with application type **Web application**.
2. Add the local frontend origin you use (for example `http://localhost:5173` or `http://127.0.0.1:5174`) to its **Authorized JavaScript origins**.
3. Copy the client ID (it ends with `.apps.googleusercontent.com`) to `GOOGLE_CLIENT_ID` in `backend/.env` and to `VITE_GOOGLE_CLIENT_ID` in `frontend/.env.local`. Use the same ID in both files; a client secret is not needed.
4. Install backend dependencies and apply the additive account-link migration, then restart the backend and frontend:

```powershell
# From backend/ with its virtual environment activated
python -m pip install -r requirements.txt
alembic upgrade head

# From frontend/ in another terminal
npm run dev
```

Copy `frontend/.env.example` to `frontend/.env.local` first. Google sign-in stays visibly disabled until the frontend client ID is set. The backend returns a clear configuration error until `GOOGLE_CLIENT_ID` is set. Keep both local env files out of Git; `.env*` files are ignored except the committed examples.

Set these values in `backend/.env` (the example file contains placeholders, not a usable signing secret):

```dotenv
JWT_SECRET_KEY=replace-with-a-secure-random-secret
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
```

Generate a signing secret locally and replace the placeholder; keep the generated value private:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

### Register and log in

Both endpoints accept JSON. Registration requires a name, valid email, and a password of 12–128 characters. The response includes only the safe user fields. Duplicate email returns `409`; invalid input returns `422`.

```http
POST /api/auth/register
Content-Type: application/json

{"name":"Sahil","email":"sahil@example.com","password":"use-a-unique-password"}
```

Login accepts email and password. On success it returns `access_token`, `token_type: "bearer"`, and safe user details. Invalid credentials return `401` without indicating whether the email exists.

```http
POST /api/auth/login
Content-Type: application/json

{"email":"sahil@example.com","password":"use-a-unique-password"}
```

A successful login returns HTTP `200`, for example:

```json
{"access_token":"<signed-access-token>","token_type":"bearer","user":{"id":1,"name":"Sahil","email":"sahil@example.com","role":"user"}}
```

Registration returns HTTP `201` with safe user fields (`id`, `name`, `email`, and `role`) and never returns the password hash. Duplicate email returns `409`; invalid or missing fields return `422`. Login validation errors return `422`; invalid credentials return `401`.

Send the returned token in the `Authorization` header to call a protected endpoint:

```http
GET /api/auth/me
Authorization: Bearer <access-token>
```

FastAPI Swagger UI is available at `http://127.0.0.1:8000/docs` with the default Uvicorn command, or `http://127.0.0.1:8002/docs` when using `start_local.ps1`. The **Authorize** button accepts a Bearer access token. `GET /api/health` returns `{"status":"ok"}` without checking the database. `GET /api/health/db` executes read-only `SELECT 1`, returns `{"status":"ok","database":"reachable"}` on success, and returns HTTP `503` with `{"detail":"Database unavailable"}` when the database cannot be reached. Neither health route returns connection details.

### First administrator

There is no public admin-registration endpoint. Register the intended administrator through the normal registration endpoint, then have a trusted database administrator promote that account directly in PostgreSQL:

```sql
UPDATE users SET role = 'admin' WHERE email = 'admin@example.com';
```

Use the account's normalized email in that statement. Never give database administrator credentials to the user being promoted. Existing rows with roles other than `admin` are normalized to `user` by the authentication migration; the migration preserves user, event, and booking rows.

Run only authentication tests from the backend directory with:

```powershell
python -m pytest tests/test_auth.py -q
```

The API is available at `http://127.0.0.1:8000`. Open `http://127.0.0.1:8000/docs` for interactive API documentation. The health check is `GET http://127.0.0.1:8000/api/health`.

## Event management API

Upcoming events are visible publicly. Event creation, edits, deletion, and seat additions require a valid administrator Bearer token. The current user role is loaded from PostgreSQL for every protected request.

| Method | Endpoint | Access | Purpose |
| --- | --- | --- | --- |
| `GET` | `/api/events` | Public | Upcoming events, ordered by date, with `limit` and `offset` pagination |
| `GET` | `/api/events/past` | Public | Completed event history, newest first, with `limit` and `offset` pagination |
| `GET` | `/api/events/search` | Public | Upcoming event search using `name`, `venue`, `category`, `date_from`, `date_to`, `min_price`, and `max_price` |
| `GET` | `/api/events/{id}` | Public | Event details |
| `POST` | `/api/events` | Admin | Create an event; `available_seats` starts at `total_seats` |
| `PUT` | `/api/events/{id}` | Admin | Update supplied event fields; seat changes preserve already reserved seats |
| `PUT` | `/api/events/{id}/poster` | Admin | Upload or replace a JPEG, PNG, or WebP poster (up to 5 MiB) |
| `DELETE` | `/api/events/{id}` | Admin | Delete an event only when it has no booking history |
| `POST` | `/api/events/{id}/add-seats` | Admin | Increase total and available seats together |

The list and search endpoints return an object with `items`, `total`, `limit`, and `offset`. Dates must include a timezone offset. Prices use decimal values with up to two fractional digits. Event codes are normalized to uppercase and must be unique. Events with any booking history return `409 Conflict` on deletion so that cancelled bookings remain auditable. When changing seat capacity, an admin cannot reduce it below the number of currently reserved seats.

Example administrator event creation (the event timestamp must include a timezone and the request must include `Authorization: Bearer <admin-access-token>`):

```http
POST /api/events
Content-Type: application/json
Authorization: Bearer <admin-access-token>

{"event_code":"DEMO-2042","name":"Sample Music Night","venue":"City Hall","category":"Music","event_datetime":"2042-05-20T19:00:00+05:30","ticket_price":"500.00","total_seats":300}
```

Success returns HTTP `201` with the created event, including `id`, `event_code`, event details, `total_seats`, and `available_seats` initially equal to the total. A duplicate event code returns `409`; invalid fields, price, seat count, or a timezone-free datetime return `422`. A non-admin or missing/invalid token cannot create events (`403` or `401`).

Posters are uploaded separately from the JSON event form. The server checks the file type and image signature, assigns a generated filename, and rejects SVG or files larger than 5 MiB. Uploads are stored in `backend/static/uploads` by default and served from `/uploads/`. Set `EVENT_POSTER_UPLOAD_DIR` in `backend/.env` if you want to store uploads elsewhere. For production, use persistent storage and serve uploaded media through a dedicated media host or object store.

## Admin dashboard

The React route `/admin` is available only to a signed-in account whose role is `admin`. It displays database-backed totals and provides forms to create or edit events, add seats, and delete events when no booking history prevents deletion. Regular users are redirected out of the admin area, and each corresponding backend route independently checks the current database role.

| Method | Endpoint | Access | Purpose |
| --- | --- | --- | --- |
| `GET` | `/api/admin/dashboard` | Admin | Return total events, upcoming events, bookings, and seats available for upcoming events |
| `GET` | `/api/admin/events` | Admin | List all events, including past events, with `limit` and `offset` pagination |

Use the first-administrator instructions above to promote a trusted account. The dashboard calls the same event management endpoints listed in the previous section; it does not keep a separate event store.

## Ticket booking and cancellation

| Method | Endpoint | Access | Purpose |
| --- | --- | --- | --- |
| `POST` | `/api/events/{id}/book` | Signed-in user | Reserve a positive ticket count |
| `GET` | `/api/bookings/me` | Signed-in user | List only the current user's booking history with pagination |
| `POST` | `/api/bookings/{id}/cancel` | Booking owner | Cancel a confirmed booking before the event starts |

Booking reserves seats and inserts the booking record in the same database transaction. A conditional SQL update reserves seats only if the event is still upcoming and has enough availability; PostgreSQL serializes concurrent updates to the event row, preventing two requests from claiming the same last seat. If creating the booking fails, the seat update rolls back too. Each booking stores its total in `total_price`, so later event price edits do not change history. Cancellation atomically changes `confirmed` to `cancelled` and restores the seats once; attempts by another user return `404`, and repeated or late cancellations return `409`.

Example booking request (include the access token returned by login):

```http
POST /api/events/42/book
Authorization: Bearer <access-token>
Content-Type: application/json

{"tickets":2}
```

On success the API returns HTTP `201` with a booking object containing its `id`, `event_id`, `tickets`, `total_price`, `status`, timestamp, and event summary. Invalid ticket counts return `422`; a missing event returns `404`; an event that has started or has insufficient seats returns `409`. Missing or invalid authentication returns `401`. Cancellation uses `POST /api/bookings/{id}/cancel`; it returns the updated booking, while an unknown/non-owned booking returns `404` and an already cancelled or no-longer-cancellable booking returns `409`. `GET /api/bookings/me` returns a paginated object with `items`, `total`, `limit`, and `offset`, scoped to the signed-in user.

Run the booking-focused tests from `backend/` with:

```powershell
python -m pytest tests/test_bookings.py -q
```

The suite includes SQLite-based service/route tests and separate live PostgreSQL tests. The PostgreSQL integration tests exercise constraints, relationships, rollback, cancellation, and concurrent booking/cancellation against a dedicated test database; see the current run in [`test-report/test-results.txt`](test-report/test-results.txt). This local database run is not evidence of a hosted production database.

## Run the frontend

In a second terminal, from the project root:

```powershell
cd frontend
npm install
npm run dev
```

For PostgreSQL-backed local development, use the Windows startup steps above and open `http://127.0.0.1:5175`. The default `npm run dev` port can point to another local backend if other Vite or API processes are already running.

The React application provides public event discovery and search, event details with poster art, account registration, and a shared role-aware sign-in/sign-out flow. Customer accounts can book upcoming demo events and view bookings. Administrator accounts open the protected dashboard, where they can create future events, upload an image poster, and manage the event list. The seeded event names and schedules are fictional samples; no real tickets are offered. The layout adapts for mobile and desktop screens.

### Fictional upcoming event examples

The explicit seed command adds 17 fictional upcoming examples: four Music and four Theatre listings, plus three each for Conference, Sports, and Film. It uses photographic poster assets. These are made-up event concepts and do not advertise real shows or ticket availability. They are not inserted automatically on application startup. After applying migrations and creating an administrator account, seed them from the backend directory:

```powershell
python -m scripts.seed_demo_events --organizer-email admin@example.com
```

The command is safe to rerun: it refreshes sample details without resetting booked inventory. It requires the administrator email to match an account that already exists in the configured database. Administrators can also create a fictional future event in the dashboard and upload a JPEG, PNG, or WebP poster.

The fictional Anirudh concept listing uses a photo by [Surajram Kumaravel](https://commons.wikimedia.org/wiki/File:Anirudh_Ravichander.jpg), licensed under [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). The card displays a crop of the photo; it does not represent a real concert or imply endorsement. Other sample photos are from Unsplash under the [Unsplash License](https://unsplash.com/license).

By default, the API client calls `http://127.0.0.1:8000/api`. To use another backend, set `VITE_API_BASE_URL` in `frontend/.env.local` (Vite also reads `.env`), for example:

```dotenv
VITE_API_BASE_URL=http://127.0.0.1:8000/api
```

The access token and safe user details are stored in `sessionStorage`, which clears when the browser tab is closed. JavaScript can read `sessionStorage`, so an XSS flaw could expose the token; keep dependencies updated, avoid injecting untrusted HTML, and use HTTPS outside local development. The backend still validates every token and permission. A production deployment could move session handling to secure, HttpOnly, SameSite cookies with corresponding CSRF protection.

Run frontend component and user-flow tests from `frontend/` with:

```powershell
npm test
```

Create the optimized production bundle with:

```powershell
npm run build
```

## Application Screenshots

The screenshots below show captured states of the Event Ticket Booking System interface, including account access, event discovery, bookings, and the administrator area. They illustrate the UI only; they are not proof that a particular backend request, database operation, or external sign-in provider succeeded. The `docs/screenshots/` event and admin captures use the local SQLite demonstration API, while other captures show local browser UI states.

### Authentication

![Email and password sign-in screen](docs/screenshots/login-page.png)

*The sign-in form with email and password fields.*

![Sign-in screen with Google option](screen%20_shorts/Screenshot%202026-12-13%20022907.png)

*The sign-in form also displays a Google sign-in option; the image does not verify OAuth configuration or authentication.*

![Successful sign-out screen](docs/screenshots/logout-page.png)

*The signed-out screen with options to browse events or sign in again.*

### Home and category browsing

![Home page hero and featured event](screen%20_shorts/Screenshot%202026-12-13%20022949.png)

*The home page hero, featured sample event, search entry point, and category shortcuts.*

![Home page category cards](screen%20_shorts/Screenshot%202026-12-13%20023013.png)

*Category cards for concerts, conferences, sports, theatre, and movies.*

![Home page booking steps and featured events](screen%20_shorts/Screenshot%202026-12-13%20023033.png)

*The home page explains the three-step booking flow and shows event filters and featured listings.*

### Event discovery and listings

![Explore events listing with sidebar filters](docs/screenshots/events-page.png)

*The event discovery page with search, category, date, and price filters alongside event cards.*

![Event search filters and event cards](screen%20_shorts/Screenshot%202026-12-13%20023052.png)

*Search and filter controls above event cards with availability labels.*

![Event cards showing film, music, and theatre](screen%20_shorts/Screenshot%202026-12-13%20023114.png)

*A scrolled event listing with film, music, and theatre examples.*

![Event cards showing sports, music, and conference](screen%20_shorts/Screenshot%202026-12-13%20023132.png)

*A different scroll position showing sports, music, and conference event cards.*

![More event cards in the catalogue](screen%20_shorts/Screenshot%202026-12-13%20023158.png)

*Additional event cards and sample listings farther down the catalogue.*

![Final event cards](screen%20_shorts/Screenshot%202026-12-13%20023215.png)

*The last visible theatre and film listings near the end of the catalogue.*

![End of the event listing page](screen%20_shorts/Screenshot%202026-12-13%20023230.png)

*The event-listing footer and final cards; a desktop screenshot notification is also visible.*

![Explore events page at the top of the listings](screen%20_shorts/Screenshot%202026-12-13%20023248.png)

*The Explore Events page with search, category filters, and the first event cards.*

![Explore events filters and more cards](screen%20_shorts/Screenshot%202026-12-13%20023306.png)

*A lower scroll position on the same Explore Events page, showing date and price filters with more cards.*

### My bookings and cancellation state

![My bookings with confirmed and cancelled entries](screen%20_shorts/Screenshot%202026-12-13%20023347.png)

*Booking history showing one confirmed booking, one cancelled booking, and the cancel action for the eligible booking.*

![My bookings at a second scroll position](screen%20_shorts/Screenshot%202026-12-13%20023411.png)

*The same booking-history state captured at a slightly different scroll position.*

### Administrator dashboard

![Administrator dashboard and event form](docs/screenshots/admin-dashboard.png)

*The administrator interface with event totals, event creation fields, poster upload control, and event management actions.*

![Read-only administrator dashboard preview](screen%20_shorts/Screenshot%202026-12-13%20025010.png)

*A signed-out, read-only preview of the administrator dashboard and event catalogue.*

No screenshots in these folders show the registration form, a dedicated event-details page, or a booking-confirmation screen.


## Run backend tests

From the project root:

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest
```

The current verified commands and counts are in [`test-report/test-results.txt`](test-report/test-results.txt). [`docs/test-report.md`](docs/test-report.md) is the earlier dated report and is retained as historical context; its test counts predate the current 104-test collection.

Migration tests also use isolated in-memory SQLite for fast coverage. PostgreSQL compatibility was checked separately with the local PostgreSQL 19 server and the dedicated `ticket_booking_test` database, including migration upgrade/downgrade/re-upgrade and the PostgreSQL integration tests above. No production Neon/Render database was tested in this audit.

## Implemented, verified, and optional scope

- Implemented: registration and password login, JWT authorization, a Google ID-token verification flow (requires configured Google credentials), event search and admin CRUD, poster uploads, booking, cancellation, seat availability, Alembic migrations, and the React interface.
- Verified locally in this audit: backend tests, PostgreSQL integration tests including concurrency on the dedicated test database, frontend tests, and the production build. Local PostgreSQL verification does not prove a hosted production database works.
- Unverified here: production Render/Neon environment settings, live Google OAuth sign-in with real credentials, and persistent production poster storage.
- Optional future work: verify hosted deployment settings, add Google authentication integration coverage, move uploads to persistent object storage, and consider secure HttpOnly cookie sessions with CSRF protection.

## Known limitations

- PostgreSQL 19 is installed and running locally. Alembic revision `6a74d923e1f0` was applied to `ticket_booking`; upgrade, downgrade, and re-upgrade were verified on the separate `ticket_booking_test` database. PostgreSQL tests cover constraints, relationships, rollback, cancellation, and concurrent seat operations. This verifies the local development setup, not a deployed production database.
- The project is published at [dadasahil/event-ticket-booking-system](https://github.com/dadasahil/event-ticket-booking-system). The README links are relative so GitHub renders the screenshot files stored in this repository.
- A visible-message transcript for the Codex development thread and the supplied source prompts are in `prompts/`. ChatGPT conversation exports were not available in the connected history; see `prompts/README.md` before claiming all AI sessions are archived.

## My AI Usage

ChatGPT and Codex were used during development. ChatGPT supplied the project requirements and phase prompts. Codex inspected the repository, implemented and reviewed code, ran tests, and updated documentation. Verify that this list includes every AI tool used to produce project work; add Gemini if it was used. The new Git history begins with the project as a whole, so it cannot establish the earlier phase-by-phase Red-Green-Refactor sequence.

In this audit, the PostgreSQL-enabled backend run passed all 104 tests, the frontend suite passed all 21 tests, and the frontend production build succeeded. Without `POSTGRES_TEST_DB_NAME`, the backend run passed 92 and skipped the 12 PostgreSQL integration tests. See [`test-report/test-results.txt`](test-report/test-results.txt) for exact commands, environment, and warning details.

AI assistance sped up repetitive implementation and test setup. It also required careful checking: for example, a test initially asserted dashboard values before the asynchronous request completed, so the assertion was corrected to wait for loaded data. The project author should review the final code and evidence before submission.

## Conversation history

The assessment requires complete original AI histories in `prompts/`. The available Codex history reader truncates some older, long messages, and the original export for every session is not present in the workspace. The files currently saved there are source prompts and history notes only; they are not a complete conversation export. Add the original exports before submission and do not describe the current files as complete histories.
