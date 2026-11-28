# MetFolder: Aviation MET Folder Platform (NMD / MFD)

Django + PostgreSQL + Nginx. Domestic and International MET folders, takeoff data, airline requests,
demand forecasts (ARMY / VIP / VVIP), monitoring and reporting, and a REST API for the Aviation mobile app.

> **Status: first complete draft, written from the ToR, the user guide and the annotated screenshots.
> It has not been run yet.** Generate migrations, run the tests, and walk every screen with AMS before relying on it.

## Quick start (development)
```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # edit; leave DB_NAME empty to use SQLite
python manage.py makemigrations accounts folders airlines forecasts reports
python manage.py migrate
python manage.py seed           # stations, roles, sectors + flights (Annex 2), weather conditions, template
python manage.py createsuperuser
python manage.py runserver
python manage.py test tests     # rules (needs Django)
python -m unittest tests.test_weather   # TAF logic (pure Python)
```
Commit the generated `migrations/` folders so production uses the same history.

## First-time set-up (Super Administrator, Django admin at `/admin/`)
1. Users: create each user with role, **Admin** (approver) tick, station and designation. Airline and Demand Forecaster users must have a station.
   Use the list actions: send reset link (5 min), random password (shown once), require change, deactivate.
2. Roles: add or change roles and their ticks (edit, delete, approve, manage users, customer, daily request).
3. Demand Forecast: weather conditions and their icons, and the master template (Super Administrator only).
4. Put the NMD logo at `static/img/logo.png` and edit `ORG_HEADER` in `config/settings.py` when AMS supplies the final header.

## Who can do what
| Role | Folders / takeoff / forecasts | Approve and revert |
|---|---|---|
| Super Administrator | everything, all stations | yes |
| Supervisor, Forecaster | create, edit, delete | only if marked Admin |
| Assistant Forecaster | create, edit (drafts) | only if marked Admin |
| Airlines User | file requests; read approved folders, takeoff data, own forecasts | no |
| Demand Forecaster | request and read own demand forecasts | no |

Kathmandu (VNKT) users and the Super Administrator see all stations; Pokhara (VNPR) and Bhairahawa (VNBW) users see their own.

## ToR Annex 1 traceability
| Annex 1 item | Where |
|---|---|
| 1, 12 performance | `weather.py` caching; indexes on `Folder`; paginated lists; `select_related` |
| 2, 13 PDF download | `folders/views.py: folder_pdf` (WeasyPrint) |
| 3, 14 print layout | review page "Print options" (paper, orientation, margins, sections) |
| 4 bulk sector create | `folders/views.py: bulk_create`, `bulk.html`; sectors/flights from Annex 2 via `seed` |
| 5 route-like dropdown | route → destination → flight number, manual entry allowed (`static/js/folder.js`) |
| 6 TAF duplicates | `weather.py: latest_per_station` keeps the newest report per station, text untouched |
| 7, 17 review before approve | every save opens `folder_review` |
| 8, 21 bulk approve | `bulk_approve`, `takeoff_approve` |
| 9, 18 drag-drop images + remove | `partials/dropzone.html`, `static/js/app.js` |
| 10, 20 fast METAR/TAF | cached 120 s per station (`WEATHER_CACHE_SECONDS`) |
| 11, 19 NMD header | `_sheet.html` + `ORG_HEADER` |
| 15 naming | `Folder.title` → "Domestic Folder for 28 Nov 2026" |
| 16 version history | `FolderVersion`; airlines see the latest approved version only (`Folder.as_of`) |
| 22 takeoff time bug | `TakeoffForm` shows stored local time; `USE_TZ` with Asia/Kathmandu |
| 23 request → takeoff form | "Create takeoff data" on each request (`?request=ID`) |
| 24 PIN login | `/login/pin/` (set the PIN in Profile). **Biometric (WebAuthn) is not implemented.** |
| 25 RBAC | `Role` model, editable in admin |
| 26 registration rules | password validator, email unique, designation dropdown |
| 27 forgot password | `/password-reset/`, link valid 5 minutes |
| 28 credential control | admin actions on users |
| 29 "Approved by" | `Folder.approved_label` stores real name and role at approval |
| 30 stations | `scope_station()` on every query |
| 31–36 demand forecast | `forecasts/` (templates, icons, 7 days, M/A/E, copy data, email, PDF) |
| 37, 38 airline requests | `AirlineRequest.REQUIRED` per type; date + places for demand |
| 39 monitoring | `reports/` weekly, monthly, half-year, yearly; Excel/CSV |
| 40 API changes | one place: `METAR_URL`, `TAF_URL` in `.env` |

## Not done / needs your input
- **Mobile app (Android)**: not part of this repo. `/api/v1/` gives it token login, approved folders and takeoff data.
- **Biometric login**: needs WebAuthn or the app's own biometric unlock.
- **Weather sources**: the defaults point at a public aviationweather.gov endpoint as an example. Set your real METAR/TAF URLs and
  confirm the response format; adjust `weather.py` if the source differs. SIGMET and forecast fetch buttons are not wired yet.
- **Existing production data**: this is a fresh schema. The ToR asks for backward-compatible changes, so a data import from the
  live PostgreSQL database needs its schema or a dump.
- **Monitoring/alerting** (ToR 3.5d): `deploy/` has a service file, Nginx config and a backup script; add uptime alerts.
- CKEditor loads from a CDN; for an offline network, host it under `static/`.
