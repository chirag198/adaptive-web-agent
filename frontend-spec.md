# Frontend Specification — `job-assistant` Dashboard

> Companion spec to `claude.md` Story 5.4 (Analytics Dashboard) and Story 6.6
> (Application Tracking Dashboard). Defines the production UI that lives at
> `frontend/` and is built/served separately from the FastAPI backend.

## 1. Goals

1. Give the user one place to **discover**, **apply to**, and **track** jobs.
2. Surface the agent's autonomy / token-savings KPIs so users see the system
   learning over time.
3. Allow drag-and-drop pipeline management (Kanban) and real-time updates
   when background workers move applications forward.
4. Stay viewable on tablets (≥ 768 px). Phone layout is a future scope.

## 2. Stack

| Layer | Choice | Why |
| --- | --- | --- |
| Build tool | **Vite 5** | Fast dev server, ESM-native, no webpack config |
| Framework | **React 18 + TypeScript 5** | Spec'd in `claude.md` line 935 |
| Styling | **Tailwind CSS 3** + a single design-token CSS file | Utility-first, zero runtime cost |
| Routing | **React Router 6** | Declarative routes, code-splitting |
| State (server) | **TanStack Query 5** | Caching, refetch on focus, optimistic mutations |
| State (client) | **Zustand** for auth + WS session | Small, no boilerplate |
| Charts | **Recharts 2** | Spec'd in `claude.md` line 935; SVG-based, themeable |
| Kanban | **@dnd-kit/core + @dnd-kit/sortable** | Modern replacement for react-beautiful-dnd (unmaintained) |
| Calendar | **FullCalendar 6** (React adapter) | Spec'd in `claude.md` line 937 |
| HTTP | **ky** (or native `fetch` wrapper) | Tiny, retries, hooks |
| WebSocket | Native `WebSocket` + reconnect helper | Backend ships plain JSON on `/ws` |
| Testing | **Vitest** + **Testing Library** + **Playwright** for E2E | Same runtime as Vite |
| Lint/format | **ESLint** (typescript-eslint, react) + **Prettier** | Standard |

> The minimal single-file dashboard currently shipped at `src/api/static/dashboard.html`
> is a stand-in for development only. It will be retired once `frontend/` reaches feature
> parity.

## 3. Directory Layout (`frontend/`)

```
frontend/
├── index.html
├── package.json
├── tsconfig.json
├── vite.config.ts
├── tailwind.config.ts
├── postcss.config.js
├── .env.example                     # VITE_API_URL, VITE_WS_URL
├── public/
│   └── favicon.svg
└── src/
    ├── main.tsx                     # bootstrap: Router + QueryClient + Zustand provider
    ├── App.tsx                      # route definitions, layout shell
    ├── routes/
    │   ├── Login.tsx
    │   ├── Register.tsx
    │   ├── Overview.tsx             # KPIs, charts, live activity feed
    │   ├── Discover.tsx             # search criteria + crawl results + import-by-URL
    │   ├── Matches.tsx              # scored jobs list, filters, "Apply" CTA
    │   ├── Pipeline.tsx             # Kanban: Applied → Screening → Interview → Offer → Accepted/Rejected
    │   ├── Interviews.tsx           # FullCalendar view of upcoming interviews
    │   ├── Knowledge.tsx            # question/answer KB browser (Epic 2)
    │   ├── Profiles.tsx             # profile manager
    │   ├── Sessions.tsx             # automation session log
    │   └── Settings.tsx             # API keys, notifications, daily caps
    ├── components/
    │   ├── layout/
    │   │   ├── AppShell.tsx         # sidebar + header + outlet
    │   │   ├── Sidebar.tsx
    │   │   └── TopBar.tsx           # search, notifications, user menu
    │   ├── kpi/
    │   │   ├── KpiCard.tsx
    │   │   ├── AutonomyGauge.tsx    # circular progress, target 80%
    │   │   └── TokenSavingsBar.tsx  # vs 10k-token baseline
    │   ├── charts/
    │   │   ├── AutonomyTrendChart.tsx       # 30-day line, Recharts <LineChart>
    │   │   ├── TokenUsageChart.tsx          # stacked area: Haiku/Sonnet/Opus
    │   │   ├── ApplicationFunnelChart.tsx   # bar: applied → screening → interview → offer
    │   │   └── InterventionTriggersChart.tsx # horizontal bar, top-5 triggers
    │   ├── kanban/
    │   │   ├── KanbanBoard.tsx      # DndContext wrapper
    │   │   ├── KanbanColumn.tsx     # droppable
    │   │   └── ApplicationCard.tsx  # draggable
    │   ├── jobs/
    │   │   ├── JobCard.tsx          # score badge, salary, easy-apply pill
    │   │   ├── JobFilters.tsx       # min_score, remote_only, salary slider
    │   │   ├── ImportJobModal.tsx   # paste URL → POST /jobs/import
    │   │   └── ApplyModal.tsx       # confirm + outreach toggle + preview email
    │   ├── forms/
    │   │   ├── CriteriaForm.tsx
    │   │   ├── ProfileForm.tsx
    │   │   └── FieldArray.tsx       # generic chip-input for list<string> fields
    │   └── ui/                      # primitive components
    │       ├── Button.tsx
    │       ├── Input.tsx
    │       ├── Select.tsx
    │       ├── Modal.tsx
    │       ├── Toast.tsx
    │       ├── Tabs.tsx
    │       └── EmptyState.tsx
    ├── api/
    │   ├── client.ts                # ky instance, attaches Authorization, refresh on 401
    │   ├── auth.ts                  # register, login, refresh, logout
    │   ├── jobs.ts                  # crawl, list, import, get
    │   ├── matches.ts
    │   ├── applications.ts          # create, list, updateStatus, scheduleFollowup
    │   ├── analytics.ts             # dashboard, autonomyTrend, tokenUsage
    │   ├── profiles.ts
    │   ├── intelligence.ts          # questions, answers, corrections
    │   ├── sessions.ts
    │   └── types.ts                 # mirrors src/api/schemas.py (kept in sync via codegen)
    ├── hooks/
    │   ├── useAuth.ts
    │   ├── useWebSocket.ts          # connects to /ws/sessions/{user_id}, auto-reconnect
    │   ├── useLiveApplications.ts   # merges WS events into TanStack cache
    │   └── useDebounced.ts
    ├── stores/
    │   ├── authStore.ts             # token, user, isAuthenticated
    │   └── notificationStore.ts     # toast queue
    ├── styles/
    │   ├── globals.css              # tailwind directives + design tokens
    │   └── theme.ts                 # color/spacing/font scales mirrored to JS for charts
    ├── lib/
    │   ├── format.ts                # currency, relative time, percent
    │   ├── score.ts                 # bucket score → color/label
    │   └── ws.ts                    # WebSocket client w/ exponential backoff
    └── test/
        ├── setup.ts
        ├── utils.tsx                # renderWithProviders
        └── *.test.tsx
```

## 4. Routes & Views

### 4.1 `/login`, `/register` (public)

Single card, centered. Email + password (+ username, full_name for register).
On success, store JWT in `authStore`, redirect to `/`.
Refresh token kept in `localStorage`; access token refreshed on 401 via `api/client.ts`.

### 4.2 `/` — Overview

| Region | Component | API |
| --- | --- | --- |
| Top KPI row (4 cards) | `KpiCard` | `GET /api/v1/analytics/dashboard` |
| Autonomy trend (30-day line) | `AutonomyTrendChart` | `GET /api/v1/analytics/autonomy-trend?days=30` |
| Token usage (stacked area) | `TokenUsageChart` | `GET /api/v1/analytics/token-usage?days=30` |
| Application funnel | `ApplicationFunnelChart` | `GET /api/v1/job-search/applications` (aggregated client-side) |
| Top intervention triggers | `InterventionTriggersChart` | `GET /api/v1/analytics/dashboard` (nested) |
| "Run pipeline" card | button → `POST /api/v1/job-search/crawl` | streams progress via WS |

KPIs displayed:

1. **Autonomy rate** (% of fields auto-filled without intervention) — target ≥ 80%
2. **Tokens saved** (vs. 10 000-token naive baseline per session)
3. **Matches ≥ 70%** in the last 30 days
4. **Applications submitted / response rate**

### 4.3 `/discover` — Search Criteria + Crawl + Import

Three stacked panels:

1. **Criteria form** (`CriteriaForm`) — POSTs to `/job-search/criteria`.
   - Chip inputs for titles / locations / keywords / exclude_keywords / job_types.
   - Salary min slider, experience level select, max-apps/day input.
   - Toggles for `remote_only`, `auto_apply_enabled`, `send_outreach_emails`.
2. **Crawl** card — "Crawl now" button (`POST /job-search/crawl`); shows live progress
   via WebSocket events `crawl.started`, `crawl.source_done`, `crawl.complete`.
3. **Import by URL** (`ImportJobModal`) — pastes a job URL, calls
   `POST /job-search/jobs/import` (auto-scrapes `og:*` metadata, falls back to
   user-supplied title/company/description/salary/tech_stack).

### 4.4 `/matches` — Scored Jobs

Filterable, sortable list. Each card shows:

- Score badge (color-coded: ≥85 green / 70-84 amber / <70 grey)
- Title, company, location, salary, remote pill, Easy Apply pill
- Matched / missing skills as chips
- Deal-breaker warnings (red)
- **Apply** button → `ApplyModal` (confirms + shows generated outreach email
  preview from `POST /job-search/applications` with `preview_mode=true`, then
  submits with `preview_mode=false` on confirm).
- "Save" / "Reject" / "Open original" actions.

Filters: min_score slider, remote_only toggle, salary range, source.
Sort: score desc (default), discovered_at desc, salary desc.

### 4.5 `/pipeline` — Kanban

Columns map directly to `Application.status`:

```
Applied → Screening → Interview → Offer → Accepted
                                    ↘  Rejected
                                    ↘  Withdrawn
```

- Cards are `ApplicationCard` — title, company, applied_at relative, follow-up count, outreach badge.
- Drag-and-drop uses `@dnd-kit`. On drop:
  `PATCH /api/v1/job-search/applications/{app_id}/status` with new status.
  Optimistically update TanStack cache, rollback on error.
- Card click opens a side-drawer with full job details + outreach email thread + notes editor.

### 4.6 `/interviews` — Calendar

FullCalendar (`dayGridMonth` + `timeGridWeek` views). Source: applications where
`interview_scheduled = true`. Clicking an event opens the application drawer.

### 4.7 `/knowledge` — Q&A Browser

Searchable table over `GET /api/v1/intelligence/questions`. Each row expands to
show stored answers, confidence, usage count, last used. Inline-edit answer
triggers `learn_correction`.

### 4.8 `/profiles`, `/sessions`, `/settings`

- **Profiles** — CRUD over `/api/v1/profiles`. Multiple profiles per user; one default.
- **Sessions** — read-only log over `/api/v1/sessions` with filters + replay link.
- **Settings** — API keys (HUNTER_IO, SENDGRID), notification preferences,
  daily application cap, model selection overrides.

## 5. WebSocket Protocol

Single connection per browser tab to `ws://HOST/ws/sessions/{user_id}` (existing
endpoint in `src/api/routes/websocket.py`). After connect, the client sends:

```json
{"type": "subscribe", "topics": ["sessions", "applications", "crawl"]}
```

Server pushes events shaped like:

```json
{ "type": "application.status_changed", "payload": { "application_id": "...", "status": "interview" } }
{ "type": "crawl.source_done", "payload": { "source": "linkedin", "jobs_added": 12 } }
{ "type": "session.field_filled", "payload": { "session_id": "...", "field": "email", "confidence": 92 } }
{ "type": "match.created", "payload": { "match_id": "...", "score": 87 } }
```

`useWebSocket` reconnects with exponential backoff (1s → 2s → 4s → max 30s).
`useLiveApplications` listens for `application.*` events and patches the
TanStack Query cache so the Kanban moves cards in real time.

## 6. Auth Flow

1. `POST /api/v1/auth/login` → `{access_token, refresh_token, token_expires_at}`.
2. `authStore` keeps `accessToken` in memory + mirrors `refreshToken` in
   `localStorage` (not the access token — XSS surface).
3. `api/client.ts` attaches `Authorization: Bearer <access>` to every request.
4. On 401 response: call `POST /api/v1/auth/refresh` with refresh token,
   replay original request. On refresh failure: clear store, redirect to `/login`.

## 7. Design Tokens

Centralised in `src/styles/globals.css` and mirrored to `src/styles/theme.ts`
for chart colors.

```css
:root {
  --bg:         #0b1020;
  --panel:      #141a36;
  --panel-2:    #1c2347;
  --border:     #222a4d;
  --text:       #e6edf7;
  --muted:      #8892b0;
  --accent:     #5cf0d2;   /* primary actions */
  --accent-2:   #7c5cff;   /* secondary highlight */
  --ok:         #5cf0a8;
  --warn:       #ffb86b;
  --bad:        #ff6b6b;
  --score-high: #5cf0a8;   /* ≥85 */
  --score-mid:  #ffb86b;   /* 70-84 */
  --score-low:  #8892b0;   /* <70 */
}
```

Typography: system UI stack (`-apple-system, system-ui, sans-serif`).
Spacing scale: Tailwind defaults (4px base).
Border-radius: `8px` inputs, `12px` cards.

## 8. Accessibility

- All interactive elements reachable by keyboard; visible focus rings (Tailwind `focus-visible:ring-2`).
- Color is never the only signal — score badges include numeric score, pipeline columns include text labels.
- Forms wired with `<label for>` + `aria-describedby` for error messages.
- Live regions (`aria-live="polite"`) for toast notifications and WebSocket-driven
  status changes.
- Drag-and-drop has a keyboard fallback (arrow keys + space, provided by `@dnd-kit`).

## 9. Build & Deploy

Local dev:

```bash
cd frontend
npm install
npm run dev          # http://localhost:5173, proxies /api and /ws to :8000
```

Production:

```bash
npm run build        # emits frontend/dist
```

Backend serves the SPA in production from `src/api/app.py`:

```python
app.mount("/assets", StaticFiles(directory="frontend/dist/assets"), name="assets")

@app.get("/{full_path:path}")
async def spa(full_path: str):
    return FileResponse("frontend/dist/index.html")
```

CI: GitHub Actions matrix adds a `frontend` job — `npm ci && npm run lint &&
npm run test && npm run build`. Vitest + Playwright run against a backend
spun up via `docker compose up -d`.

## 10. Code-Generation Contract

To keep `src/api/schemas.py` (Pydantic) and `frontend/src/api/types.ts`
in sync:

```bash
make openapi          # writes openapi.json from FastAPI
make ts-types         # openapi-typescript openapi.json -o frontend/src/api/types.ts
```

The CI step runs both and fails if `git diff` is non-empty.

## 11. Out of Scope (v1)

- Mobile/phone layout
- Multi-tenant org switching
- In-app email composer for recruiter outreach (read-only preview only)
- i18n
- Light theme (dark-only for v1)

## 12. Implementation Order

1. Scaffold Vite + TS + Tailwind, set up auth flow, login/register, `AppShell`.
2. Overview + KPI cards + AutonomyTrendChart (read-only).
3. Discover (criteria form + crawl button + import-by-URL).
4. Matches list + ApplyModal.
5. Pipeline Kanban + status PATCH.
6. WebSocket hook + live updates wired into Pipeline + Overview activity feed.
7. Interviews calendar, Knowledge browser, Profiles, Sessions, Settings.
8. Replace the static HTML stand-in: delete `src/api/static/dashboard.html`, mount SPA.
