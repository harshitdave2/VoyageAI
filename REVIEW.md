# Voyage AI engineering review

## What a traveller can do

The strongest path is a domestic trip planned in INR. The traveller creates an account, enters dates, cities, group size, budget and preferences, then receives a streamed plan. The itinerary holds day cards, an estimated budget and a transport recommendation where the catalogue has a matching route. The dashboard keeps the plan available after the original session.

The development catalogue contains 19 hotels, 23 restaurants and 24 attractions across Goa, Jaipur, Mumbai, Delhi and Munnar. The transport seed module covers six city pairs in both directions. Coverage varies between the discovery services and catalogue tables. The UI allows more cities than the catalogue covers. A city name in a generated plan does not establish availability. Live fares, reservations, opening times and disruption alerts require separate data providers.

## How the application works

| Stage | Implementation | Reliability consideration |
| --- | --- | --- |
| Session | FastAPI, bcrypt, JWT access token in browser memory and rotating refresh cookie | Session restoration must finish before protected streams start. Use the same site for web and API. |
| Trip input | Next.js wizard, Zustand draft and Pydantic validation | UI validation and server validation must agree on dates, currency and group budget. |
| Storage | PostgreSQL, SQLAlchemy async sessions and Alembic | Authentication and trip ownership are checked on the server. The generation endpoint locks the trip before changing state. |
| Planning | Budget, transport, constraint, hotel and attraction services enrich the planning context | Enrichment failures can be logged and skipped. Monitor missing data even on HTTP 200. |
| Generation | Trip analysis, day strategy and itinerary generation validate structured model output | Demo output is deterministic and illustrative. Real AI requires a configured provider and separate quality tests. |
| Delivery | Fetch POST with server-sent events, then saved itinerary retrieval | The terminal event carries the persisted itinerary ID. The completed trip also returns the ID so a fresh visit can recover it. |

## Findings and changes

| Original finding | Effect | Change |
| --- | --- | --- |
| Root Python manifest contained prose and shell examples | pip could not parse it | Root delegates to the API dependency file. Test settings load explicitly. |
| The Docker web context omitted the workspace lockfile and shared package | Container installation could not reproduce the root install | Build from root, copy workspace manifests first and preserve container modules on bind mounts. |
| API startup omitted migrations and catalogue setup | New databases could start without usable tables or records | Local Compose applies the migration and idempotent seeding before Uvicorn. |
| External font download during compilation | Build depended on an unrelated network request | Use the existing local system font stack. |
| Stream errors referenced a deleted subscription variable | Type checking failed and error paths could throw | Use the current subscriber set and isolate cleanup to the active stream. |
| Generation always selected the mock provider | A key made no difference | Select the configured provider, expose the planner mode and refuse unconfigured production generation. |
| A duplicate demo response and enum labels interfered with planning | A forced retry and missing hotel results appeared in service logs | Match each stage to one response and persist the serialized preference values. |
| Itinerary retrieval called the wrong repository method | Saved plans returned HTTP 500 | Fetch the trip with its owner filter and verify another account gets HTTP 403. |
| Hardcoded train and missing cost fields | A misleading route and rendering errors | Save the selected quote, budget allocation and activity costs with the plan. Older plans without a saved route show no invented train. |
| View and regenerate actions used the same endpoint on completed trips | Viewing triggered HTTP 409 | Open the saved plan by ID. Regeneration works on a copy, preserving the original. |
| Some buttons pointed to unavailable operations | Travellers could see an inaccurate success message | Disable unavailable overview actions and keep active-stream cancellation on the generation page. |

## Before a public launch

1. **Test live AI against a fixed evaluation set.** Include one-day, long, low-budget, multi-traveller and unsupported-city requests. Check dates, route feasibility, dietary requests, opening hours and arithmetic. Record model cost, latency and provider errors. Configure per-user quotas before exposing a paid key.
2. **Make generation recoverable after a process restart.** The request currently owns the work. A killed worker can leave a trip generating. Use a durable job queue with leases, a stale-job recovery task, an idempotency key and persisted progress. A reconnect should resume at the last event.
3. **Reconcile price sources.** The allocator assigns targets, the catalogue quotes transport and the model estimates activity costs. These may disagree. Recompute itemized totals server-side, indicate coverage gaps and display the source and last checked time for every live quote.
4. **Harden account and deployment controls.** Require unique secrets, TLS and private infrastructure. Review browser refresh-token response fields, enforce rate limits and add account recovery. Validate backups and migration rollback on a staging database. Run dependency advisories and load tests before release. Docker Compose here is for development.
5. **Design for travel days.** Add a mobile Today view with the next stop, map directions, travel time, local contact information and an offline copy. Add timezone-aware opening hours and a way to replace a closed stop without losing the rest of the trip. Enable editing and archiving only after the underlying actions are implemented.

## Verification boundaries

The included smoke script exercises the API with real local PostgreSQL and Redis and a deterministic provider. Its assertions inspect the saved route, group budget, number of days, completed state, duplicate conflict and access by another user. The unit suites also use mocked repositories. No private API key, live booking, paid model call, external deployment or production load test was used. Docker was unavailable in the verification environment, so container execution still requires confirmation.

### Results from the clean workspace

| Check | Observed result |
| --- | --- |
| npm ci from the monorepo root | Installed the locked workspace packages. Some legacy lint dependencies emit deprecation warnings. |
| Python 3.12 installation and uv pip check | No unsatisfied package dependencies in the test environment |
| Next.js optimized build | Compiled, checked types, generated 9 static pages and emitted 3 dynamic trip routes. Browserslist reports an older browser data snapshot. |
| Vitest with two thread workers | 898 passed across 76 files. Some React test helpers still emit act warnings. |
| pytest | 2,529 passed |
| PostgreSQL 16 and Redis integration | Migrated an empty database and seeded 66 entries. Delhi to Jaipur returned three day events and a terminal event, saved itinerary HTTP 200, duplicate generation HTTP 409 and cross-account read HTTP 403. |
| Production browser run | Chromium 138 loaded the landing page at desktop and 390 px mobile widths. With an API-created test account and draft, browser sign-in, dashboard, session restoration, streaming generation, saved-plan display and View Itinerary navigation passed. The complete wizard was covered by component tests rather than a manual browser submission. |
| TypeScript | The web and shared-types workspaces passed the root type-check script. |
