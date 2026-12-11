# AgentBench AI — Frontend Architecture

> **Implementation Scope Notice:** This document describes only the implemented frontend foundation: Next.js App Router shell, design system, route foundations, typed API client, and live `GET /api/health` integration. Environment CRUD, benchmark execution, trajectory inspection, agent management, dataset export, and analytics charts are **not** yet implemented and intentionally render empty states.

---

## 1. Next.js Architecture & Stack

- **Framework:** Next.js `16.5.1` (App Router, Turbopack, `cacheComponents: true`, `partialPrefetching: true`)
- **UI Runtime:** React `19.3.1` with TypeScript `^5` (`strict: true`)
- **Styling & Primitives:** Tailwind CSS `4.3.3`, `clsx`, `tailwind-merge`, `class-variance-authority`, `@radix-ui/react-slot`, `@radix-ui/react-dialog`, and `lucide-react`
- **Theming:** `next-themes` (`attribute="class"`, `defaultTheme="system"`, `enableSystem`)
- **Testing:** Vitest `5.1.2`, `@testing-library/react`, `@testing-library/jest-dom`, `jsdom`

### Directory Structure

```text
frontend/
├── app/
│   ├── layout.tsx           # Root HTML shell, Geist fonts, ThemeProvider, AppShell
│   ├── globals.css          # Tailwind v4 @theme tokens and light/dark CSS variables
│   ├── loading.tsx          # Route transition skeleton
│   ├── error.tsx            # Client route error boundary with retry
│   ├── page.tsx             # Dashboard overview (Server Component)
│   ├── environments/        # Environment Explorer foundation
│   ├── tasks/               # Benchmark Task Builder foundation
│   ├── benchmarks/          # Run Benchmark foundation
│   ├── runs/                # Execution History foundation
│   ├── agents/              # Agent Management foundation
│   ├── datasets/            # Dataset Studio foundation
│   └── analytics/           # Analytics foundation
├── components/
│   ├── layout/              # AppShell, AppSidebar, MobileNav, Breadcrumbs, ThemeToggle
│   ├── providers/           # ThemeProvider wrapper
│   ├── shared/              # BrandMark, PageHeader, EmptyState, StatusBadge
│   └── ui/                  # Reusable Button, Badge, Card, Separator, Sheet
├── features/
│   └── system-health/       # SystemHealthProvider, HealthIndicator, DashboardHealthOverview
├── hooks/
│   └── use-system-health.ts # Abortable polling hook for GET /api/health
├── lib/
│   ├── api/
│   │   ├── client.ts        # Typed fetch wrapper with timeouts & ApiClientError
│   │   └── health.ts        # Health endpoint client & status state mapper
│   ├── config.ts            # Public client-safe configuration (NEXT_PUBLIC_API_BASE_URL)
│   ├── navigation.ts        # Sidebar groups, route metadata, breadcrumb lookup
│   └── utils.ts             # cn() class-merging helper
├── types/
│   └── api.ts               # HealthResponse, HealthCheckResult, SystemHealthState
└── tests/                   # Vitest + React Testing Library unit/integration tests
```

---

## 2. Server vs. Client Components

All feature pages (`app/page.tsx`, `app/environments/page.tsx`, `app/tasks/page.tsx`, `app/benchmarks/page.tsx`, `app/runs/page.tsx`, `app/agents/page.tsx`, `app/datasets/page.tsx`, `app/analytics/page.tsx`) are **React Server Components** by default.

`"use client"` boundaries are restricted strictly to components that require browser APIs, React state, or interactivity:
- `ThemeProvider` and `ThemeToggle` (`next-themes` class toggling + `useSyncExternalStore` mount check)
- `AppShell`, `AppSidebar`, `MobileNav`, `Breadcrumbs` (`usePathname()`, sidebar collapse state, Radix dialog drawer)
- `SystemHealthProvider`, `HealthIndicator`, `DashboardHealthOverview`, and `useSystemHealth` (periodic `fetch`, `AbortController`, `document.visibilityState` check, manual refresh)
- `app/error.tsx` (Next.js error boundary requirement)

---

## 3. Application Layout & Navigation

- **Collapsible Desktop Sidebar (`AppSidebar`):** Grouped navigation (`Overview`, `Evaluation`, `Development`, `Insights`) with active route highlighting (`aria-current="page"`) and compact icon-only collapse toggle.
- **Responsive Mobile Drawer (`MobileNav`):** Accessible Radix Dialog `Sheet` triggered on `< lg` viewports, closing automatically when navigating to a route.
- **Sticky Top Header:** Displays mobile menu trigger, dynamic `Breadcrumbs`, live `HealthIndicator`, and `ThemeToggle`.
- **Accessibility:** Includes a `Skip to main content` link targeting `#main-content`, semantic `<header>`, `<nav>`, `<aside>`, and `<main>` landmarks, `aria-live="polite"` health announcements, accessible `aria-label` attributes on icon-only controls, and global `:focus-visible` outlines.

---

## 4. Design System

- **Palette:** Neutral zinc surfaces (`#fafafa` / `#ffffff` in light mode, `#09090b` / `#111114` in dark mode) with 1px borders (`#e4e4e7` / `#27272a`) and semantic status badges for `checking`, `healthy` (emerald), `degraded` (amber), and `unavailable` (red).
- **Typography:** `Geist` sans-serif for UI copy and `Geist Mono` (`tabular-nums`) for API URLs, HTTP codes, and timestamps.
- **Restraint:** Avoids decorative gradients, neon accents, fake benchmark metrics, and non-functional controls.

---

## 5. API Integration & Error Handling

### Typed Client (`lib/api/client.ts`)
- Wraps native `fetch` with normalized base URL (`appConfig.apiBaseUrl`), `Accept: application/json`, and `cache: "no-store"`.
- **Timeouts & Cancellation:** Combines a per-request `AbortController` timer (`defaultRequestTimeoutMs = 5000`) with an optional caller `AbortSignal` so unmounting components cancel in-flight requests cleanly.
- **Safe JSON Parsing:** Reads response text and parses JSON inside `try/catch`, throwing `ApiClientError` with `code: "PARSE_ERROR"` on malformed payloads.
- **Mutation Safety:** Provides `get`, `post`, `put`, `patch`, and `delete` methods without automatic retries on unsafe mutation requests.
- **Structured Error Codes:** `ABORTED`, `TIMEOUT`, `NETWORK_ERROR`, `HTTP_ERROR`, `PARSE_ERROR`, preserving HTTP status and FastAPI `detail` strings.

### Health Integration (`lib/api/health.ts` & `useSystemHealth`)
- Queries `GET /api/health` (expected JSON: `{ "status": "healthy", "service": "AgentBench AI", "database": "connected" }`).
- Distinguishes four UI states:
  - `checking`: Initial probe in progress before a response arrives.
  - `healthy`: HTTP `200` with `status === "healthy"` and `database === "connected"`.
  - `degraded`: Backend responded with HTTP error (for example, `503` `"Database connection failed"`) or an unexpected payload.
  - `unavailable`: Network failure, timeout, CORS block, or unreachable server.
- `SystemHealthProvider` shares a single `useSystemHealth` instance across the header indicator and dashboard overview so polling (`30s`, paused when tab is hidden) never fires duplicate requests.

### Route Error Boundary (`app/error.tsx`)
- Catches unexpected rendering errors inside routes and provides a `Try Again` recovery button without crashing the outer document.

---

## 6. Environment Configuration & CORS Flow

```text
Browser (http://localhost:3000 or http://127.0.0.1:3000)
  │  NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8000
  ▼
FastAPI CORSMiddleware (allow_origins=settings.CORS_ALLOWED_ORIGINS, allow_credentials=False)
  │
  ▼
GET /api/health ──► SQLAlchemy Session (SELECT 1) ──► PostgreSQL 17
```

- `frontend/.env.example` documents `NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8000`.
- `frontend/.gitignore` ignores `.env*` while explicitly keeping `!.env.example` tracked.
- Never place database passwords, LLM API keys, or private tokens in `NEXT_PUBLIC_*` environment variables.
- Backend `Settings.CORS_ALLOWED_ORIGINS` (`backend/app/core/config.py`) defaults to `["http://localhost:3000", "http://127.0.0.1:3000"]` with `allow_credentials=False` and no wildcard origins.
