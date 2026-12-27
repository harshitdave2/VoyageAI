# Voyage AI · India travel companion

Plan a trip, take it on the road, change the day when plans slip and bring a record home. The original AI itinerary stays intact. Each trip has a separate, private companion stored in PostgreSQL.

## Plan a multi-city journey

Open **Explore India** on the dashboard and choose a landmark, or select **Plan a trip**. Start with Jaipur, choose Goa, then use **Add destination** for Mumbai and Bengaluru. Type a state such as Karnataka to see cities, or use a city alias like Bangalore. Arrow keys and Enter select a suggestion. Free text works for places outside the list.

1. Reorder destinations with the up and down buttons. A journey can have up to ten destinations. To include the ride home, add the origin as the last stop.
2. Select dates. Six days split into two days per city by default. The plus and minus controls redistribute days without changing the trip length. Each stop includes travel to it.
3. Choose train, flight or both and set the preferred departure time in IST. In the itinerary, select a stop in **Journey guide**. The fastest listed service has the shortest elapsed time. The closest departure uses the smallest time difference on the same date. A day suffix on arrival indicates an overnight journey.
4. Follow the route link for directions. Use **Compare another** to try an option from a booking site. Manually entered comparisons clear when leaving that stop. They do not change the saved itinerary.
5. In the companion, change the travel day to change the city, local map and suggested stops. Download an offline copy to keep the route and reference services with your notes.

### Coverage and limitations

- Reference schedules are a small, static sample checked in December 2026. Routes with train and flight examples include Jaipur → Goa, Goa ↔ Mumbai, Mumbai → Bengaluru and Delhi → Jaipur. Bengaluru ↔ Mysuru has rail examples. Goa covers multiple terminals. Confirm the airport or station, transfer times, current operating days, fares and seats before booking. No tickets or rooms are reserved.
- The itinerary uses the quickest listed service among selected modes for planning, with the preferred time breaking ties. For other routes, the guide uses an approximate straight-line distance between city centres when known. Time allowances assume a ground route 25% longer, speeds of 58, 45 and 55 km/h for train, bus and car, or 720 km/h plus 45 minutes for flight. They exclude local connections and do not establish that a direct service exists. Unknown cities get a directions link.
- The curated guide includes Goa (Panaji base), Mumbai, Bengaluru, Mysuru, Jaipur, Delhi, Udaipur and Agra. Elsewhere, use local search links or the configured AI provider. The room target allocates 35% of the total budget across nights and rooms. Always check menus, dietary requirements, hours, occupancy and rates directly.
- Existing single-stop trips remain readable. The optional request fields `additional_destinations`, `stop_days` and `preferred_departure` live in the existing trip snapshot. `destination_city` is the first stop. The API validates consecutive cities, minimum days and totals. The detail response exposes an ordered `legs` list. No new migration or provider keys are needed for these features.

### Reference material

The sample timetable uses [eRail](https://erail.in/trains-between-stations/JP/MAO), [RailTribe](https://railtribe.in/trains/madgaon-junction-to-mumbai-csm-terminus), [ixigo](https://www.ixigo.com/by-train-rail/mysore-to-bangalore-by-train), [In Mysore](https://www.inmysore.com/about-mysore/train-timings/bangalore-to-mysore-train-timings), [India Monitor](https://www.india-monitor.com/flights/mumbai-to-bengaluru) and [FlightMapper](https://info.flightmapper.net/route/IndiGo_6E_JAI_GOX). [Photo authors and licences](apps/web/public/cities/credits.txt) are also linked from the dashboard.

## Updating an existing installation

Keep your local .env and database. Back up your database before applying migrations. From the repository root, pull the latest main branch. For native Windows development with the existing Python environment and PostgreSQL and Redis running, use the following commands.

```powershell
git pull --ff-only origin main
.\.venv\Scripts\Activate.ps1
cd apps/api
python -m alembic upgrade head
python -m uvicorn main:app --reload --port 8000
```

In a second terminal run `npm run dev:web` from the root. If you use the ZIP, extract it into a new folder instead of running git pull and follow the fresh setup below. For Compose users, `docker compose up --build` runs the migration. The new revision a69c7fd915ea adds a nullable JSONB column to trips. Downgrading it deletes the companion data.

## Try all four chapters

Sign in at [localhost:3000](http://localhost:3000), plan a three-day Delhi to Jaipur trip in INR and open **Open companion** from My Trips. You can also open it from the trip overview and original itinerary.

| Chapter | Try it |
| --- | --- |
| Prepare | Tick Photo ID. Compare group fares and room prices. Shortlist a route and hotel to see a running estimate. |
| On the go | Choose the day, find the next unvisited stop, open directions, mark stops visited and browse places in the destination. Load the interactive city map and current conditions on demand. |
| Replan | Shift unfinished activities by 30 minutes, resolve overlapping time slots or edit one stop. A change that would cross midnight needs manual review. Restore individual original stops or remove added ones. |
| Journal | Enter who paid and the group amount. Review equal shares to the paise. Save a memory, reload the page, then download the updated offline text copy. |

The current day uses India time. Visiting a city outside the catalogue can leave recommendations empty. Times and fares come from sample inventory. The shortlist is an estimate, not a booking or an automatic debit. Check the original plan for duplicate costs, particularly hotels or transport already included as activities. The ledger uses amounts entered by the traveller. Travellers are numbered, and the owning account maintains the ledger.

Map and weather loading requests the destination from OpenStreetMap and Open-Meteo in the browser. Local search and directions open Google Maps. The map is centred on the city, not the device. Live results depend on third-party coverage, connectivity and service terms. Check provider licensing before commercial use. The offline text file contains private notes and expenses. Save a new copy after edits. Changes require a connection and are saved per action. If a second tab has saved a newer version, reload before continuing.

The authenticated GET and PUT routes at `/api/v1/trips/{trip_id}/companion` restrict reads and edits to the trip owner. PUT accepts the book object from GET. A row lock and revision check reject stale writes with HTTP 409. The smoke script checks persistence, day validation, stale writes and account isolation.

The earlier [engineering review](REVIEW.md) records the initial stabilization work. Its feature roadmap predates this update.

## Quick start with Docker Desktop

Install Docker Desktop with Compose v2. From the extracted project directory run the following commands in PowerShell.

```powershell
Copy-Item .env.example .env
docker compose up --build
```

On macOS or Linux use `cp .env.example .env` for the first command. Reuse your own settings if configured already. Never overwrite a working environment file. The example uses local development credentials. For shared environments generate a private random SECRET_KEY with at least 32 characters.

Open [Voyage AI](http://localhost:3000) after the API has migrated and seeded the database. Check [service health](http://localhost:8000/api/v1/health) and [interactive API docs](http://localhost:8000/api/docs). Use localhost consistently on both services for cookie authentication. To stop, use `docker compose down`. The database persists in a named volume.

### First trip

Register a new account, then select Delhi to Jaipur, a future departure, three days, two travellers, ₹30,000 and train travel. Allow generation to finish. Open the completed trip from the dashboard and select **View Itinerary**. Regenerating a completed itinerary creates a separate trip. Keep the original until you have reviewed the new plan.

### Planner modes

| API configuration | Result |
| --- | --- |
| Development with OPENAI_API_KEY empty | Local sample responses. No model charges. |
| OPENAI_API_KEY configured | The backend sends planning context to OpenAI. Provider fees may apply. |
| Production without a key | Generation returns HTTP 503 before changing trip state. |

Keep the key on the API server. Set OPENAI_MODEL to override the default gpt-4o-mini. After changing these settings recreate the API service with `docker compose up -d --force-recreate api`. Check planner_mode in the health response. It reports configuration only. A configured key can still fail authentication or hit quota limits.

## Native development

Use Python 3.12 and Node.js 24 with npm. The root package-lock.json covers both workspaces. Always install Node dependencies from the project root. The web app defaults to http://localhost:8000. To override it during native development put NEXT_PUBLIC_API_URL in apps/web/.env.local and restart or rebuild the web app.

Start PostgreSQL 16 and Redis 7 locally or run `docker compose up -d postgres redis`. Wait for both to be healthy. Copy .env.example to .env in the repository root and match your database and Redis URLs. Leave ENABLE_VECTORS off for the default JSONB schema.

In PowerShell run the following in the first terminal.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip check
cd apps/api
python -m alembic upgrade head
python -m db.seeds.runner
python -m uvicorn main:app --reload --port 8000
```

For Linux or macOS use `python3.12 -m venv .venv` and `source .venv/bin/activate` instead of the first two commands. In another terminal at the project root run the following.

```sh
npm ci
npm run dev:web
```

## Verification

From the root with the Python environment active, run these checks separately. Stop the web dev server before building as both use the .next directory.

```sh
npm run type-check
npm run lint
npm test
npm run build
cd apps/api
python -m pytest -q -o log_cli=false
```

With a disposable local database, Redis and the API running in demo mode, run `python scripts/smoke.py` from the root. It creates two users and one trip. It validates authentication, generation, saved data, duplicate rejection and ownership isolation. Do not run it against a shared database.

## Project map

| Path | Responsibility |
| --- | --- |
| apps/web/app | Public page, account, dashboard, six-step wizard, stream and itinerary views |
| apps/web/hooks, services, store | Server state, stream lifecycle, API calls and local wizard state |
| packages/shared-types | TypeScript contracts consumed by the web workspace |
| apps/api/api/v1 | Authenticated HTTP and streaming routes |
| apps/api/services/generation | Context assembly, model stages, planning snapshot and database writes |
| apps/api/services/ai | Prompt templates, provider adapters and structured response validation |
| apps/api/db | Alembic migration, session management and sample catalogue |
| infra/docker | Development container definitions |
