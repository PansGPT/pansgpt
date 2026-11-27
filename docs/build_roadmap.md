# PansGPT — Complete Build Roadmap (Engine-First)

> **2026-11-19 inline tool presentation:** Compose, sent messages and edits use persistent inline action prefixes; library PDF cards retain their appearance during editing. [Behavior and verification](chat-message-selections-and-draft-uploads-2026-11-19.md).

> **2026-11-20 artifact recovery:** Checkpoint completed material before announcing it, finish artifact batches without a second acknowledgement model, and retain usable output with a quiet partial-completion notice if subsequent work fails. Capacity-store retries use an idempotent receipt and retain quota/privacy gates. [Contracts and verification](chat-tool-recovery-2026-11-19.md#20-november-artifact-preservation-amendment). Hosted acceptance remains open.

> **2026-11-19 private-stream recovery:** Allow fallback after thinking/activity-only failures, retain Retry for wrapped outages, and log safe Google status/reasons. [Incident and verification](chat-private-stream-failover-2026-11-19.md).

> **2026-11-19 message selections and uploads:** Persist authorized tool/source selections with each question; restore them across Retry and editing; upload and normalize files before Send. Restore intent/path and reranking summaries. [Contracts and verification](chat-message-selections-and-draft-uploads-2026-11-19.md). Hosted acceptance remains open.

> **2026-11-19 activity and logs:** Keep task-specific public headings visible during generation, surface observed activity without private reasoning, and show delayed-response hints separately. Restore readable coloured local logs and coalesce streaming usage at INFO. [Contracts and verification](chat-activity-and-readable-logs-2026-11-19.md).

> **2026-11-19 tool recovery:** Extend the bounded agent tool loop, fit generation output atomically to remaining quota, and wait briefly for eligible capacity without replaying completed tools. Read-only searches preserve Retry; provider failover alone leaves thinking unchanged. [Implementation and verification](chat-tool-recovery-2026-11-19.md). Live provider availability remains an external gate.

> **2026-11-19 FlashRank compatibility:** Corrected rejection of macOS metadata in the official model package. Real ONNX warmup, basic synthetic reranking and cached reload were verified locally. [Defect and evidence](flashrank-package-metadata-2026-11-19.md). Hosted/model-provenance and broader quality gates remain open.

> **2026-11-18 extended chat systems audit:** Shared account throttles, real Redis quota tests, bounded database recovery, persistent atomic model caching and isolated reranking work address additional startup/resource failures. Auxiliary chat inference participates in quota admission. [Evidence and explicit remaining release gates](chat-system-audit-2026-11-18.md). A live model download still failed on the tested network; neural warmup is not certified.

> **2026-11-18 chat reliability audit:** API-owned generation, owned snapshots and explicit Stop preserve offscreen responses; failed-question recovery, bounded provider startup/capacity handling and content-free request/run diagnostics are locally implemented. [Failure/UI matrix, live measurements, verification and remaining hosted/device gates](chat-reliability-audit-2026-11-18.md). Worker-local recovery does not certify durable distributed jobs or universal answer accuracy.

> **2026-11-18 rich chat outputs:** Shared normal/study message cards cover existing flashcards, charts/diagrams, mnemonics, chemical metadata, notes and generated files, with compact public tool activity. Local output validation and SSE/history compatibility are included. [Scope, verification and release limits](chat-rich-outputs-2026-11-18.md). Phase completion and hosted acceptance remain separate.

> **2026-11-16 mobile Settings and saved copies:** Privacy/Data management uses the existing mobile subpage pattern; verified auth-state handling preserves saved PDFs through startup/profile outages. Archive Open and private upload preview/download actions are locally implemented. [Contracts, evidence and hosted/device gates](settings-mobile-and-downloads-2026-11-16.md).

> **2026-11-16 Settings review and study recovery:** Correct local storage accounting/removal, scoped management recovery and pagination; retain unsaved quiz answers across client navigation, restore failed snip questions, and clear successful quiz retry errors. Local verification and remaining Settings/hosted gates: [review record](settings-review-and-study-recovery-2026-11-16.md).

> **2026-11-15 conversation voice:** Normal and study chat share a senior-colleague voice across direct and generated answers. Selected history is preserved; four final live synthetic exchanges were reviewed alongside API regressions. [Scope, output examples and limits](chat-voice-2026-11-15.md).

> **2026-11-15 chat reliability:** Run cleanup, recoverable failed questions and naming, separated study history, immediate question actions, scoped conversation loading and bounded provider recovery are implemented and locally verified. [Contracts, verification and remaining hosted gates](chat-lifecycle-recovery-2026-11-15.md).

> **2026-11-06 Quiz queue:** Recovered the saved five-question local quiz by starting its missing worker; hardened the API handoff against cold Redis connection timeouts. [Diagnosis and verification](quiz-queue-recovery-2026-11-06.md).

> **2026-11-05 implementation:** Local Quiz loading is restored and user-confirmed after explicit flag/client-key configuration. Restore the pre-consolidation Library layout with later header refinements; task paging, serialized saves and neutral keyboard focus are in verification. Timetable UI remains deferred and streak behavior will be discussed after implementation. [Scope, contracts and verification](tasks-2026-11-05.md).

> **2026-11-04 consolidation:** Integrate remaining local/remote branch histories into main while preserving current contracts, verified fixes and open release gates. [Scope and validation](all-branches-consolidation-2026-11-04.md).

> **2026-10-30 Learn/Home integration:** Combine the current Learn/Home, Library and Settings branch with the merged quiz/chat work. Preserve both API exports and database CI suites; existing hosted/device/live-generation gates remain open. [Integration record](learn-home-integration-2026-10-30.md).

> **2026-10-30 quiz recovery:** Bounded retry spending, Redis pickup recovery, quality-aware provider fallback and backend-compiled matrix drafts. Public quiz contracts are unchanged. [Verification and saved-request outcome](quiz-recovery-audit-2026-10-29.md).

> **2026-10-29 development startup:** `pnpm dev` includes frontend, API and supervised quiz worker; an optional Docker worker config supports an existing host. [Lifecycle checks and hosting limits](development-startup-2026-10-29.md).

> **2026-10-28 Gemma correction:** Bounded 30-second Google quiz attempts, explicit minimal thinking, isolated local timeouts and sanitized upstream status reporting. [Verification and live outcome](quiz-gemma-deadlines-2026-10-28.md).

> **2026-10-28 queue incident:** Automatic inventory is now opt-in to preserve shared daily capacity; preparation shows AI service waits. [Runtime evidence, fixes and remaining provider blockage](quiz-capacity-incident-2026-10-28.md).

> **2026-10-28 complete quiz delivery:** New attempts require the complete requested question set. Internal batches remain recoverable; progress-aware capacity rechecks avoid unnecessary durable waits. [Behavior, validation and remaining latency limits](quiz-complete-set-2026-10-28.md).

> **2026-10-28 course coverage/freshness:** Course-neutral instructions, stratified material sampling, spread-out generation batches, versioned bank reuse and owner-scoped full generated-question history are locally verified. [Contract, evidence and limits](quiz-coverage-and-freshness-2026-10-28.md).

> **2026-10-28 quiz reliability:** Compact strict Groq output, matrix token/batch sizing, adaptive malformed-batch recovery and durable capacity retries are locally verified. API, real PostgreSQL and browser evidence plus remaining hosted gates: [quiz reliability hardening](quiz-reliability-2026-10-28.md).

> **Source of Truth**: Every decision in this roadmap is drawn directly from [`implementation_plan.md`](implementation_plan.md).
> **Core Philosophy**: Backend foundations and API tests gate live integration. Frontend and backend coding may proceed in parallel against agreed typed contracts and explicit sample data.
> **Budget**: $0 pilot with operator-managed workers. Provider privacy eligibility and account compute allocation must be verified before hosted use.

## Phase 0?7 remediation gate ? 20 October 2026

The [audit](phase-0-7-audit-2026-10-20.md) is historical evidence. The [remediation record](phase-0-7-remediation-2026-10-20.md) maps each finding to its fix and remaining verification.

1. Authorization and token verification, SQL grants/RLS boundaries, and honest persistence results.
2. Strict provider privacy, configuration and actual CI coverage.
3. Durable ingestion delivery, lease-safe retries/replacement and visible image completeness.
4. Provider-native streaming/tools, grounded retrieval, quotas, safe output and credit recovery.
5. Invitation redemption, retention, native authentication lifecycle and contract synchronization.
6. Run offline gates, replay the complete Supabase history/seed and real DB contracts, then verify approved providers and the staging journey.

- [x] Implement source corrections and explicit unavailable behavior for unsupported clinical handlers.
- [x] Enforce provider privacy policy: Google/Gemini has a user-approved retention exception (22 October); every other unverified provider remains blocked. See [privacy register](provider-privacy.md#google-retention-exception---22-october-2026).
- [x] Replay all 31 migrations and seed in disposable Supabase; 12 database contracts passed in [CI](https://github.com/PansGPT/pansgpt/actions/runs/39423479706).
- [x] Import and commit authoritative CI-generated types on the verification branch; 50 table contracts, 18 RPC declarations and six TypeScript workspace checks passed.
- [x] Apply the 15 pending staging migrations through the Supabase CLI; all 31 are recorded. Verify RLS/grants/indexes/schedules and preserve checksums for 4 documents and 275 chunks. See [database verification](database-verification-2026-10-20.md).
- [x] Verify ARQ retries/restarts and cancellation on disposable GitHub Actions services: [24 checks passed](https://github.com/PansGPT/pansgpt/actions/runs/39512003760). No staging keys uploaded; Oracle hosting remains deferred. This does not certify hosted document ingestion or continuous worker availability.
- [ ] Record provider privacy evidence, then test approved live integrations within an agreed budget.
      Google/Gemini no longer requires ZDR by explicit user decision; live integration remains unverified. Local Groq Global ZDR was user-confirmed on 22 October; see the [scoped attestation](provider-privacy.md#local-groq-attestation---22-october-2026). Other providers still require ZDR; hosted verification and live integration gates remain open.
- [ ] Verify native OAuth callback, refresh, secure persistence and logout on real devices; unit protocol tests are insufficient.
- [ ] Confirm staging health, worker recovery, PDF conversion and upload ? approved ingestion ? chat in the deployed environment.
- [x] Earlier remediation entries synchronized by the user's Notion-connected agent (reported receipt; not independently read back here).
- [x] Database verification synchronized by the user's Notion-connected agent (reported receipt; not independently read back here).
- [ ] Synchronize the new staging deployment and worker verification follow-ups; phases remain Testing while release gates are pending.

The earlier hold on phase 8?17 development is superseded for contract-first frontend coding by the user-approved 22 October workflow below. Phase 0?7 completion certification and live feature release still require the applicable gates; mock UI does not close them.

On 21 October the user approved completing the remaining Phase 9.2 shared-library primitives. That library work is verified; new product routes and app-shell integration retain the staging gate.

---

## 🧭 The Engine-First Principle

Backend foundations and verified APIs remain delivery dependencies. The user approved parallel frontend coding on 22 October 2026: agree a feature's typed contracts, states and acceptance criteria first, then implement frontend fixtures and backend services in parallel.

```
Foundations → Agreed contracts → Frontend with mocks + Backend implementation
           → API/security verification → Live integration → Release verification
```

For PansGPT:

```
1. Set up environments (dev, staging, production)
2. Scaffold the monorepo + CI tooling
3. Lock secrets and config validation
4. Build the database foundation (schema, RLS, migrations)
5. Build the document ingestion engine (R2, PyMuPDF, 8-stage pipeline, gemini-embedding-2, HNSW) <!-- [EMBED FIX] -->
6. Build the AI/LLM orchestration engine (Groq → Google → OpenRouter, tools, SSE)
7. Build the auth backend (JWKS, JWT, RBAC role guards)
8. Verify all three engines work via pytest API tests before live integration
9. Build the walking skeleton web UI (sign up → upload → chat → AI response on staging)
10. Build each full UI against agreed contracts; integrate with proven APIs as they pass their gates
11. Add mobile (Expo), then desktop (Electron), then payments, email, SEO
12. Security hardening, observability, load testing, launch
```

Use `../pansgpt-eli` as a reference for flows and data shapes, adapting selected code to the current architecture and design tokens. Frontend previews must label synthetic data, keep unfinished live paths disabled or identified, and never mask real API failures. See [the legacy reuse handoff](legacy-reuse-and-parallel-development-2026-10-22.md) for evidence, schema mismatches and the cofounder workflow. Mock-only work does not complete a feature or authorize a legacy database import.

---

## 🌍 Platform Build Priority

| Priority | Platform                  | Decision                                                                                   |
| :------: | ------------------------- | ------------------------------------------------------------------------------------------ |
| **1st**  | **Web (Next.js 16.3.8)**  | Fastest iteration. No app store delays. Proves product-market fit first. SEO-discoverable. |
| **2nd**  | **Mobile (Expo SDK 52+)** | Students are mobile-heavy for daily study. Built once web features are stable.             |
| **3rd**  | **Desktop (Electron 33)** | Offline-first power users. ~90% code share with web. Sequenced last.                       |

> [!IMPORTANT]
> All three platforms share the **same FastAPI backend engines**. Engines are built once. Web, Mobile, and Desktop are UI layers on top of those engines.
> **Clients never call LLM providers directly. All AI calls go through FastAPI.**

---

## 🌐 Environment Architecture

Before writing a single line of product code, understand the three-tier environment system.

### The Three Environments

```
┌─────────────────────────────────────────────────────────────┐
│  LOCAL DEV          STAGING                PRODUCTION        │
│  ──────────         ───────                ──────────        │
│  Your laptop        Shared test env        Real students     │
│                                                              │
│  Supabase:          Supabase:              Supabase:         │
│  Local Docker       Hosted Free Project #1 Hosted Free #2   │
│  (supabase start)                                            │
│                                                              │
│  FastAPI:           Render staging svc     Render prod svc   │
│  localhost:8000                                              │
│                                                              │
│  Next.js:           Vercel Preview URL     Vercel Production  │
│  localhost:3000      (every PR gets one)   (custom domain)   │
└─────────────────────────────────────────────────────────────┘
```

### Code Promotion Flow

```
Developer codes locally
        │  git push → open Pull Request
        ▼
GitHub Actions CI (lint + typecheck + pytest + next build)
        │  CI MUST PASS — merge blocked if it fails
        │
        ├──► Vercel auto-creates a Preview URL for this PR
        │
        ▼
PR reviewed + CI green → merged to main
        │
        ├──► Migrations applied to target environment via CLI (BEFORE code deploy)
        ├──► Vercel auto-deploys apps/web to production
        └──► Render auto-deploys apps/api to production
```

> [!CAUTION]
> **Migrations always run BEFORE the new code is deployed.** Schema is updated first. Code is deployed second.
> Staging and Production **never** share a database, Sentry project, or payment keys.

### Supabase Free Tier Constraints (Real-World)

- **Exactly 2 free hosted projects per org** → Project #1 = Staging, Project #2 = Production
- **Local dev uses `supabase start` (Docker)** — never burns a hosted project slot
- **Free projects pause after 7 days of inactivity** — unpause staging manually before test runs
- **500MB database ceiling** — pgvector embeddings (1536d × many chunks) approach this with real course documents <!-- [DIM 1536] -->
- **First expected paid milestone**: Supabase Pro ($25/mo) when document volume hits the limit

### Render Free Tier Constraints

- 750 free instance hours/month (exact 24/7 for one service)
- **Sleeps after 15 minutes of inactivity** — cold start delay ~1 minute
- **Keep-alive strategy**: cron-job.org (free) pings `GET /health/ready` every 10 minutes
- Render Free hosts the API only; background workers need a separate eligible host. Actions currently runs isolated staging checks, with Oracle hosting deferred.

---

## 📋 Phase Overview

Phase numbers describe the long-term roadmap. The [V1 acceptance ledger](v1-stabilization-stage-5-2026-11-27.md#v1-acceptance-ledger) records current implementation, local evidence and release gates. Phase 10A covers the Home dashboard. Phase 10B covers the PDF Reader.

|    #    | Phase                         |                        Status                         | What Gets Built                                                                                          | Gate Before Continuing                                                         |
| :-----: | ----------------------------- | :---------------------------------------------------: | -------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------ |
|  **0**  | Local Dev Environment         |           Source fixes; live gates pending            | Every developer runs the full stack locally                                                              | All services start without errors                                              |
|  **1**  | Monorepo Scaffold + CI        |           Source fixes; live gates pending            | Repo structure, turbo.json, git hooks, PR templates, blocking CI                                         | CI passes on an empty repo push                                                |
|  **2**  | Secrets + Config              |           Source fixes; live gates pending            | `.env.example`, Pydantic BaseSettings, `@t3-oss/env-nextjs`, per-env isolation                           | App refuses to start with missing vars                                         |
|  **3**  | Environments Wired            |           Source fixes; live gates pending            | Local, staging, production Supabase + Vercel + Render deployment                                         | Staging URL is reachable; `/health/ready` returns 200                          |
|  **4**  | Database Foundation           |               Testing; DB gates passed                | All migrations, RLS policies, enums, indexes, seed data, 50 tables, 3-pool hybrid search, credit ledger  | `supabase db reset` succeeds locally; migrations apply cleanly to staging      |
|  **5**  | Document Ingestion Engine     |           Source fixes; live gates pending            | R2 storage, PyMuPDF, PDF pipeline, `gemini-embedding-2` (1536d) HNSW — multi-format, ARQ worker pipeline | A PDF can be uploaded and fully indexed via pytest API test                    | <!-- [DIM 1536] --> |
| **6A**  | AI Engine Foundation          |           Source fixes; live gates pending            | Groq/Google/OpenRouter failover, 1536d vector search, basic SSE, guard, acronym normalizer               | Streamed AI response over a document works via pytest API test                 | <!-- [DIM 1536] --> |
| **6B**  | AI Engine Advanced            |           Source fixes; live gates pending            | Hybrid RAG (FTS+Trigram+RRF), tools.py, multi-turn loop, AI skills, ZDR, Whisper                         | All tools callable by LLM; agentic loop works with 5 turns                     |
|  **7**  | Auth Backend                  |           Implemented / hosted Auth pending           | JWKS, JWT validation, RBAC role guards, per-client API keys                                              | `GET /auth/me` returns correct user on staging; role guards reject wrong roles |
|  **8**  | Walking Skeleton Web UI       |            Testing: staging slice pending             | Thin auth + upload + chat — proves all 3 engines together                                                | Student signs up, uploads a doc, gets an AI response — on staging              |
|  **9**  | Design System + App Shell     |        Library verified; app integration gated        | OKLCH tokens, atomic components, 3 themes, navigation                                                    | Core screens navigable with real design                                        |
| **10A** | Student Home (Web)            | Implemented / hosted cross-feature acceptance pending | Profile-scoped recents, agenda, conversation entry and study activity                                    | A new student sees authorized materials and timetable                          |
| **10B** | PDF Reader (Web)              |     Locally verified / hosted and device pending      | 4-layer virtualized reader, highlights, AI sidebar, snip-to-chat                                         | Student opens, reads, highlights, and Snips to Chat                            |
| **11**  | AI Chat Interface (Web)       |    Locally verified / hosted and academic pending     | `assistant-ui`, streaming, `<BranchPicker />`, voice, generative UI skills                               | Student chats with the AI; branch navigation works                             |
| **12**  | Learn Mode (Web)              |                   Deferred from V1                    | Section outline, explanations, check questions, mastery ring                                             | Student studies a section and answers recall checks                            |
| **13**  | Quiz System (Web)             |    Locally verified / hosted and academic pending     | Async ARQ job, 5 formats, timed interface, results, share card                                           | Student generates and completes a quiz                                         |
| **14**  | Notes (Web)                   |                   Deferred from V1                    | Tiptap editor, idb-keyval offline, sync-on-reconnect                                                     | Student writes, edits, and syncs a note                                        |
| **15**  | Timetable + Dashboard (Web)   |        Implemented / see V1 acceptance ledger         | Schedule engine, home page, recents carousel, tasks list                                                 | Home page shows real timetable and recent activity                             |
| **16**  | Portals                       |        Implemented / hosted Governance pending        | Lecturer submission, admin management, super admin                                                       | Lecturer submits → admin approves → document enters ingestion                  |
| **17**  | Settings + Profile + Feedback |    Implemented / hosted and privacy review pending    | Profile, preferences, session management, CSAT, feedback triage                                          | Student updates profile and theme; feedback lands in admin                     |
| **18**  | Credits + Payments            |  Chat ledger implemented / payment decision pending   | Double-entry credit ledger, Paystack, Flutterwave                                                        | Student purchases credits and spends them on AI                                |
| **19**  | Email System                  |                      ⏳ Pending                       | Resend, React Email templates, ARQ worker queue                                                          | Welcome email arrives after signup                                             |
| **20**  | Mobile (Expo)                 |                   Deferred from V1                    | Auth, PDF reader, chat, quiz, notes, timetable, widgets                                                  | Full student journey works on iOS + Android                                    |
| **21**  | Desktop (Electron)            |                   Deferred from V1                    | Offline SQLite, PDF cache, background sync, auto-updater                                                 | Full offline study session works without internet                              |
| **22**  | PWA + Offline (Web)           |                      ⏳ Pending                       | `@serwist/next`, caching tiers, IndexedDB outbox                                                         | Web app installs and key flows work offline                                    |
| **23**  | Public Pages + SEO            |                      ⏳ Pending                       | Landing, pricing, about, JSON-LD, Open Graph, sitemap                                                    | Public pages indexed by Google with correct metadata                           |
| **24**  | Security Hardening            |                      ⏳ Pending                       | CORS, headers, rate limits, NDPA 2023, dependency scan                                                   | Security checklist cleared                                                     |
| **25**  | Observability + Monitoring    |                      ⏳ Pending                       | Sentry, PostHog, Better Uptime, structlog, keep-alive                                                    | Errors visible, events tracked, uptime alerting live                           |
| **26**  | Performance + Load Testing    |                      ⏳ Pending                       | Lighthouse, k6, EXPLAIN ANALYZE                                                                          | p95 API < 500ms; Lighthouse performance > 90                                   |
| **27**  | Pre-Launch Checklist          |                      ⏳ Pending                       | Full checklist verification                                                                              | Every item checked                                                             |
| **28**  | Production Launch 🚀          |                      ⏳ Pending                       | DNS live, migrations applied, smoke tested                                                               | Real students using the app                                                    |
| **29**  | Post-Launch Iteration         |                      ⏳ Pending                       | Feature flags, DORA metrics, incident process                                                            | Sustainable delivery culture active                                            |

---

## ⚙️ PHASES 0–6 — Exhaustive Build Checklist

> Every item below is an atomic buildable task. [x] records source implementation or historical evidence; it does not certify current deployment. [ ] = outstanding verification or work. [~] = partial. The remediation gate below controls phase sign-off.
> For design decisions and technical detail on any item, see [implementation_plan.md](implementation_plan.md).

# PansGPT — Roadmap Phases 0–6

| Phase        | Status  |
| ------------ | ------- |
| **Phase 0**  | ✅ Done |
| **Phase 1**  | ✅ Done |
| **Phase 2**  | ✅ Done |
| **Phase 3**  | ✅ Done |
| **Phase 4**  | ✅ Done |
| **Phase 5**  | ✅ Done |
| **Phase 6A** | ✅ Done |
| **Phase 6B** | ✅ Done |

---

### 0.0 Stack Decisions Review

> 📖 See implementation_plan.md § Section 1 — Stack Decisions (L379)

- [x] Read and understand Section 1 (Stack Decisions) in full before any setup
- [x] Confirm chosen stack: Next.js 16.3.8, Expo SDK 52, Electron 33, FastAPI, Supabase, Cloudflare R2, Upstash Redis
- [x] Confirm AI providers: Gemma 4 (Google AI Studio), Groq, OpenRouter, Gemini Embedding 2 (1536d) <!-- [DIM 1536] -->
- [x] Confirm all third-party services have free-tier accounts created: Supabase, Render, Vercel, Cloudflare R2, Upstash Redis, Google AI Studio, Groq, OpenRouter, Tavily, Paystack, Resend, Sentry, PostHog

### 0.1 Node.js & Package Manager

> 📖 See implementation_plan.md § Local Dev Environment

- [x] Install Node.js via nvm
- [x] Pin Node.js version in `.nvmrc` at repository root | file: .nvmrc
- [x] Add `.node-version` file at repository root or apps | file: .node-version
- [x] Install pnpm globally and declare package manager (`pnpm@11.9.0`) | file: package.json
- [x] Set engine constraints (Node `>=20.0.0`, pnpm `>=9.0.0`) | file: package.json

### 0.2 Python Environment

> 📖 See implementation_plan.md § Local Dev Environment

- [x] Pin Python version to 3.12 | file: apps/api/.python-version
- [x] Require Python 3.12+ and verify the API under Python 3.12 | file: apps/api/pyproject.toml
- [x] Install Python dependency manifests for FastAPI | file: apps/api/requirements.txt, apps/api/pyproject.toml
- [x] Generate and commit `uv.lock` dependency lockfile via `uv lock` | file: apps/api/uv.lock

### 0.3 Local Supabase Stack

> 📖 See implementation_plan.md § Local Dev Environment

- [x] Install and verify Supabase CLI 2.116.0.
- [ ] Install a local container runtime on this developer host; disposable Docker execution is verified in CI.
- [x] Configure local Supabase Docker infrastructure | file: supabase/config.toml
- [x] Configure local Supabase UNIJOS seed data | file: supabase/seed.sql

### 0.4 Docker Setup

> 📖 See implementation_plan.md § Local Dev Environment

- [x] Create `docker-compose.yml` for local development orchestration | file: docker-compose.yml

### 0.5 IDE & Editor Config

> 📖 See implementation_plan.md § Local Dev Environment

- [x] Configure shared VS Code settings (`editor.formatOnSave: true`, Prettier for TS/TSX, Ruff for Python) | file: .vscode/settings.json
- [x] Configure VS Code recommended extensions (ESLint, Prettier, Tailwind CSS, Ruff, Python, Pylance) | file: .vscode/extensions.json
- [x] Add `eamodio.gitlens` to recommended VS Code extensions | file: .vscode/extensions.json
- [x] Add `supabase.supabase-vscode` to recommended VS Code extensions | file: .vscode/extensions.json

### 0.6 Developer Documentation

> 📖 See implementation_plan.md § Local Dev Environment

- [x] Write root onboarding README covering prerequisites, local setup, service start commands, and testing | file: README.md
- [x] Write root contributing guide detailing branching strategy, conventional commit conventions, and DoD | file: CONTRIBUTING.md
- [x] Write developer playbook documentation for migrations, FastAPI routing, and Web-to-API client integration | file: docs/dev-playbook.md
- [x] Add instructions for "how to add a shared type" to developer playbook | file: docs/dev-playbook.md
- [x] Add instructions for "how to add a feature flag" to developer playbook | file: docs/dev-playbook.md
- [x] Add instructions for "how to debug SSE streaming" to developer playbook | file: docs/dev-playbook.md
- [x] Create root-level `Makefile` or `scripts/` directory for developer convenience workflows | file: Makefile, scripts/dev.ps1
- [x] Add Next.js dev server script (`next dev --port 3000`) | file: apps/web/package.json
- [x] Add FastAPI application entrypoint exposing `/health` and OpenAPI documentation at `/docs` | file: apps/api/app/main.py

---

### 1.1 Turborepo & Workspace Structure

> 📖 See implementation_plan.md § Monorepo Scaffold + CI

- [x] Initialize Git repository with `main` as default branch and configure GitHub remote | file: .git/config
- [x] Configure repository code ownership rules (`CODEOWNERS`) | file: .github/CODEOWNERS
- [x] Define Turborepo monorepo pipeline with `build`, `dev`, `lint`, `typecheck`, `test`, `clean` tasks | file: turbo.json
- [x] Define pnpm workspace linking `apps/*` and `packages/*` with `allowBuilds` | file: pnpm-workspace.yaml

### 1.2 Application Packages

> 📖 See implementation_plan.md § Monorepo Scaffold + CI

- [x] Scaffold Next.js 16.3.8 App Router web application workspace (`@pansgpt/web`) | file: apps/web/package.json
- [x] Scaffold Expo SDK 52 mobile application workspace (`@pansgpt/mobile`) | file: apps/mobile/package.json
- [x] Scaffold Electron 33 desktop application workspace (`@pansgpt/desktop`) | file: apps/desktop/package.json
- [x] Scaffold FastAPI Python backend service workspace (`pansgpt-api`) | file: apps/api/pyproject.toml

### 1.3 Shared Config Packages

> 📖 See implementation_plan.md § Monorepo Scaffold + CI

- [x] Scaffold shared design system primitives package (`@pansgpt/ui`) | file: packages/ui/package.json
- [x] Scaffold shared TypeScript schemas, API contracts, and Supabase DB types (`@pansgpt/types`) | file: packages/types/package.json
- [x] Scaffold database migrations, RLS policies, and seed data package (`@pansgpt/database`) | file: packages/database/package.json
- [x] Scaffold shared ESLint configuration package (`@pansgpt/eslint-config`) | file: packages/eslint-config/package.json
- [x] Scaffold shared TypeScript configuration package (`@pansgpt/typescript-config`) | file: packages/typescript-config/package.json
- [x] Create shared Prettier configuration package or root-level configuration (`@pansgpt/prettier-config` & `.prettierrc`) | file: .prettierrc, packages/prettier-config
- [x] Create shared Tailwind preset configuration package (`@pansgpt/tailwind-config`) | file: packages/tailwind-config
- [x] Create root-level `.eslintrc.*` | file: .eslintrc.json
- [x] Create root-level `prettier.config.*` / `.prettierrc` | file: .prettierrc

### 1.4 Git Hooks & Commit Standards

> 📖 See implementation_plan.md § Monorepo Scaffold + CI

- [x] Configure Conventional Commits enforcing commit types | file: commitlint.config.js
- [x] Create Husky git hooks directory with `pre-commit` and `commit-msg` hooks | file: .husky/pre-commit, .husky/commit-msg
- [x] Ensure Husky is fully configured in root `package.json` | file: package.json
- [x] Install git hooks tooling (`husky`, `lint-staged`, `@commitlint/cli`, `@commitlint/config-conventional`) in root `package.json` `devDependencies` | file: package.json
- [x] Create `lint-staged` configuration file or add `lint-staged` key to `package.json` | file: .lintstagedrc.json
- [x] Add secret scanning pre-commit hook to scan staged files for secrets | file: tooling/check-secrets.py, .husky/pre-commit

### 1.5 GitHub CI Workflow

> 📖 See implementation_plan.md § Monorepo Scaffold + CI

- [x] Create GitHub Actions CI workflow running `code-quality` and `api-tests` on pushes/PRs to `main` | file: .github/workflows/ci.yml
- [x] Create GitHub Pull Request template with testing, risk, and phase checklists | file: .github/PULL_REQUEST_TEMPLATE.md
- [x] Create GitHub Issue template for bug reports with Sentry link prompts | file: .github/ISSUE_TEMPLATE/bug_report.md
- [x] Create GitHub Issue template for feature requests | file: .github/ISSUE_TEMPLATE/feature_request.md
- [x] Create Changelog following Keep a Changelog standard | file: CHANGELOG.md
- [x] Add CI `build-web` smoke check job running `next build` | file: .github/workflows/ci.yml
- [x] Add CI backend linting (`ruff check`) step | file: .github/workflows/ci.yml
- [x] Add Render keep-alive pinger workflow | file: .github/workflows/keep_alive.yml

### 1.6 Secret Scanning

> 📖 See implementation_plan.md § Monorepo Scaffold + CI

- [x] Add CI `security-scan` job running `gitleaks` | file: .github/workflows/ci.yml
- [x] Configure pre-commit secret scanning gate | file: tooling/check-secrets.py, .husky/pre-commit

### 1.7 Type Generation

> 📖 See implementation_plan.md § Monorepo Scaffold + CI

- [x] Create automated TypeScript type generation script from Supabase schema | file: tooling/gen-types.sh
- [x] Fix default target typo in type generation script (change `"2ocal"` to `"local"`) | file: tooling/gen-types.sh

---

### 2.1 Environment Templates (.env.example files)

> 📖 See implementation_plan.md § Secrets + Config

- [x] Create master Secrets Inventory document | file: docs/secrets-inventory.md
- [x] Create root environment variables template | file: .env.example
- [x] Create FastAPI engine environment template | file: apps/api/.env.example
- [x] Create Web application environment template | file: apps/web/.env.example
- [x] Create Mobile app environment template | file: apps/mobile/.env.example
- [x] Create Desktop app environment template | file: apps/desktop/.env.example
- [x] Configure Git secret discipline ignoring `.env`, `.env.local`, `.env.*.local` | file: .gitignore

### 2.2 API Config (Pydantic BaseSettings)

> 📖 See implementation_plan.md § Secrets + Config

- [x] Create Pydantic v2 `BaseSettings` configuration loader | file: apps/api/app/core/config.py
- [x] Remove hardcoded remote credentials from default field values to enforce fail-fast validation | file: apps/api/app/core/config.py
- [x] Add `PAYSTACK_WEBHOOK_SECRET` and `FLUTTERWAVE_WEBHOOK_SECRET` | file: apps/api/app/core/config.py
- [x] Add `TAVILY_API_KEY` (needed for search tool) | file: apps/api/app/core/config.py
- [x] Add `X_API_KEY_WEB`, `X_API_KEY_MOBILE`, `X_API_KEY_DESKTOP` (client identity headers) | file: apps/api/app/core/config.py
- [x] Fix embedding model name mismatch (`gemini-embedding-2` instead of `gemini-embedding-002`) | file: apps/api/app/core/config.py <!-- [EMBED FIX] -->

### 2.3 Web Config (@t3-oss/env-nextjs)

> 📖 See implementation_plan.md § Secrets + Config

- [x] Create Web environment schema parsing with Zod | file: apps/web/env.ts
- [x] Install `@t3-oss/env-nextjs` package | file: apps/web/package.json
- [x] Refactor `apps/web/env.ts` to use `@t3-oss/env-nextjs` for strict build-time validation | file: apps/web/env.ts
- [x] Remove fallback defaults in Web config to ensure fail-fast validation | file: apps/web/env.ts
- [x] Add `NEXT_PUBLIC_PAYSTACK_PUBLIC_KEY` and `NEXT_PUBLIC_FLUTTERWAVE_PUBLIC_KEY` | file: apps/web/env.ts
- [x] Add `X_API_KEY_WEB` | file: apps/web/env.ts

### 2.4 Mobile & Desktop Config

> 📖 See implementation_plan.md § Secrets + Config

- [x] Create Mobile environment configuration | file: apps/mobile/src/config/env.ts
- [x] Create Desktop environment configuration | file: apps/desktop/src/config/env.ts
- [x] Refactor Mobile `appConfig.ts` to use `expo-constants` integration instead of direct `process.env` lookups | file: apps/mobile/src/config/env.ts

### 2.5 Shared Config Package

> 📖 See implementation_plan.md § Secrets + Config

- [x] Create shared config or env package in `packages/` (e.g., `@pansgpt/config` or `@pansgpt/env`) | directory: packages/config

### 2.6 Fail-Fast Validation

> 📖 See implementation_plan.md § Secrets + Config

- [x] Ensure API startup fails fast on missing env vars | file: apps/api/app/core/config.py
- [x] Ensure Web build fails fast on missing env vars | file: apps/web/env.ts

### 2.7 Secret Hygiene

> 📖 See implementation_plan.md § Secrets + Config

- [x] Pre-commit secret scanning gate | file: tooling/check-secrets.py, .husky/pre-commit
- [x] CI secret scan workflow | file: .github/workflows/ci.yml
- [x] Enable GitHub Secret Scanning on GitHub repository (Enabled in GitHub Settings)

---

### 3.1 Local Environment

> 📖 See implementation_plan.md § Environments Wired

- [x] Configure local Supabase CLI | file: supabase/config.toml
- [x] Create `apps/web/.env.local` file | file: apps/web/.env.local

### 3.2 Health Check Endpoints

> 📖 See implementation_plan.md § Environments Wired

- [x] Implement FastAPI Liveness probe `GET /health/live` returning 200 OK | file: apps/api/app/main.py
- [x] Implement FastAPI Readiness probe `GET /health/ready` testing Postgres & Redis ping | file: apps/api/app/main.py
- [x] Write Healthcheck automated pytest suite (`test_health_live`, `test_health_ready`) | file: apps/api/tests/test_health.py

### 3.3 Staging: API (Render)

> 📖 See implementation_plan.md § Environments Wired

- [x] Write multi-stage production `Dockerfile` | file: apps/api/Dockerfile
- [x] Create Render infrastructure blueprint for staging web service (`pansgpt-api-staging`) | file: render.yaml
- [x] Define ARQ main/picture settings and isolated Actions verification; ongoing Linux worker hosting remains deferred. | files: `apps/api/workers/settings.py`, `.github/workflows/worker-verification.yml`
- [x] Use Docker build instruction (`env: docker`) in `render.yaml` instead of raw Python pip | file: render.yaml
- [x] Add missing environment variable declarations to `render.yaml` | file: render.yaml
- [ ] Configure Render GitHub connection and automated continuous deployment to staging | docs: docs/environments-setup.md ? current deployment must be reverified
- [ ] Verify public reachable Staging API Render URL (`https://pansgpt-api-staging.onrender.com`) | docs: docs/environments-setup.md ? current deployment must be reverified

### 3.4 Staging: Web (Vercel)

> 📖 See implementation_plan.md § Environments Wired

- [x] Configure Next.js Vercel monorepo build | file: apps/web/vercel.json
- [x] Configure Vercel GitHub connection for automated PR preview deployments | docs: docs/environments-setup.md
- [x] Set Staging environment variables in Vercel Preview and Render dashboards | docs: docs/environments-setup.md
- [ ] Verify public reachable Vercel Preview URL (Next.js 16.3.8 local build; hosted verification pending) | docs: docs/environments-setup.md ? current deployment must be reverified

### 3.5 Staging: Supabase

> 📖 See implementation_plan.md § Environments Wired

- [x] Confirm staging Supabase is reachable through pooler port 5432; CLI migrations and read-only catalog/data checks passed on 2026-10-20. Application deployment remains separate.

### 3.6 Production Provisioning

> 📖 See implementation_plan.md § Environments Wired

- [x] Add Production service specification to `render.yaml` | file: render.yaml
- [ ] Provision Production Supabase Hosted Project #2 _(Deferred to Phase 28 — Production Launch)_ | docs: docs/environments-setup.md
- [ ] Configure Production DNS and custom domain in Vercel _(Deferred to Phase 28 — Production Launch)_ | docs: docs/environments-setup.md

### 3.7 Monitoring & Keep-Alive

> 📖 See implementation_plan.md § Environments Wired

- [x] Create Keep-alive cron workflow | file: .github/workflows/keep_alive.yml
- [x] Configure automated health monitoring pinger for API and Web | file: .github/workflows/keep_alive.yml

---

### 4.1 Extensions & Types

> 📖 See implementation_plan.md § Database Foundation

- [x] Enable `uuid-ossp` extension | file: supabase/migrations/20260906090001_extensions_and_uuidv7.sql
- [x] Enable `pgcrypto` extension | file: supabase/migrations/20260906090001_extensions_and_uuidv7.sql
- [x] Enable `vector` extension | file: supabase/migrations/20260906090001_extensions_and_uuidv7.sql
- [x] Enable `pg_trgm` extension for Trigram Similarity Pool | file: supabase/migrations/20260911010001_phase4_database_foundation_complete.sql
- [x] Create `university_level` enum | file: supabase/migrations/20260906090001_extensions_and_uuidv7.sql
- [x] Create `user_role` enum | file: supabase/migrations/20260906090001_extensions_and_uuidv7.sql
- [x] Create `document_status` enum | file: supabase/migrations/20260906090001_extensions_and_uuidv7.sql
- [x] Create `ai_provider` enum | file: supabase/migrations/20260906090001_extensions_and_uuidv7.sql
- [x] Create `interaction_role` enum | file: supabase/migrations/20260906090001_extensions_and_uuidv7.sql
- [x] Create `skill_type` enum | file: supabase/migrations/20260906090001_extensions_and_uuidv7.sql
- [x] Create `quiz_job_status` enum | file: supabase/migrations/20260906090001_extensions_and_uuidv7.sql
- [x] Create `credit_tx_type` enum | file: supabase/migrations/20260911010001_phase4_database_foundation_complete.sql
- [x] Create `flashcard_card_type` enum | file: supabase/migrations/20260911010001_phase4_database_foundation_complete.sql

### 4.2 Core Tables

> 📖 See implementation_plan.md § Database Foundation

- [x] Create `universities` table | file: supabase/migrations/20260906090002_identity_and_tenancy.sql
- [x] Create `academic_terms` table | file: supabase/migrations/20260906090002_identity_and_tenancy.sql
- [x] Create `users` table | file: supabase/migrations/20260906090002_identity_and_tenancy.sql
- [x] Create `invitations` table | file: supabase/migrations/20260906090002_identity_and_tenancy.sql
- [x] Create `documents` table | file: supabase/migrations/20260906090003_content_and_ingestion.sql
- [x] Create `document_chunks` table (migrated to 1536d) | file: supabase/migrations/20261010030000_embedding_1536.sql <!-- [DIM 1536] -->
- [x] Create `document_sections` table | file: supabase/migrations/20260906090003_content_and_ingestion.sql
- [x] Create `document_notes` table | file: supabase/migrations/20260906090003_content_and_ingestion.sql
- [x] Create `document_highlights` table | file: supabase/migrations/20260906090003_content_and_ingestion.sql
- [x] Create `study_progress` table | file: supabase/migrations/20260906090004_learning_and_quizzes.sql
- [x] Create `quizzes` table | file: supabase/migrations/20260906090004_learning_and_quizzes.sql
- [x] Create `quiz_questions` table | file: supabase/migrations/20260906090004_learning_and_quizzes.sql
- [x] Create `quiz_attempts` table | file: supabase/migrations/20260906090004_learning_and_quizzes.sql
- [x] Create `quiz_generation_jobs` table | file: supabase/migrations/20260906090004_learning_and_quizzes.sql
- [x] Create `document_learn_progress` table | file: supabase/migrations/20260906090004_learning_and_quizzes.sql
- [x] Create `document_learn_pending_retests` table | file: supabase/migrations/20260906090004_learning_and_quizzes.sql
- [x] Create `ai_skills` table | file: supabase/migrations/20260906090005_ai_and_chat.sql
- [x] Create `chat_sessions` table | file: supabase/migrations/20260906090005_ai_and_chat.sql
- [x] Create `chat_messages` table | file: supabase/migrations/20260906090005_ai_and_chat.sql
- [x] Create `ai_telemetry` table | file: supabase/migrations/20260906090005_ai_and_chat.sql
- [x] Create `timetables` table | file: supabase/migrations/20260906090006_academic_operations_and_notes.sql
- [x] Create `student_tasks` table | file: supabase/migrations/20260906090006_academic_operations_and_notes.sql
- [x] Create `course_knowledge` table | file: supabase/migrations/20260906090006_academic_operations_and_notes.sql
- [x] Create `exam_restrictions` table | file: supabase/migrations/20260906090006_academic_operations_and_notes.sql
- [x] Create `general_notes` table | file: supabase/migrations/20260906090006_academic_operations_and_notes.sql
- [x] Create `system_settings` table | file: supabase/migrations/20260906090006_academic_operations_and_notes.sql
- [x] Create `system_settings_history` table | file: supabase/migrations/20260906090006_academic_operations_and_notes.sql
- [x] Create `audit_logs` table | file: supabase/migrations/20260906090006_academic_operations_and_notes.sql
- [x] Create `document_pages` table | file: supabase/migrations/20260910100001_phase5_ingestion_3072d.sql
- [x] Create `document_segments` table | file: supabase/migrations/20260910100001_phase5_ingestion_3072d.sql
- [x] Create `document_elements` table | file: supabase/migrations/20260910100001_phase5_ingestion_3072d.sql
- [x] Create `flashcards` table | file: supabase/migrations/20260911010001_phase4_database_foundation_complete.sql
- [x] Create `subscriptions` table | file: supabase/migrations/20260911010001_phase4_database_foundation_complete.sql
- [x] Create `user_credits` table | file: supabase/migrations/20260911010001_phase4_database_foundation_complete.sql
- [x] Create `credit_ledger` table | file: supabase/migrations/20260911010001_phase4_database_foundation_complete.sql
- [x] Create `credit_pricing` table | file: supabase/migrations/20260911010001_phase4_database_foundation_complete.sql
- [x] Create `credit_purchases` table | file: supabase/migrations/20260911010001_phase4_database_foundation_complete.sql
- [x] Create `exam_timetables` table | file: supabase/migrations/20260911010001_phase4_database_foundation_complete.sql
- [x] Create `ai_usage_daily_rollups` table | file: supabase/migrations/20260911010001_phase4_database_foundation_complete.sql
- [x] Create `user_preferences` table | file: supabase/migrations/20260911010001_phase4_database_foundation_complete.sql
- [x] Create `academic_level_history` table | file: supabase/migrations/20260911010001_phase4_database_foundation_complete.sql
- [x] Create `support_tickets` table | file: supabase/migrations/20260911010001_phase4_database_foundation_complete.sql
- [x] Create `support_ticket_replies` table | file: supabase/migrations/20260911010001_phase4_database_foundation_complete.sql
- [x] Create `csat_survey_responses` table | file: supabase/migrations/20260911010001_phase4_database_foundation_complete.sql
- [x] Create `email_logs` table | file: supabase/migrations/20260911010001_phase4_database_foundation_complete.sql
- [x] Create `email_suppressions` table | file: supabase/migrations/20260911010001_phase4_database_foundation_complete.sql
- [x] Create `user_email_preferences` table | file: supabase/migrations/20260911010001_phase4_database_foundation_complete.sql
- [x] Create `background_jobs` table | file: supabase/migrations/20261020091000_durable_ingestion.sql
- [x] Create `document_images` table | file: supabase/migrations/20261013233000_document_images.sql
- [x] Create `invitation_redemptions` table | file: supabase/migrations/20261020095000_invitation_redemption.sql
- [x] Create `storage_cleanup_jobs` table | file: supabase/migrations/20261020101000_retention_jobs.sql
- [x] Create `web_search_usage` table | file: supabase/migrations/20260922000004_create_web_search_usage.sql

### 4.3 RLS Policies

> 📖 See implementation_plan.md § Database Foundation

- [x] Create `uni_select` policy on `universities`
- [x] Create `users_select_self` policy on `users`
- [x] Revoke client profile mutations and remove `users_update_self`; privileged API writes own profile/role changes | file: supabase/migrations/20261020090000_authorization_boundaries.sql
- [x] Create `documents_select_student` policy on `documents`
- [x] Create `documents_admin_all` policy on `documents`
- [x] Create `chunks_select` policy on `document_chunks`
- [x] Create `notes_owner` policy on `document_notes`
- [x] Create `highlights_owner` policy on `document_highlights`
- [x] Create `study_progress_owner` policy on `study_progress`
- [x] Create `quizzes_owner` policy on `quizzes`
- [x] Create `quiz_questions_owner` policy on `quiz_questions`
- [x] Create `quiz_attempts_owner` policy on `quiz_attempts`
- [x] Create `quiz_jobs_owner` policy on `quiz_generation_jobs`
- [x] Create `chat_sessions_owner` policy on `chat_sessions`
- [x] Create `chat_messages_owner` policy on `chat_messages`
- [x] Create `student_tasks_owner` policy on `student_tasks`
- [x] Create `general_notes_owner` policy on `general_notes`
- [x] Create `timetables_select` policy on `timetables`
- [x] Create `ai_skills_select` policy on `ai_skills`
- [x] Create `settings_select` policy on `system_settings`
- [x] Create `pages_select` policy on `document_pages`
- [x] Create `segments_select` policy on `document_segments`
- [x] Create `elements_select` policy on `document_elements`
- [x] Create RLS policies for `document_sections` | file: supabase/migrations/20260911010001_phase4_database_foundation_complete.sql
- [x] Create RLS policies for `document_learn_progress` | file: supabase/migrations/20260911010001_phase4_database_foundation_complete.sql
- [x] Create RLS policies for `document_learn_pending_retests` | file: supabase/migrations/20260911010001_phase4_database_foundation_complete.sql
- [x] Create RLS policies for `academic_terms` | file: supabase/migrations/20260911010001_phase4_database_foundation_complete.sql
- [x] Create RLS policies for `invitations` | file: supabase/migrations/20260911010001_phase4_database_foundation_complete.sql
- [x] Create RLS policies for `course_knowledge` | file: supabase/migrations/20260911010001_phase4_database_foundation_complete.sql
- [x] Create RLS policies for `exam_restrictions` | file: supabase/migrations/20260911010001_phase4_database_foundation_complete.sql
- [x] Create RLS policies for `ai_telemetry` | file: supabase/migrations/20260911010001_phase4_database_foundation_complete.sql
- [x] Create RLS policies for `system_settings_history` | file: supabase/migrations/20260911010001_phase4_database_foundation_complete.sql
- [x] Create RLS policies for `audit_logs` | file: supabase/migrations/20260911010001_phase4_database_foundation_complete.sql
- [x] Create Admin write policies for `universities` | file: supabase/migrations/20260911010001_phase4_database_foundation_complete.sql
- [x] Create Admin write policies for `timetables` | file: supabase/migrations/20260911010001_phase4_database_foundation_complete.sql
- [x] Create Admin write policies for `ai_skills` | file: supabase/migrations/20260911010001_phase4_database_foundation_complete.sql
- [x] Create Admin write policies for `system_settings` | file: supabase/migrations/20260911010001_phase4_database_foundation_complete.sql
- [x] Create Admin write policies for `academic_terms` | file: supabase/migrations/20260911010001_phase4_database_foundation_complete.sql
- [x] Remove direct client user INSERT policy; Auth trigger/API own registration | file: supabase/migrations/20261020090000_authorization_boundaries.sql
- [x] Create complete tenant-isolation and owner RLS policies across all 14 new Phase 4 tables | file: supabase/migrations/20260911010001_phase4_database_foundation_complete.sql

### 4.4 Indexes

> 📖 See implementation_plan.md § Database Foundation

- [x] Create HNSW index on 1536d embeddings (`idx_document_chunks_hnsw`) using `embedding::halfvec(1536)` + `halfvec_cosine_ops` while storing source embeddings as `vector(1536)` <!-- [DIM 1536] -->
- [x] Create Full Text Search GIN index (`idx_document_chunks_fts`)
- [x] Create GIN Index on user roles (`idx_users_roles`)
- [x] Create Partial index on soft deletes (`idx_users_deleted`, `idx_documents_deleted`, `idx_chat_sessions_deleted`)
- [x] Create Active student tasks partial index (`idx_student_tasks_active`)
- [x] Create Pending ingestion partial index (`idx_documents_ingestion`)
- [x] Create Image hash deduplication partial index (`idx_chat_messages_image_hash`)
- [x] Create Learn retest queue partial index (`idx_learn_retests_queue`)
- [x] Create Foreign key and order lookup indexes
- [x] Create GIN Trigram index on `document_chunks.content` (`idx_document_chunks_trgm`) | file: supabase/migrations/20260911010001_phase4_database_foundation_complete.sql

### 4.5 Database Functions & RPCs

> 📖 See implementation_plan.md § Database Foundation

- [x] Create `uuid_generate_v7()` function
- [x] Create `current_user_has_role()` function
- [x] Create `current_user_university_id()` function
- [x] Create `match_document_chunks()` function (1536d) <!-- [DIM 1536] -->
- [x] Create `match_documents_global()` function (1536d) <!-- [DIM 1536] -->
- [x] Create `claim_document_ingestion()` function
- [x] Create `heartbeat_document_ingestion()` function
- [x] Create `purge_soft_deleted_records()` function
- [x] Create `prepare_document_reembed()` function
- [x] Create `match_documents_hybrid()` function (3-pool dense + FTS + trigram with RRF k=60) | file: supabase/migrations/20260911010001_phase4_database_foundation_complete.sql
- [x] Create `deduct_user_credits()` function (Atomic balance verification, idempotent debit journal, compensating refunds and reconciliation) | file: supabase/migrations/20260911010001_phase4_database_foundation_complete.sql

### 4.6 Triggers

> 📖 See implementation_plan.md § Database Foundation

- [x] Create `set_updated_at()` trigger function
- [x] Attach `trg_*_updated_at` to 13 tables
- [x] Attach `updated_at` triggers to `study_progress`, `document_learn_progress`, `course_knowledge`, `exam_restrictions`, `system_settings`, and all 12 applicable Phase 4 tables | file: supabase/migrations/20260911010001_phase4_database_foundation_complete.sql

### 4.7 Seed Data

> 📖 See implementation_plan.md § Database Foundation

- [x] Seed initial university for University of Jos (UNIJOS) | file: supabase/seed.sql
- [x] Seed default `system_settings` configuration | file: supabase/seed.sql
- [x] Preserve unsupported clinical skill registry rows as inactive in both migration and seed; allow only implemented backend handlers | files: supabase/seed.sql, supabase/migrations/20261020092000_skill_registry.sql
- [x] Fix `supabase/seed.sql` with clean schema-aligned columns and ON CONFLICT handling | file: supabase/seed.sql
- [x] Fix `course_knowledge` seed to match the actual schema | file: supabase/seed.sql
- [x] Seed sample documents and institutions with multi-tenant isolation support | file: supabase/seed.sql

### 4.8 Type Generation (supabase.ts)

> 📖 See implementation_plan.md § Database Foundation

- [x] Create type generation script: `tooling/gen-types.sh`
- [x] Generate `packages/types/src/supabase.ts` from the disposable migrated database; compare 50 table contracts and 18 RPC declarations against both disposable and staging catalogs | file: packages/types/src/supabase.ts

---

### ✋ Architecture Review Gate (Before Phase 5)

> 📖 See implementation_plan.md § Section 2 — System Architecture (L819)

- [x] Read and understand Section 2 (System Architecture) in full before building engines
- [x] Understand the 3-tier environment system: Local → Staging → Production
- [x] Understand the multi-client API architecture: all AI calls go through FastAPI, never directly from clients
- [x] Understand the data flow: Upload → R2 → ARQ Worker → Supabase → Vector Index → RAG → LLM → SSE → Client

---

### 5.1 R2 Cloud Storage

> 📖 See implementation_plan.md § Document Ingestion Engine

- [x] Implement S3-Compatible Client Engine | file: apps/api/app/engines/storage.py
- [x] Implement Canonical Storage Key Format `build_document_storage_key()`
- [x] Implement Presigned Upload URL (PUT) `generate_presigned_put_url()`
- [x] Implement Presigned Streaming URL (GET) `generate_presigned_get_url()`
- [x] Implement Direct Byte Transfer Methods (`download_bytes()`, `upload_bytes()`, `object_exists()`, `delete_object()`)
- [x] Implement Bucket Name Scoping based on environment
- [x] Implement Office Document Converted Path (`converted/{document_id}.pdf`) directory structure
- [x] Implement Direct Upload Complete Callback (`POST /api/v1/library/documents/{id}/complete`) API endpoint
- [x] Automate R2 CORS rules for web frontend origins

### 5.2 Document Upload API

> 📖 See implementation_plan.md § Document Ingestion Engine

- [x] Implement `POST /api/v1/library/upload` (mounted at `/library/upload` instead of `/documents/upload`) | file: apps/api/app/routers/library.py
- [x] Implement `GET /api/v1/library/{document_id}/pdf-url` | file: apps/api/app/routers/library.py
- [x] Implement `GET /api/v1/library/documents` | file: apps/api/app/routers/library.py
- [x] Implement `POST /api/v1/library/{document_id}/reembed` | file: apps/api/app/routers/library.py
- [x] Create `POST /api/v1/library/{id}/confirm-upload` or `process` endpoint to enqueue the background ingestion job
- [x] Implement `GET /api/v1/library/documents/{id}` endpoint to fetch single document metadata
- [x] Implement `PATCH /api/v1/library/documents/{id}` admin update endpoint
- [x] Implement `DELETE /api/v1/library/documents/{id}` admin soft-delete endpoint
- [x] Implement `GET /api/v1/library/documents/{id}/segments` endpoint
- [x] Resolve Endpoint Path Discrepancy (change `/api/v1/library/upload` to `/api/v1/documents/upload` if needed)

### 5.3 Text Extraction (PDF)

> 📖 See implementation_plan.md § Document Ingestion Engine

- [x] Implement Stage 1: Upload & Immutable R2 Storage
- [x] Implement Stage 2: Per-Page Text-Layer Check (`check_page_text_layer`) | file: apps/api/app/engines/extractor.py
- [x] Implement Stage 3a: Native Extraction + Image Scan (`extract_embedded_images()`)
- [x] Implement Stage 3b: Scanned Canvas Render (`page.get_pixmap()`)
- [x] Implement Stage 6: Dual-Path Table Extraction (Native Path)
- [x] Implement Local OCR-First Step ($0 Cost) before falling back to Vision LLM

### 5.4 Text Extraction (Office: DOCX, PPTX, TXT, CSV, MD)

> 📖 See implementation_plan.md § Document Ingestion Engine

- [x] Add Multi-Format Extractors (DOCX, PPTX, TXT, CSV, MD) support
- [x] Add `python-docx`, `python-pptx`, `openpyxl` dependencies

### 5.5 Vision Classification (Gemini)

> 📖 See implementation_plan.md § Document Ingestion Engine

- [x] Implement Stage 4: Classify-Then-Route (`image_classifier.classify_and_process()`) | file: apps/api/app/engines/classifier.py
- [x] Implement Stage 5: Verbatim Transcription Prompt (Gemini Vision)
- [x] Implement Stage 6: Image table extraction via Vision Path

### 5.6 Chunking Strategy

> 📖 See implementation_plan.md § Document Ingestion Engine

- [x] Implement Semantic Chunker | file: apps/api/app/engines/chunker.py
- [x] Implement Atomic Chunk Invariant (Tables and diagrams are strictly atomic)
- [x] Implement Recursive Text Splitting (512 max tokens with 51-token overlap (approximately 10%))
- [x] Implement Segment Bounding (preserve `page_start`, `page_end`, `segment_id`, `element_id`)
- [x] Implement deterministic page-heading segmentation (Stage 7); LLM semantic topic-shift detection is deferred until a benchmark and privacy-eligible provider justify it
- [x] Continue unheaded pages in the open segment; use explicit heading titles or a synthesized default, without inventing extra inherited segments

### 5.7 Embedding (Gemini 1536d) <!-- [DIM 1536] -->

> 📖 See implementation_plan.md § Document Ingestion Engine

- [x] Implement Gemini 1536d Embedder | file: apps/api/app/engines/embedder.py <!-- [DIM 1536] -->
- [x] Implement API Batching (up to 32 items)
- [x] Implement Deterministic Test Fallback for offline/dev CI execution
- [x] Implement Database Persistence (pages, segments, elements, chunks)
- [x] Implement Batch Upsert Optimization for database writes

### 5.8 ARQ Background Worker

> 📖 See implementation_plan.md § Document Ingestion Engine

- [x] Configure ARQ Worker Settings (`WorkerSettings`) | file: apps/api/workers/settings.py
- [x] Configure Worker Concurrency Limit (`max_jobs = 3`)
- [x] Define Worker Job (`ingest_document_job(ctx, document_id, storage_key)`) | file: apps/api/workers/tasks.py
- [x] Create `enqueue_ingestion_job(document_id, storage_key)` producer to enqueue jobs into Redis via ARQ
- [x] Implement Worker Concurrency Claim Call (`claim_document_ingestion`) inside the worker job
- [x] Implement Worker Heartbeat Loop (`heartbeat_document_ingestion`) inside the worker job
- [x] Implement Automatic Retries (Exponential backoff) in the worker job

### 5.9 Document Status & Progress Tracking

> 📖 See implementation_plan.md § Document Ingestion Engine

- [x] Implement Intermediate Progress Updates passing a callback to write to `documents.embedding_progress`
- [x] Implement Initial Status Transition (`embedding_status = 'processing'`) when worker starts
- [x] Implement Failure Status Transition (`embedding_status = 'failed'`) on exceptions
- [x] Wire up Supabase Realtime Notifications for progress changes

### 5.10 RBAC Guards on Endpoints

> 📖 See implementation_plan.md § Document Ingestion Engine

- [x] Enforce RBAC Authentication Guard (`require_role(["university_admin", "super_admin"])`) on `POST /upload` and `POST /{id}/reembed`

### 5.11 Tests

> 📖 See implementation_plan.md § Document Ingestion Engine

- [x] Pass all 7 tests in `apps/api/tests/test_ingestion.py` (Storage key generation, Chunker atomic rules, Text splitting, Embedder dimensions, Upload endpoints, Full 8-stage pipeline)
- [x] Write Worker Job Integration Test
- [x] Write Worker Lock & Heartbeat Tests
- [x] Write Worker Error & Failure State Test
- [x] Write Database Chunks Upsert Test
- [x] Write RBAC Auth Security Tests
- [x] Write Non-PDF Format Tests

---

### ✋ Architecture Review Gate (Before Phase 6)

> 📖 See implementation_plan.md § Section 6 — AI & LLM Engine (L2483)

- [x] Read and understand Section 6 (AI & LLM Engine) in full before implementing LLM orchestration
- [x] Configure provider priority. Eligible Groq (GPT-OSS 120B and Qwen 3.8 27B) → Gemma 4 (31B and 26B) → OpenRouter.
- [x] Understand 3-Pool Hybrid Retrieval (Dense Vector + FTS + Trigram with Reciprocal Rank Fusion k=60)
- [x] Understand LLM Tool Architecture (`tools.py` schemas for rag_search, read_document, web_search, vision_analyze)
- [x] Understand Multi-Turn Agentic Loop (max 5 turns) with live SSE event emissions

---

### 6A.1 Engine Directory Structure

> 📖 See implementation_plan.md § AI Engine Foundation

- [x] Set up engine directory structure (`apps/api/app/engines/`) | file: apps/api/app/engines/

### 6A.2 Model Configuration (Pydantic)

> 📖 See implementation_plan.md § AI Engine Foundation

- [x] Configure primary models (`GEMINI_PRIMARY_MODEL`, `GEMINI_SECONDARY_MODEL`, `GEMINI_EMBEDDING_MODEL`) | file: apps/api/app/core/config.py
- [x] Configure the primary Groq text model through `GROQ_FALLBACK_MODEL` | file: apps/api/app/core/config.py
- [x] Correct `OPENROUTER_FALLBACK_MODEL` to match spec (Nemotron 3 Ultra/Super instead of `gemma-2-27b-it`) | file: apps/api/app/core/config.py
- [x] Correct `GEMINI_EMBEDDING_MODEL` to match spec (`gemini-embedding-2` instead of `gemini-embedding-002`) | file: apps/api/app/core/config.py <!-- [EMBED FIX] -->

### 6A.3 Database Connection (asyncpg)

> 📖 See implementation_plan.md § AI Engine Foundation

- [x] Implement asyncpg connection with `statement_cache_size=0` | file: apps/api/app/core/database.py
- [x] Refactor connection pattern to use `asyncpg.create_pool()` or unified session pooling

### 6A.4 Medical Acronym Normalizer

> 📖 See implementation_plan.md § AI Engine Foundation

- [x] Implement Medical Acronym Normalizer (`apps/api/app/engines/guard.py`)

### 6A.5 Pre/Post LLM Policy Guard

> 📖 See implementation_plan.md § AI Engine Foundation

- [x] Implement Credential leakage filter (Post-LLM guard) token-by-token | file: apps/api/app/engines/llm.py
- [x] Implement post-generation prompt-exfiltration or schema-leakage validation on the final assembled text
- [x] Append standardized clinical/educational disclaimer footnote to medical responses

### 6A.6 1536d Dense Vector Search <!-- [DIM 1536] -->

> 📖 See implementation_plan.md § AI Engine Foundation

- [x] Implement Dense Vector Pool calling Supabase RPCs `match_document_chunks` and `match_documents_global` | file: apps/api/app/engines/rag.py
- [x] Pass `types.EmbedContentConfig(output_dimensionality=1536)` in Google GenAI SDK call | file: apps/api/app/engines/embedder.py <!-- [DIM 1536] -->

### 6A.7 Sibling Chunk Expansion

> 📖 See implementation_plan.md § AI Engine Foundation

- [x] Implement adaptive sibling expansion (Currently hardcoded to ±1 for the top chunk only) | file: apps/api/app/engines/rag.py
- [x] Support `expand_full_segment=True` for sibling expansion
- [x] Expand siblings for ranks 2–4

### 6A.8 Citation Formatting

> 📖 See implementation_plan.md § AI Engine Foundation

- [x] Implement basic citation metadata (`page_start`, `page_end`, `doc_title`, `course_code`, `snippet`)
- [x] Return citations as artifact or payload in `done` event instead of inline `citations` event

### 6A.9 Multi-Tier Model Failover (Groq → Google → OpenRouter)

> 📖 See implementation_plan.md § AI Engine Foundation

- [x] Implement failover cascade across Tier 1, Tier 1b, Tier 2, Tier 3, and offline deterministic mock fallback | file: apps/api/app/engines/llm.py

### 6A.10 SSE Token Streaming (Basic)

> 📖 See implementation_plan.md § AI Engine Foundation

- [x] Implement SSE Streaming Endpoint (`POST /api/v1/ai/chat/sessions/{id}/stream`) with `Content-Type: text/event-stream` | file: apps/api/app/routers/chat.py
- [x] Emit basic SSE event types: `init`, `text_chunk`, `citations`, `error`, `done`

### 6A.11 Chat Session CRUD Endpoints

> 📖 See implementation_plan.md § AI Engine Foundation

- [x] Implement chat session endpoints

### 6A.12 Chat Models (Pydantic)

> 📖 See implementation_plan.md § AI Engine Foundation

- [x] Define chat input/output models

### 6A.13 Basic Verification Tests

> 📖 See implementation_plan.md § AI Engine Foundation

- [x] Write pytest for `POST /api/v1/ai/chat/sessions/{id}/stream` token streaming
- [x] Write pytest for Policy guard prompt injection rejection
- [x] Write pytest for Medical acronym normalization
- [x] Write pytest for Credential leakage filter

---

### 6B.1 True Token Streaming (generate_content_stream)

> 📖 See implementation_plan.md § Advanced AI Engine

- [x] Refactor Google AI Studio calls to use native token streaming (`client.aio.models.generate_content_stream`) instead of simulated word-splitting
- [x] Refactor OpenRouter to use true streaming instead of non-streaming `httpx.AsyncClient` post

### 6B.2 Strict Provider Privacy Eligibility

> 📖 See implementation_plan.md § Advanced AI Engine

- [x] Apply the user-approved Google/Gemini retention exception; block all other providers without verified account/endpoint attestations and enforce OpenRouter ZDR routing parameters
- [ ] Verify provider account settings and policies where ZDR is required; retain evidence and Google retention disclosure in `docs/provider-privacy.md` before certifying live integrations

### 6B.3 FTS Retrieval Pool (websearch_to_tsquery)

> 📖 See implementation_plan.md § Advanced AI Engine

- [x] Implement Full-Text Search Retrieval Pool (`websearch_to_tsquery`)

### 6B.4 Trigram Retrieval Pool (word_similarity / pg_trgm)

> 📖 See implementation_plan.md § Advanced AI Engine

- [x] Implement Trigram Retrieval Pool (`word_similarity(query, content)`) via `pg_trgm`

### 6B.5 Reciprocal Rank Fusion (RRF k=60)

> 📖 See implementation_plan.md § Advanced AI Engine

- [x] Implement unweighted Reciprocal Rank Fusion merging candidates from all 3 pools

### 6B.6 Multi-Query Expansion & HyDE

> 📖 See implementation_plan.md § Advanced AI Engine

- [x] Implement Multi-Query Expansion and Hypothetical Document Embedding (HyDE)

### 6B.7 Candidate Re-Ranking

> 📖 See implementation_plan.md § Advanced AI Engine

- [x] Implement candidate re-ranking (cross-encoder or secondary scoring pass)

### 6B.8 Verbatim PDF Page Coordinate Citations

> 📖 See implementation_plan.md § Advanced AI Engine

- [x] Extract verbatim text coordinates or bounding boxes for PDF reader deep linking

### 6B.9 Absence Policy (Web Search Fallback)

> 📖 See implementation_plan.md § Advanced AI Engine

- [x] Implement fallback to `web_search` when syllabus confidence is low/empty

### 6B.10 AI Tools Schema (tools.py)

> 📖 See implementation_plan.md § Advanced AI Engine

- [x] Create `apps/api/app/engines/tools.py` defining schemas for AI tools

### 6B.11 rag_search Tool Handler

> 📖 See implementation_plan.md § Advanced AI Engine

- [x] Implement `rag_search` tool handler

### 6B.12 read_document Tool Handler

> 📖 See implementation_plan.md § Advanced AI Engine

- [x] Implement `read_document` tool handler to read PDF, DOCX, PPTX, TXT from R2

### 6B.13 web_search Tool Handler (Tavily)

> 📖 See implementation_plan.md § Advanced AI Engine

- [x] Implement `web_search` tool handler using Tavily integration
- [x] Add `TAVILY_API_KEY` to config

### 6B.14 vision_analyze Tool Handler (Gemma Vision)

> 📖 See implementation_plan.md § Advanced AI Engine

- [x] Implement `vision_analyze` tool handler callable by the chat model
- [x] 24 October: resolve owned `attachment_id` within authenticated account/university/conversation scope; analyse original pixels against the question at Send. No model-supplied URLs/storage keys or generic AI description at upload. Scoped cache, privacy-aware provider fallback, deadlines and visible failures are covered by offline API tests. A synthetic live diagram passed through Groq after Google timed out. [Contract and verification](chat-images-2026-10-24.md).
- [ ] Hosted authenticated image upload → private R2 → question-aware answer → history/preview journey, including outage/cancellation and real student-device validation.

### 6B.15 Multi-Turn Agentic Tool Loop (max 5 turns)

> 📖 See implementation_plan.md § Advanced AI Engine

- [x] Implement while-loop (max 5 turns) parsing tool call deltas and invoking handlers

### 6B.16 SSE Event Types: tool_start, tool_end, artifact_ready, thinking_chunk

> 📖 See implementation_plan.md § Advanced AI Engine

- [x] Emit `thinking_chunk` event
- [x] Emit `tool_start` event
- [x] Emit `tool_end` event
- [x] Emit `artifact_ready` event

### 6B.17 SSE 15s Keep-Alive Heartbeat

> 📖 See implementation_plan.md § Advanced AI Engine

- [x] Add 15s keep-alive heartbeat background task (`: keep-alive\n\n`) to SSE stream

### 6B.18 Client Disconnect Abort

> 📖 See implementation_plan.md § Advanced AI Engine

- [x] Accept `request: Request` in SSE generator and check `await request.is_disconnected()` to abort on disconnect

### 6B.19 Credit Balance Check (pre-generation)

> 📖 See implementation_plan.md § Advanced AI Engine

- [x] Hook into `user_credits` check before AI generation

### 6B.20 Intent / Complexity Classifier

> 📖 See implementation_plan.md § Advanced AI Engine

- [x] Implement model-driven route-or-answer decisions with selected history, direct-answer reuse, eligible Groq/Google/OpenRouter fallback, and grounded handoffs. This replaces the regex classifier; backend scope/privacy/permissions remain authoritative. [Outage correction](semantic-routing-outages-2026-10-23.md): bounded retryable errors, provider cooldowns, no RAG on routing unavailability and separate retrieval deadlines. [23 October contracts and verification](semantic-routing-2026-10-23.md).
- [x] Correct the reported live-information routing gap locally: semantic course/web evidence selection, dated public queries, general/biomedical scope, actual web citations and actionable unavailable states. Both reported phrasings passed real Groq routing without RAG; a public Tavily-to-answer probe passed. Public-only retention exception is user-approved and configured only in the ignored local environment, without claiming ZDR. [Implementation and verification](general-web-routing-2026-10-25.md).
- [ ] Verify general/clinical web routing, quota/privacy/error recovery and disclosures on the matching hosted frontend/API; local success does not certify deployment or every possible semantic decision.

### 6B.21 Atomic Chat Credit Reservation & Finalization

> 📖 See implementation_plan.md § Advanced AI Engine

- [x] Reserve a chat credit atomically before streaming, settle the ledger after successful persistence and refund failed/cancelled runs. This supersedes fire-and-forget deduction after `done`, which could allow concurrent uncharged work. | file: `apps/api/app/routers/chat.py`

Superseded proposal retained for traceability: “Dispatch credit deduction via `BackgroundTasks`.” The checked entry records the existing implemented lifecycle, not a newly introduced pricing decision.

### 6B.22 Fire-and-Forget: Session Title Generation

> 📖 See implementation_plan.md § Advanced AI Engine

- [x] Dispatch session title generation via `BackgroundTasks` (remove inline synchronous SQL)

### 6B.23 Whisper STT (Voice Input)

> 📖 See implementation_plan.md § Advanced AI Engine

- [x] Add `WHISPER_MODEL` settings and configure STT endpoints in the LLM engine

### 6B.24 Dynamic AI Skills Handlers

> 📖 See implementation_plan.md § Advanced AI Engine

- [x] Implement handler for `create_doc`
- [x] Implement handler for `create_md`
- [x] Implement handler for `create_pdf`
- [x] Implement handler for `create_pptx`
- [x] Implement handler for `plot_graph`
- [x] Implement handler for `generate_flashcards`
- [x] Implement handler for `generate_mnemonics`
- [x] Implement handler for `draw_chemical_structure`
- [x] Dynamically query `public.ai_skills` to inject available skills into model prompts

### 6B.25 Connection Pool (asyncpg pool, not per-call connect)

> 📖 See implementation_plan.md § Advanced AI Engine

- [x] Refactor connection pattern to use `asyncpg.create_pool()` or unified session pooling to eliminate per-call connection handshake overhead

### 6B.26 OpenRouter Model Config Fix

> 📖 See implementation_plan.md § Advanced AI Engine

- [x] Update OpenRouter fallback model to `nvidia/nemotron-3-ultra-550b-a55b:free` / `nvidia/nemotron-3-super-120b-a12b:free`

### 6B.27 Advanced Integration Tests

> 📖 See implementation_plan.md § Advanced AI Engine

- [x] Write integration test asserting cross-university RAG isolation (rejects/filters chunks belonging to other universities)
- [x] Write integration test mocking Google returning 429 and asserting Groq is invoked

---

## 🔑 PHASE 7 — Auth Backend

### 7.1 JWKS & Token Verification Engine

> 📖 See implementation_plan.md § Section 3.1, 3.5, 3.6 (L1828)

- [x] Configure JWKS cache TTL (`JWKS_CACHE_TTL_SECONDS = 3600`) in settings | file: apps/api/app/core/config.py
- [x] Initialize singleton `PyJWKClient` pointed to Supabase `.well-known/jwks.json` | file: apps/api/app/core/dependencies.py
- [x] Enable in-memory key caching (`cache_keys=True`, `max_cached_keys=16`) | file: apps/api/app/core/dependencies.py
- [x] Pre-warm JWKS keys on FastAPI startup in lifespan hook | file: apps/api/app/main.py, apps/api/app/core/dependencies.py
- [x] Graceful warning fallback if JWKS fetch fails during cold startup | file: apps/api/app/core/dependencies.py
- [x] Decode JWT header unverified to extract key identifier (`kid`) and algorithm (`alg`) | file: apps/api/app/core/dependencies.py
- [x] Dynamic signing key retrieval by `kid` from PyJWKClient cache | file: apps/api/app/core/dependencies.py
- [x] Automatic JWKS key re-fetch on `kid` cache miss for key rotation | file: apps/api/app/core/dependencies.py
- [x] Cryptographic RS256 signature verification using public key | file: apps/api/app/core/dependencies.py
- [x] Expiration claim (`exp`) enforcement returning 401 on expired token | file: apps/api/app/core/dependencies.py
- [x] Subject claim (`sub`) and email claim extraction from verified payload | file: apps/api/app/core/dependencies.py
- [x] Symmetric HS256 verification fallback using `SUPABASE_JWT_SECRET` | file: apps/api/app/core/dependencies.py
- [x] Malformed or invalid JWT rejection returning HTTP 401 Unauthorized | file: apps/api/app/core/dependencies.py

### 7.2 Identity & Role Resolution

> 📖 See implementation_plan.md § Section 3.2, 3.6 (L1848)

- [x] Create `UserContext` structure with id, email, role, roles, university_id, client_type | file: apps/api/app/core/dependencies.py
- [x] Subclass `dict` on `UserContext` for backward compatibility with `auth_user["role"]` | file: apps/api/app/core/dependencies.py
- [x] Database lookup of user roles from `public.users` table in Postgres | file: apps/api/app/core/dependencies.py
- [x] Read roles and tenancy from Postgres on every authenticated request; Redis profile copies never grant authority | file: apps/api/app/core/dependencies.py
- [x] Fail closed on authorization database outages; metadata and stale caches cannot substitute for authoritative roles | file: apps/api/app/core/dependencies.py
- [x] Immediate rejection of deactivated users where `deleted_at IS NOT NULL` | file: apps/api/app/core/dependencies.py
- [x] Default fallback to student role when no elevated role record exists | file: apps/api/app/core/dependencies.py
- [x] Development environment bypass granting super_admin context when unauthenticated | file: apps/api/app/core/dependencies.py
- [x] Test suite role header override (`x-user-role`) support | file: apps/api/app/core/dependencies.py

### 7.3 RBAC Role Guards

> 📖 See implementation_plan.md § Section 3.2, 3.9 (L1848, L2041)

- [x] `require_role(allowed_roles)` factory dependency | file: apps/api/app/core/dependencies.py
- [x] `require_student` dependency returning 403 Forbidden for non-students | file: apps/api/app/core/dependencies.py
- [x] `require_lecturer` dependency restricting to lecturers, admins, super admins | file: apps/api/app/core/dependencies.py
- [x] `require_university_admin` dependency restricting to institutional admins and super admins | file: apps/api/app/core/dependencies.py
- [x] `require_super_admin` dependency restricting to platform super admins | file: apps/api/app/core/dependencies.py
- [x] `require_admin_or_super_admin` backward compatibility alias | file: apps/api/app/core/dependencies.py
- [x] Zero student upload rule: enforce admin check on `POST /library/upload` | file: apps/api/app/routers/library.py
- [x] Zero student upload rule: enforce admin check on `POST /library/{id}/confirm-upload` | file: apps/api/app/routers/library.py
- [x] Zero student mutation rule: enforce admin check on `PATCH /library/documents/{id}` | file: apps/api/app/routers/library.py
- [x] Zero student mutation rule: enforce admin check on `DELETE /library/documents/{id}` | file: apps/api/app/routers/library.py
- [x] Zero student mutation rule: enforce admin check on `POST /library/{id}/reembed` | file: apps/api/app/routers/library.py

### 7.4 Client Identification (`x-api-key`)

> 📖 See implementation_plan.md § Section 3.1, 3.10 (L1836, L2055)

- [x] Configure client secret keys in settings (`X_API_KEY_WEB`, `X_API_KEY_MOBILE`, `X_API_KEY_DESKTOP`) | file: apps/api/app/core/config.py
- [x] Client identification parser mapping keys to client_type (`web`, `mobile`, `desktop`) | file: apps/api/app/core/dependencies.py
- [x] SHA-256 hash comparison via `hmac.compare_digest` to prevent timing attacks | file: apps/api/app/core/dependencies.py
- [x] `require_api_key` dependency enforcing valid client API key | file: apps/api/app/core/dependencies.py

### 7.5 Multi-Tenant Data Isolation

> 📖 See implementation_plan.md § Section 3.2, 3.9 (L1848, L2041)

- [x] Pipe `current_user.university_id` into `rag_engine.retrieve_context` in chat stream | file: apps/api/app/routers/chat.py
- [x] Scope `GET /library/documents` to `current_user.university_id` when no query filter provided | file: apps/api/app/routers/library.py
- [x] Prevent cross-university document chunk retrieval for non-UNIJOS users | file: apps/api/app/routers/chat.py

### 7.6 Auth Endpoints & Onboarding APIs

> 📖 See implementation_plan.md § Section 3.3, 3.4, 3.7 (L1873, L1884, L1997)

- [x] Register `GET /api/v1/auth/me` returning verified profile, roles, and tenant ID | file: apps/api/app/routers/auth.py
- [x] Implement `POST /api/v1/auth/onboard` student profile completion (university, level, terms agreement) | file: apps/api/app/routers/auth.py
- [x] Enforce mandatory Terms of Service & Privacy Policy agreement check before profile activation | file: apps/api/app/routers/auth.py
- [x] Implement `POST /api/v1/admin/lecturers/invite` generating multi-use invite links | file: apps/api/app/routers/admin.py
- [x] Implement `GET /api/v1/auth/invites/{token}` validating invite expiry and university association | file: apps/api/app/routers/auth.py
- [x] Implement rate-limiting middleware on auth endpoints (`SlowAPI` 10 req/min per IP) | file: apps/api/app/core/rate_limit.py

### 7.7 Client Platform Authentication

> 📖 See implementation_plan.md § Section 3.5, 3.8 (L1937, L2028)

- [x] Web: Initialize `@supabase/supabase-js` with HttpOnly cookie session storage for Next.js SSR | file: apps/web/lib/supabase/client.ts
- [x] Web: Auto-refresh token lifecycle via Supabase browser client | file: apps/web/lib/supabase/middleware.ts
- [x] Web: Google and Apple OAuth redirect handler | file: apps/web/app/auth/callback/route.ts
- [x] Mobile: Initialize `@supabase/supabase-js` with `expo-secure-store` encryption | file: apps/mobile/lib/supabase.ts
- [x] Mobile: Deep link OAuth redirect via `expo-auth-session` (`pansgpt://`) | file: apps/mobile/app/auth/callback.tsx
- [x] Desktop: Store JWT in Electron `safeStorage` encrypted OS keychain | file: apps/desktop/src/auth/keychain.ts
- [x] Desktop: System browser redirect listener capturing OAuth completion | file: apps/desktop/src/main/oauth.ts

### 7.8 Verification & Test Suite

> 📖 See implementation_plan.md § Section 26 — Testing Strategy

- [x] Integration test: `GET /api/v1/auth/me` returns 401 when unauthenticated on staging | file: apps/api/tests/test_auth.py
- [x] Integration test: `GET /api/v1/auth/me` returns 401 on malformed/invalid Bearer token | file: apps/api/tests/test_auth.py
- [x] Integration test: `GET /api/v1/auth/me` returns 401 on expired JWT | file: apps/api/tests/test_auth.py
- [x] Integration test: `GET /api/v1/auth/me` returns full profile on valid RS256 token | file: apps/api/tests/test_auth.py
- [x] Integration test: `POST /api/v1/library/upload` rejects student with 403 Forbidden | file: apps/api/tests/test_auth.py
- [x] Integration test: `POST /api/v1/library/upload` allows admin and returns 201 Created | file: apps/api/tests/test_auth.py
- [x] Integration test: `require_student` accepts student and rejects lecturer | file: apps/api/tests/test_auth.py
- [x] Integration test: `require_lecturer` accepts lecturer and rejects student | file: apps/api/tests/test_auth.py
- [x] Integration test: `require_super_admin` accepts super_admin and rejects university_admin | file: apps/api/tests/test_auth.py
- [x] Integration test: `require_api_key` accepts valid client key and identifies client_type | file: apps/api/tests/test_auth.py
- [x] Integration test: `require_api_key` rejects invalid/missing key with 401 Unauthorized | file: apps/api/tests/test_auth.py
- [x] Integration test: Dev bypass returns super_admin context in development environment | file: apps/api/tests/test_auth.py
- [x] Regression tests: JWT expiry and required claims checked on every verification; role metadata cannot grant access | file: apps/api/tests/test_auth.py
- [x] Full regression suite passes across all 63 backend tests | file: apps/api/tests/

---

## 🦴 PHASE 8 — Walking Skeleton Web UI

> All three engines are now built and verified via API tests. Build the thinnest possible UI that exercises the full stack end-to-end on staging.

**This slice**: Sign up → verify email → log in → upload a document → open a chat → get a streamed AI response

- [x] Auth screens: Login, Signup (email/password), Password Reset — React Hook Form + Zod validation | file: apps/web/app/login/page.tsx, apps/web/app/signup/page.tsx, apps/web/app/forgot-password/page.tsx, apps/web/app/auth/callback/route.ts
- [x] Supabase onboarding: email confirmation → name entry → university selection (dynamic, no default) → level selection → terms acceptance | file: apps/web/app/onboarding/page.tsx, apps/api/app/routers/auth.py
- [x] **First-Chat Disclaimer & Academic Agreement Modal**: Mandatory clinical & academic disclaimer modal presented before first chat message with localStorage persistence | file: apps/web/components/FirstChatDisclaimerModal.tsx
- [x] Middleware protecting all `/app/**` and `/onboarding` routes — unauthenticated → redirect to `/login` | file: apps/web/middleware.ts, apps/web/lib/supabase/middleware.ts
- [x] `<UserInitialsAvatar />` — deterministic initial + color hash from user's first name (no image upload) | file: apps/web/components/UserInitialsAvatar.tsx
- [x] Bare home page skeleton with recent documents library table and role badge | file: apps/web/app/app/page.tsx
- [x] Document upload modal (functional, multi-stage, zero-student upload governance notice) | file: apps/web/components/DocumentUploadModal.tsx
- [x] Bare chat interface: text input + streamed response rendered live in `<pre>` tag with collapsible reasoning block — proves SSE works | file: apps/web/app/app/chat/page.tsx
- [x] **Sentry wired in**: `@sentry/nextjs` on `apps/web`, `sentry_sdk` on `apps/api` | file: apps/web/sentry.client.config.ts, apps/api/app/main.py
- [ ] **Deploy to staging and verify the full slice works on a real URL**

> [!IMPORTANT]
> **This is the gate.** Document ingestion, AI streaming, and auth must all work end-to-end on staging before proceeding to Phase 9. If it doesn't work here with a bare UI, it will not work in production with a polished one.

---

## 🎨 PHASE 9 — Design System + App Shell

> Now apply real design on top of a proven working system. Design tokens are established **before** scaffolding any feature screens.

### 9.1 Existing Design Foundations (`packages/ui`)

The inherited Figma library was added in `ad88683` on 11 October. Reuse its source contracts and assets. [Current verification](design-system/verification-2026-10-21.md) separates library maintenance from gated product integration. The checked items below cover the existing library contracts: all 117 Chromium checks and all seven CI jobs passed in [the verification run](https://github.com/PansGPT/pansgpt/actions/runs/39520508969). Tailwind mappings are generated and checked; application-level consumption remains integration work.

- [x] Verify existing three-theme OKLCH foundations: Light, neutral charcoal Dark and Sepia (dark surfaces refined on 23 October 2026). | files: `packages/ui/src/styles/tokens.css`, `packages/ui/src/styles/themes.css`
- [x] Verify existing typography variables and exact source metrics; locally hosted Plus Jakarta Sans body/display and Roboto Mono snippets. | files: `packages/ui/src/styles/typography.css`, `packages/ui/src/styles/code-snippets.css`
- [x] Verify existing Figma spacing/radius scales, including their smaller spacing steps. | files: `packages/ui/src/styles/tokens.css`
- [x] Verify existing Tailwind v4 mappings for semantic colors, spacing, radius and typography. | file: `packages/ui/src/styles/tailwind.css`

23 October palette follow-up: neutral #111111 canvas, #181818 sidebar/cards/composer and #1F1F1F raised surfaces replace the tinted dark gray ramp. Chat's radial glow is removed; brand green remains an accent. [Visual and contrast verification](neutral-dark-theme-2026-10-23.md).

### 9.2 Existing Atomic Component Library (Web - `packages/ui`)

- [x] Verify `Button`: primary, secondary, tertiary and link variants; destructive option; sm/md/lg/xl sizes. The inherited minimal appearance is named `tertiary`; preserve that API. | file: `packages/ui/src/components/button.tsx`
- [x] Verify `Input`, `Textarea`, `Select`: label, error state and helper text. | files: `packages/ui/src/components/field.tsx`, `packages/ui/src/components/select.tsx`
- [x] Verify Radix `Dialog`: accessible keyboard behavior and focus containment/restoration. | file: `packages/ui/src/components/dialog.tsx`
- [x] Verify existing `Badge`, `Tag` and `Avatar`, including caller-provided initials and failed-image fallback. | files: `packages/ui/src/components/badge.tsx`, `packages/ui/src/components/avatar.tsx`
- [x] Verify existing `Spinner` and progress indicators. | file: `packages/ui/src/components/progress.tsx`
- [x] Generic app `Card`, `CardContent` and `CardFooter`, composed with the existing `CardHeader`. | file: `packages/ui/src/components/card.tsx`
- [x] Shared `<UserInitialsAvatar />` with stable web compatibility export, deterministic name/email initials and scoped styles. | files: `packages/ui/src/components/user-initials-avatar.tsx`, `apps/web/components/UserInitialsAvatar.tsx`
- [x] `Toast`: theme-aware Sonner `Toaster`/`toast` wrapper, announcements, actions and automatic/manual dismissal. | file: `packages/ui/src/components/toast.tsx`
- [x] `Skeleton`: decorative loading placeholders with reduced-motion support; caller owns loading announcements. | file: `packages/ui/src/components/skeleton.tsx`
- [x] `ErrorBoundary`: friendly render-error fallback, keyboard retry and Sentry SDK capture; hosted delivery depends on app Sentry configuration. | file: `packages/ui/src/components/error-boundary.tsx`

All five additions passed their browser contracts and a real web consumer compile contract. The complete suite passed **122 Chromium checks** and all seven CI jobs in [the verification run](https://github.com/PansGPT/pansgpt/actions/runs/39525534478); see [usage and limits](design-system/app-primitives.md).

Product integration remains gated by the staging journey. The library's theme provider persists locally; profile synchronization and an SSR theme bootstrap remain open.

### Auth refinement before the app shell (user-authorized 21 October)

The user authorized recovery completion, the existing auth-screen refresh and journey/theme verification. [Implementation and verification record](auth-refresh-2026-10-21.md). All eight CI jobs passed at `6e44e67` in [run 39556574232](https://github.com/PansGPT/pansgpt/actions/runs/39556574232); Phase 9.3 remains unstarted.

- [x] Complete PKCE password recovery with `/update-password`, safe callback destinations and session-cookie preservation.
- [x] Refresh the existing login, signup/confirmation, forgot-password, reset-password and onboarding screens using the shared design system.
- [x] Pass all 11 disposable auth browser checks, including real email links, API onboarding/retries, password replacement, mobile/desktop and all three themes. Hosted/provider/native limits remain in the verification record.

User follow-up: restore the original legacy welcome composition with local assets, a centered/lowered tracing logo on the green desktop artwork panel, a stronger bottom fade and a flat white form area. Mobile uses the legacy diagonal animation/typing copy on green and white sliding forms. Appearance controls are removed. Keep the four-step full-page onboarding flow. [Latest implementation and verification](auth-guided-onboarding-2026-10-21.md). All eight jobs and nine auth browser checks passed at `65a63f6` in [run 39571319509](https://github.com/PansGPT/pansgpt/actions/runs/39571319509). The user then authorized Phase 9.3 after the auth push.

### 9.3 Web App Shell

25 October mobile Home follow-up: preserve document-only Recents and the original Home pill. Its input opens an animated assistant-ui chat sheet with left-side history, stable in-sheet conversation switching and floating solid-surface history/new-chat/ellipsis controls with an empty middle. History replaces the right actions with authenticated conversation search. Mobile input text is 16px; conversation-title/Share controls and the static study-support footer stay desktop-only. Closing stops generation/recording and retains the Home-scoped draft in memory. [Scope and verification](mobile-home-chat-sheet-2026-10-25.md). Hosted and native-device gates remain open.

- [x] Implement the mobile Home chat sheet, document-only Recents, reference-based floating controls/top fade and in-sheet conversation history/search; local UI and contract checks recorded above. Hosted/device verification remains open.
- [x] Add finger-following left/right history navigation and swipe-down dismissal without intercepting normal scrolling/editing; replace Home's old plus-to-search wiring with local attachment selection handed to the existing composer. [Interaction contract and verification](mobile-home-chat-sheet-2026-10-25.md).

25 October auth follow-up: provider discovery seeds login/signup from server-verified public settings and preserves verified options on transient refresh failure. Its production build and nine CI jobs passed at `002273d`. The user repaired the deployed public key; the subsequent profile failure was confirmed as an API CORS rejection of the deployed web origin. Profile request isolation/deadlines/error states and FlashRank startup fixes are under verification; hosted profile authorization remains open. [Provider evidence](auth-provider-visibility-2026-10-25.md); [profile and startup investigation](profile-verification-2026-10-25.md).

User-selected references and the latest sidebar/card corrections are recorded in [app shell direction](design-system/app-shell-direction-2026-10-21.md). Implementation and verification are tracked in [the Phase 9.3 record](phase-9-3-app-shell-2026-10-21.md). Use the existing palette and explicitly labelled sample content where data is absent. All eight CI jobs and ten disposable auth/shell browser checks passed at `d4f626f` in [run 39596053267](https://github.com/PansGPT/pansgpt/actions/runs/39596053267). The background-swap experiment was reverted to that verified application source. Hosted rollout remains pending.

23 October mobile Home refinement: match the top-to-bottom composition of the user-selected `Dark-Mode PansGPT Dashboard.png`, using the shared charcoal/green palette and the smaller type scale requested in follow-up. Mobile-only wordmark/account header, compact tool shortcuts (including Learn), four detailed document Recents, dated activity timeline and pill composer. Desktop document thumbnails and the approved chat welcome remain separate. [Implementation and verification](mobile-home-reference-2026-10-23.md).

26 October library direction: improve the legacy library layout, keeping its course panel visible. Opening Library automatically collapses the main app sidebar to the icon rail; other pages retain the user's sidebar choice. Manual expansion stays available. [Library scope and queued chat follow-ups](library-browsing-2026-10-26.md); library/reader completion remains open.

- [x] Collapsible desktop sidebar: PansGPT; Home, Library, Quiz, Notes, Focus; Recent chats. No Teamspaces or Private.

- [x] Pinned sidebar account button opens Profile / Settings / Help / Log out; profile shows API-verified name, university, level and owner-only credits.
- [x] Shared menu polish for the profile popup, aligned New chat on Home/Chat, removal of the floating assistant launcher, and collapsed toggle outside the sidebar beside the logo. [Local UI verification](search-and-sidebar-polish-2026-10-24.md); hosted rollout remains open.
- [x] Authenticated layout (`app/app/layout.tsx`) blocks unverified profiles and redirects incomplete onboarding.
- [x] Light / Dark / Sepia persisted locally and to `user_preferences.theme`, with `dark` to `oled_dark` mapping and sync retry.
- [x] Route loading skeletons and friendly 404/error recovery.
- [x] Shared Home/chat draft composer, sidebar New chat and keyboard page search. The user removed the earlier floating logo shortcut on 24 October; sidebar New chat is the current entry point.
- [x] Framer Motion route transitions respect reduced motion.
- [x] Reference-shaped document card grid, Learn cards and Activities study-streak/agenda preview; labelled samples never persist or invoke inference.

22 October shared-theme follow-up: promote the approved Home charcoal canvas to the shared dark-theme token for every page; remove its Home-only color override. Existing secondary card/sidebar surfaces, Light/Sepia and persisted `oled_dark` preference mapping remain compatible. See [verification](dashboard-refinement-2026-10-22.md).

22 October follow-up: user-approved narrower Home layout, softer charcoal canvas, compact document cards, taller white/black Learn covers and shared schedule loading/error/empty states. Recent cards use private first-page thumbnails from the actual R2 PDFs; accounts without reading history show active library documents under “From your library”. The development indicator is disabled to avoid overlap with the chat shortcut. [Scope and verification](dashboard-refinement-2026-10-22.md); this does not close hosted or Phase 10 aggregate/offline/performance gates.

Windows follow-up: fix rendering under Uvicorn's reload selector loop; the user confirmed real covers appeared. Add account/university-scoped binary browser caching (24 hours, 24 entries, document-revision invalidation and logout cleanup). Final size is five desktop columns with 88px covers and no card avatars after the user rejected the larger version. Cache reuse, isolation, expiry and cleanup are verified; 446 offline API tests and 12 web unit tests passed, alongside the final production build. Full offline-reader support remains pending.

---

## 🏠 PHASE 10A — Home Page (Student Daily Hub)

> 📖 See implementation_plan.md § Home Page — Student Daily Hub (L2886)
> ⚠️ Note: This phase should be built before PDF Reader and AI Chat

### 10A.1 Layout & Navigation Shell

- [x] Implement app shell sidebar layout for web (collapsible).
- [x] Implement the user-approved responsive mobile navigation, including Home study-tool links and Learn only in explicit demo mode; account access uses the profile menu. This supersedes the original fixed five-tab proposal.
- [x] Implement the user-approved sidebar account/initials button with profile/settings/help/logout popup, superseding top-bar notification/profile icons.
- [x] Implement active route highlighting in navigation.
- [x] Implement auth/profile/onboarding guards; unauthenticated users go to `/login`.

### 10A.2 Home Page Components

- [x] Implement the approved greeting with student name; university/level details are available in the profile menu.
- [x] Implement the approved five-column recent-document card grid with actual private PDF thumbnails, scoped browser caching and a labelled library fallback. This supersedes the original horizontal carousel.
- [x] Implement the shared Home composer routing a memory-only draft into AI Chat.
- [x] Implement the timetable/task Activities widget with loading/error/retry states and sample previews only when `NEXT_PUBLIC_DEMO_MODE=true`.
- [x] Render owner-scoped tasks in the Activities task tab; creation and completion use Phase 15 FastAPI endpoints.
- [ ] Implement "Continue Studying" card (last read document + page)
- [ ] Implement AI usage summary mini widget (credits used today)

### 10A.3 Data Fetching

- [ ] Server Component fetches: recent documents, timetable slots, pending tasks, study progress
- [ ] Client Component fetches: credit balance (real-time via Supabase Realtime)
- [ ] Implement Suspense boundaries with Skeleton placeholders for each widget
- [x] Implement existing recent-document and schedule loading skeletons without certifying the planned server-component/Suspense aggregator above.
- [x] Implement route error recovery plus recent-document/schedule error states with retry actions.

### 10A.4 Offline Support

- [ ] Cache home page data in IndexedDB (idb-keyval) for offline rendering
- [ ] Show "Offline" badge when navigator.onLine is false

### 10A.5 Verification

- [ ] Pytest API: `GET /api/v1/home/dashboard` returns timezone-aware streak activity, owner tasks and university/level timetable occurrences
- [ ] E2E Playwright: home page loads within 2s on staging
- [ ] All 5 widgets render with real data on staging

### 10A.6 Library browsing — legacy UI refinement

28 October navigation/detail refinement: URL-persisted Recent/Courses/course selection, edge-to-edge course-panel dividers, legacy list and File Information layout with filled covers, fixed PDF action, request-bound desktop refresh, mobile pull-to-refresh, a chevron/code/title course header and navigation touch feedback shared with the Library back button. [Scope and local verification](library-navigation-and-details-2026-10-28.md); overall Testing and hosted gates remain open.

27 October mobile follow-up: the first visual adaptation was rejected in user review. Restore the actual legacy composition: separate search/filter area and rounded-top content panel, with layout/filter actions beside Recent/Courses. Follow-up adds Back to Home, a two-column course grid with matching skeletons and a simple Recent empty state; remove the Library composer. Retain shared Home cards/covers and document-detail focus recovery. [Correction and local verification](library-mobile-2026-10-27.md); visual acceptance and hosted/full-phase gates remain open.

User-approved 26 October scope: [library browsing and verification](library-browsing-2026-10-26.md). Keep the legacy course panel and document details structure, the shared color palette and dividing lines. Omit the separate All materials destination. This slice does not certify the custom PDF reader below.

- [x] Implement university-scoped catalog contracts with server search, academic filters, stable pagination, course/session facets and visible infrastructure failures.
- [x] Preserve Recent Documents and course browsing, responsive grid/list views and a desktop details panel/mobile dialog.
- [x] Share Home's document-card renderer, dimensions and actual first-page thumbnail crop with the Library grid.
- [x] Reuse scoped persistent thumbnail caching across Home/Library; retain expiry/revision/logout handling and increase capacity to 96 covers.
- [x] Collapse the main app sidebar on Library entry and put its hover/focus logo-to-toggle control inside the rail, preserving keyboard/reduced-motion behavior.
- [x] Open authorized existing/converted PDFs and record owner-only opening timestamps without overwriting saved reading positions.
- [x] Align staff upload forms with strict typed initialization, presigned PUT and confirmation; lecturer submissions retain approval semantics.
- [x] Verify the final local library/navigation browser journeys, library API contracts, web unit tests, lint/typecheck and production build. See the verification record for broader-suite limitations.
- [ ] Run disposable migrated-database catalog verification in the existing database CI job; no local Docker runtime is available.
- [ ] Verify authenticated hosted library/PDF/R2/CORS journeys and full CI; full library/reader completion remains open.

After the library work, resume assistant-ui improvements in the user-approved order: **tool-specific cards**, richer code/diagram rendering, then quoted replies.

---

## 📖 PHASE 10B — PDF Reader (Web)

11-14 November implementation: [original reader contracts](pdf-study-workspace-2026-11-11.md), [design refinement](pdf-reader-refinements-2026-11-14.md) and [current reading flow](pdf-reader-flow-2026-11-14.md). `/app/library/{id}/read` opens the actual authorized PDF with local PDF.js assets, selectable text, viewport windowing, desktop zoom/theme controls and saved page position. Desktop has bottom controls and resizable document study chat; mobile uses a docked action bar and Home's shared chat sheet. Text actions send directly; snips stage editable drafts. Owned supporting uploads supplement the PDF; retrieval and tool execution remain bound to the open document, with source metadata retained internally. Existing tables/RLS are reused without schema changes. Full Phase 10 remains open: hosted PDF/provider verification, native devices, performance budgets, within-page offsets, notes and Learn integration are not certified by local synthetic tests.

**14 November reading-flow follow-up (latest):** open an empty study chat and use History to resume saved conversations; remove visible page tags/source chips. Simplify Go to page and remove its reading controls. Lighten the mobile dock and hide header/dock during downward reading scroll using transforms, without resizing the PDF. Reader loading and failures occupy the full page. Add bounded private on-device PDF copies (50 MiB/file, 12 files/256 MiB, 30 days), revision invalidation, access checks before every reopen and logout/account cleanup; large documents retain range loading. These changes supersede the earlier Page controls, automatic chat resume and staged text-action behavior. PWA offline authorization/navigation and native storage remain separate gates. [Scope and verification](pdf-reader-flow-2026-11-14.md).

**14 November user-approved refinement:** [current scope and verification](pdf-reader-refinements-2026-11-14.md). Remove highlights navigation and successful-save banners; fit 100% to the reading pane, widen/round mobile paper, and dock a shorter Snip / Page / Chat bar to the bottom/sides with top corners only, hide the mobile progress line and keep reading controls inside Page. The bar uses only Snip/Chat icons and a page counter; mobile header Help uses the legacy GIF guide. Preserve original PDF pixels in night mode. Desktop study chat has History/New icons only. Mobile reuses Home's actual bottom sheet, header and history rows, with document-scoped search. The normal composer accepts supporting PDF/PPTX/DOCX/text/images; uploaded sources are identified separately from PDF page citations. This supersedes the earlier rejection of general supporting attachments; catalog/tool scope and server-rendered snip provenance remain protected. Full Phase 10 stays open.

### 10B.1 4-Layer Virtualized Page Stack

```
Layer 4: Completed-selection text actions + Snip to Chat (legacy actions restored 13 November)
Layer 3: Citation overlays and temporary snip selection (saved-highlight UI removed 14 November)
Layer 2: Selectable HTML textLayer (<span> bounding boxes)
Layer 1: High-DPI canvas (pdfjs-dist @ devicePixelRatio × 1.5)
```

- [ ] **Viewport virtualization** (TanStack Virtual + pdfjs-dist): only renders ±1 page of viewport — stays under 100MB RAM on 1,000-page textbooks
- [ ] Page navigation, continuous scroll, zoom with percentage indicator
- [ ] Render scale formula: `zoom × min(2.0, devicePixelRatio)` for sharp footnotes at high zoom
- [ ] Eye-care filters (sepia, warm, night mode via CSS filter)

### 10B.2 Text Interaction + Highlights (Full 10-Action Context Menu)

- [ ] Text selection floating action popover + **Right-Click context menu** supporting all 10 actions:
  1. **Explain** (Socratic concept breakdown)
  2. **Define** (Concise medical/pharmacological definition)
  3. **Example** (Clinical scenario or application)
  4. **Summarize** (Bullet-point synopsis)
  5. **Answer** (Direct solution to selected problem)
  6. **Memory Aid** (High-yield mnemonic)
  7. **Ask AI (Snip Explain)** (Sends selection directly into chat input with page context)
  8. **Copy** (Copies clean text to clipboard)
  9. **Add to Input** (Appends text to active chat input)
  10. **Add to Notes** (Saves directly to general notes)
- [ ] Persistent highlights saved to `document_highlights` (per-user, per-page, with bounding box coordinates as percentages so they scale correctly across zoom levels)
- Color creation controls removed on 13 November; saved-highlight display/sidebar/footer navigation removed by user request on 14 November. Existing records are retained. Legacy Explain / Copy / More and Snip actions take priority. The text menu appears after selection completes; same-document snippets are rendered by the backend. See [reader action revision](pdf-study-workspace-2026-11-11.md#legacy-textsnip-actions-and-completed-selection-menu--13-november-2026).

### 10B.3 In-Reader AI Sidebar (Resizable Draggable Divider)

- [ ] **Resizable sidebar**: Replace fixed-width (`w-96`) panel with dynamic `sidebarWidth` state and a vertical draggable split-pane divider handle between the PDF canvas and AI panel
- [ ] **Chat tab** — full AI chat scoped strictly to this document (uses `rag_search` with `doc_id`, injecting document metadata title/author/course)
- [ ] **Learn Mode tab** — document section outline + recall checks (Phase 12)

### 10B.4 Reading Progress + Snip-to-Chat

- [ ] Progress saved every 30s: `PATCH /api/library/{doc_id}/progress {page, offset}`
- [ ] Opens PDF at last-read page on return
- [ ] Snip: selected text pre-filled into chat input with document context attached

---

## 💬 PHASE 11 — AI Chat Interface (Web)

Latest 14 November user correction: remove the canned no-material terminal answer and prompts enforcing it. Empty retrieval continues to the answering model using available context/general knowledge/tools. An open PDF/course/attachment no longer bypasses semantic intent routing. Actual storage/search outages remain failures with recovery; never treat them as proof of missing material. Source ownership, private attachments and tool/web permissions remain enforced. [Decision and verification](chat-recovery-2026-11-14.md).

14 November recovery follow-up: [contracts and verification](chat-recovery-2026-11-14.md). Shared normal/Home/study chat now uses simple public failure copy, bounded safe retries/backoff, offline draft protection, slow/retrying notices and manual response/file/voice recovery. Restore already saved answers without regeneration; prevent retries from replaying answered or tool-started questions. Access, credits, quotas and validation keep actionable messages. Full Phase 11 and hosted/native integration gates remain open.

The user authorized a [reference-based visual refinement of the existing chat](chat-design-2026-10-21.md): centered greeting, pill composer, suggestion actions, Recent cards and New chat reset. All eight jobs and ten disposable auth/shell browser checks passed at `d6310f3` in [run 39686957184](https://github.com/PansGPT/pansgpt/actions/runs/39686957184). Reviewed desktop/mobile screenshots are linked in the record. This does not complete the full Phase 11 feature set below.

22 October implementation: Phase 11 is in progress by user authorization while Phase 10 remains open. The first slice uses assistant-ui's external-store runtime over the existing authenticated FastAPI SSE/history contracts. Preserve the approved composition and shared themes. [Scope, contracts and verification](phase-11-assistant-ui-2026-10-22.md).

Earlier 23 October interaction scope: [contracts and verification](phase-11-chat-interactions-2026-10-23.md). That slice preserved the then-approved welcome while adapting active conversations to assistant-ui; the later UI/session direction below is current. Staging migration applied through the CLI; real database/API rollback tests and local synthetic browser tests passed. Full Phase 11 and hosted release certification remain open.

Latest 23 October follow-up: use a vertically centered desktop welcome with the original compact, fully rounded default input (the user reverted its enlargement); remove prompt-action chips and the four course-search/read-document/web-search/image-analysis welcome starters. Wrapped/multiline chat text sits above a stable bottom toolbar. Keep original inline branch switches by the user's later direction. Chat headers show the conversation name/dropdown and Share; title/sidebar menus persist pin/rename/archive/restore/soft-delete. Share currently copies/downloads the selected branch, without public publishing. The later public-progress boundary, smaller greeting and popup styling are recorded in [chat polish](chat-progress-and-controls-2026-10-23.md). Mobile Learn remains. [Current contracts and verification](chat-session-controls-2026-10-23.md).

23 October artifact-delivery follow-up: generated files download through the owner-authorized `/api/v1/library/artifacts/download` route with visible failure/retry states. A download card is emitted only after storage succeeds, including local development. Presentation/document generation ends with a brief confirmation rather than repeating file content in chat; tool status is consolidated into Steps. [Delivery contract and verification](artifact-delivery-2026-10-23.md). Phase 11 remains in progress.

25 October presentation workspace: new decks open beside chat on desktop; cards reopen actual-file previews, with a full-screen mobile dialog, slide thumbnails, navigation, fit/zoom, speaker notes, sources and authenticated download. Private bounded PPTX parsing supplies typed vector/text previews from R2, with explicit unsupported-media/error states. A styled 16:9 generator adds one cover and enforces requested total counts, including explicit document-context requests. Public stages describe progress; the authoring model writes a natural, deck-specific completion without a prescribed opener, and backend retrieval/tool results supply reference labels and safe links. [Contracts and local/live-synthetic verification](presentation-workspace-2026-10-25.md). Editing and hosted rollout remain separate gates.

### 11.1 `@assistant-ui/react` Components

24 October sizing follow-up: opened images fit up to 1200px wide within the viewport and lazily request an owner-authorized 1536px preview; list thumbnails remain 96px and use the 384px API variant. Message actions use 13px icons and compact 28px desktop / 32px mobile buttons. [Current image contract](chat-images-2026-10-24.md).

24 October image/attachment follow-up: assistant-ui attachment primitives and adapted element styling provide local composer thumbnails, file cards, removable pending files and authenticated saved-image previews. The latest reference correction places 96px sent image tiles above/outside the right-aligned text bubble, hides image filenames, and opens an image-only viewer over a dim black backdrop with accessible closing/focus handling. Message actions use compact ghost buttons/tooltips in the existing palette; the approved input geometry and inline branch switches remain. [Contracts and verification](chat-images-2026-10-24.md). Full Phase 11 certification remains open.

- [x] `<Thread />` - native viewport/scrolling; TanStack dynamic virtualization above 80 visible messages, verified with 240 synthetic turns.
  - 26 October scroll fix: contain positioned chat descendants within the native conversation viewport so long replies do not create an additional page scrollbar. Preserve wheel scrolling and composer access on short desktop/mobile windows. [Reproduction and verification](chat-scroll-containment-2026-10-26.md).
- [x] `<Message />` - native smooth/deferred Markdown/GFM/math, a single model-authored live activity line, citations and artifacts; server-owned state. Steps was removed by the user's 26 October direction. Response errors appear beside the failed turn rather than above the composer. [Inline error verification](inline-chat-errors-2026-10-23.md).
- [x] `<Composer />` - native multiline input, send/cancel, paste/drop/picker attachments, memory-only drafts, authenticated private file attachments and backend voice transcription. Shared input styling uses fully pill-shaped default corners; the original compact input geometry is restored, and multiline text moves above a stable toolbar. Send requires non-whitespace text; attachments need a question/caption. During generation the primary Send slot becomes Stop; microphone recording stays separate.
- [x] `<BranchPicker />` - persisted owner-authorized navigation across regenerated answers and edited questions; selected path survives reload.
- [x] `<ActionBar />` - native copy, server-owned edits/regeneration and positive/negative feedback through the API adapter. Per-message More/export was removed by the user's later 26 October direction. Durable feedback retains pending/error/retry handling and server-confirmed state. These checks certify local integration contracts, not hosted AI inference.

26 October scrollbar/sidebar refinement: native scrollbars use theme tokens; only the pinned/recent chat rows scroll while navigation, New chat, history controls and account stay fixed. [Current scope and verification](chat-scrollbars-and-sidebar-2026-10-26.md).

- [x] Use assistant-ui native smooth/deferred streaming with transitions.dev Thinking states and the selected scattered-twinkle Matrix dot loader in shared desktop/mobile chat. The model writes bounded task-specific status labels in existing routing/tool calls; backend phase gates and typed SSE/history keep private reasoning separate. A single waiting line replaces Steps. [Current component adoption and verification](assistant-ui-adoption-2026-10-26.md); current-head CI, provider and hosted rollout remain separate gates.

Earlier 26 October repair: [diagnosis and verification](chat-motion-repair-2026-10-26.md) records the initial custom reveal/Steps repair and the semantic handoff for extended writing. The later assistant-ui direction above replaces that client presentation, retains the semantic routing fix, and verifies intermediate visible text prefixes instead of CSS animation classes. Full Phase 11 and hosted release gates stay open.

### 11.2 Generative UI for Skills & Pharmacy Drawers

```tsx
export const CreatePptxToolUI = makeAssistantToolUI({
  toolName: "create_pptx",
  render: ({ args, result, status }) => {
    if (status === "running") return <SkillProgressCard title="Generating deck..." />;
    return <ArtifactDownloadCard type="pptx" downloadUrl={result.download_url} />;
  },
});
```

- [ ] Build `makeAssistantToolUI` wrappers for all 7 workspace skills
- [ ] **Chemical Structure Mechanism Drawer (PubChem SMILES)**: Interactive 2D/3D chemical structure drawing canvas and SMILES viewer enabling AI-generated reaction mechanism breakdowns for Pharmacy students

### 11.3 Voice Input, Sharing & Session Management

- [x] Voice input: MediaRecorder -> authenticated FastAPI `/api/v1/ai/chat/transcribe` -> composer text. Maximum 60 seconds/10 MB in browser; no automatic send. Explicit permission, cancellation and unsupported-browser errors. Replaces browser Web Speech recognition to keep inference on the backend; real microphone/mobile-device verification remains open.
- [ ] **AI Response Style & Tone Selector**: Header/composer dropdown enabling students to toggle AI pedagogical tone (_Concise_, _Exam-focused_, _Explain Like I'm 5_, _In-depth Academic_) which injects corresponding system modifiers
- [ ] **Chat Session Sharing (`/share/[sessionId]`)**: Generate read-only public links allowing students to share AI study chats and clinical explanations with classmates
- [x] Owner-authorized create/rename/pin/archive/restore/soft-delete session APIs and title/sidebar menus; active-run guard, strict validation, staging CLI migration and rollback/API/browser verification. Hosted rollout remains open.
- [x] Share selected conversation branch as a reviewable text/Markdown copy; no hidden branches, reasoning or private file URLs. Public-link sharing remains unchecked above.
- [ ] Deployed frontend/backend session-management journey with real auth and required CI gates, including disposable replay of migration 33.
- [x] Semantic 2–6 word titles start independently after an accepted question is saved, without waiting for a successful answer (20 November amendment). Greeting/social names remain provisional (`pending`); substantive names become `generated`, and manual names stay protected. Privacy-gated background generation and bounded header/sidebar refresh continue while the response runs. The 25 October social-title policy remains in force. [Current title/progress contract](chat-titles-and-progress-2026-10-25.md); [original staging race checks](conversation-management-2026-10-24.md).
- [x] Owner/university-scoped full-text title and selected-message search with snippets, pagination, optional archived results and matched-message navigation. Search reads server history rather than only loaded sidebar rows. PostgreSQL indexes and staging API checks verified; hosted authenticated browser rollout remains open.
- [x] Reference-inspired search popup: recent chats before typing; compact title/snippet/date results with readable Markdown-free previews, Clear and functional All/Chats scopes using existing semantic colors. Heroicons' archive box with an inner arrow distinguishes Archive from Download and Delete. [UI refinement and verification](search-and-sidebar-polish-2026-10-24.md).
- [x] Separate Pinned/Recent groups; pin/rename do not change activity order. Centred rename/delete dialogs, archive/delete Undo, and Deleted chats restore within the existing 30-day retention window. Versioned migrations 34–35 applied to staging via CLI; generated artifact cleanup respects remaining chat references. [Scope, evidence and limits](conversation-management-2026-10-24.md).
- [x] Chat credit lifecycle: atomically reserve via `deduct_user_credits` before work, settle successful persisted turns and refund unsuccessful runs before releasing the run lease. The original after-`done` deduction proposal is superseded; hosted real-credit verification remains open.

### 11.4 Attachments, Artifacts & Presentation Workspace

The completed boxes below record tested implementation scope, not full Phase 11 or hosted release certification. See [images](chat-images-2026-10-24.md), [artifact delivery](artifact-delivery-2026-10-23.md) and [presentation verification](presentation-workspace-2026-10-25.md).

- [x] Private image/file upload, assistant-ui composer attachments, saved image previews and backend image-pixel analysis scoped to the authenticated owner/university/conversation.
- [x] Sent images outside the text bubble, image-only overlay viewer, responsive enlargement and compact message actions.
- [x] Authenticated generated-file downloads with storage-before-card delivery, useful error/retry handling and cancellation cleanup.
- [x] Read-only previews parsed from the actual owned PPTX, using isolated bounded ZIP/XML processing and typed allowlisted slide geometry/text.
- [x] Desktop chat/preview workspace and mobile full-screen viewer with actual slide thumbnails, keyboard navigation, fit/zoom, speaker notes, sources and download.
- [x] Consistent 16:9 presentation templates, one automatic cover, exact requested totals and duplicate-cover/text-fit validation. PansGPT header/footer branding is fixed in this template.
- [x] Natural completion prose written by the authoring model for the actual deck, without a prescribed success opener, repeated slide contents or an extra inference request.
- [x] Backend retrieval/search reference titles and safe links in deck notes, preview Sources and completion; deduplication and explicit absence when no references were attached.
- [x] Public planning/design/readiness stages; discard private provider reasoning and keep tool status inside Steps.
- [ ] Verify these journeys against matching deployed frontend/API/workers with real authentication and eligible hosted providers; complete required CI gates.

25 October checkpoint: the latest completion refinement passed 604 offline API tests, API lint/format and both focused presentation browser journeys. The preceding workspace passed all 10 chat browser journeys, 25 web unit checks, six workspace type checks and a production build. CI results for the commit being prepared are separate evidence. Tone controls, public-link sharing, the remaining skill/pharmacy drawers, PDF Reader, Learn Mode and hosted/native gates remain open.

---

## 🧠 PHASE 12 — Learn Mode

> ⚠️ **Scope Clarification (Option A)**: Phase 12 builds **BOTH the Backend Learn Mode Engine & APIs (`apps/api/app/routers/learn.py`, ARQ generation workers) AND the Frontend PDF Reader Tab Interface**.

### 12.1 Backend Learn Mode Engine & APIs (`apps/api/app/routers/learn.py`)

- [ ] Document section chunker & outline generation ARQ worker (`generate_document_sections`)
- [ ] AI prompt pipeline for Socratic explanations cached in `document_sections.explanation`
- [ ] Active recall check question generator (persisted as JSONB in `document_sections.check_questions`)
- [ ] Student answer evaluation endpoint with AI grading & feedback (`POST /api/learn/documents/{document_id}/sections/{section_index}/answer`)
- [ ] Spaced repetition progress tracking (`document_learn_progress`: `not_started` → `in_progress` → `needs_review` → `mastered`)
- [ ] Spaced repetition weak question queue (`document_learn_pending_retests`)
- [ ] Endpoints:
  - `POST /api/learn/documents/{document_id}/start` (initialize/verify section generation)
  - `GET /api/learn/documents/{document_id}/sections` (list sections & user mastery)
  - `GET /api/learn/documents/{document_id}/sections/{section_index}` (get section explanation & check questions)
  - `POST /api/learn/documents/{document_id}/sections/{section_index}/answer` (submit check question answer)
  - `POST /api/learn/documents/{document_id}/sections/{section_index}/complete` (mark section complete)
  - `GET /api/learn/retests` (fetch pending spaced repetition retests)

### 12.2 Frontend Learn Mode Tab (PDF Reader Right Sidebar)

- [ ] Section outline displayed in PDF reader Learn Mode tab
- [ ] Each section: title + page range + mastery ring (% from `document_learn_progress`)
- [ ] Expand section → explanation loads (from `document_sections.explanation` if cached; triggers ARQ job if not)
- [ ] Recall check questions displayed (from `document_sections.check_questions` JSONB)
- [ ] Student answers → graded with correct/incorrect feedback + explanation
- [ ] `document_learn_progress` updated: `not_started` → `in_progress` → `needs_review` → `mastered`
- [ ] Wrong answers queued in `document_learn_pending_retests` (spaced repetition retest queue)
- [ ] Retest queue surfaces weak sections at the start of next study session

---

## PHASE 13 - Quiz System

> 26 October implementation checkpoint: implemented on `feat/quiz-system`, with local PostgreSQL and synthetic browser verification. Approved staging migration and local API/worker activation are verified; complete live-provider and hosted journeys remain open. See [implementation, decisions and evidence](quiz-system.md).

### 13.0 Contracts and storage

- [x] Shared request/response DTOs, safe taking questions, typed answers and result/review payloads
- [x] Five reconciled formats and explicit scoring rules; stable option identifiers
- [x] Forward migration for server-owned sessions, job leases and revocable shares; mirrored database contracts
- [x] Restrict quiz-table access to the backend; verify authenticated/anonymous grants and owner/tenant API isolation

### 13.1 Backend quiz lifecycle

- [x] Durable Postgres generation jobs, ARQ dispatch, bounded retries, leases and cancellation checks before batch writes
- [x] University/level-scoped source retrieval; topic vector search and diversified course coverage
- [x] Structured JSON validation, duplicate rejection and a separate source/novelty verification pass
- [x] Authenticated job polling and progress SSE; no session tokens in URLs
- [x] Start/resume server-timed attempts, revision-checked autosave and immutable submitted answers
- [x] Deterministic grading and bounded semantic written grading; failed grading preserves answers for retry
- [x] Idempotent submission, paginated attempt history and aggregate statistics independent of the page
- [x] Opt-in, revocable minimal public score sharing

### 13.2 Frontend quiz workspace

- [x] Course/topic, format, question count, difficulty and timer builder
- [x] Generation progress, cancellation, explicit errors and ready-to-begin state
- [x] Five question interactions, navigator, flags, autosave, refresh recovery and expiry submission
- [x] Results, option-level points, reference answers, explanations and source excerpts
- [x] Weak-concept revision, deliberate retakes, history and course filtering
- [x] Downloadable square PNG score card and private-by-default share links
- [x] Same-origin server transport adds client identity without exposing the API key to the browser
- [x] Desktop/mobile browser checks across light, dark and sepia; account-switch and failure-state coverage

### 13.3 Activation and release gates

Generation reliability: repaired provider schema compatibility, bounded prompt size, terminal failure copy and same-request retry with versioned Redis delivery IDs. Synthetic live multi-select generation/source audit and 674 API, 14 database, 50 web unit and 14 browser checks pass. Operator replay of the original private-course request awaits explicit provider-data approval after automatic review rejection. See [verification](quiz-generation-reliability-2026-10-26.md).

Authorization reliability follow-up: fixed cold Supabase connection acquisition timeouts while retaining bounded pools and fail-closed role checks. Verified eight concurrent staging profile reads, quiz course/history reads and 671 API tests. Existing materials currently target level 400. See [verification](quiz-authorization-reliability-2026-10-26.md).

- [x] Explicitly approved staging migration applied through Supabase CLI; local quiz API and ARQ worker enabled and health-checked
- [ ] Full disposable Supabase replay in CI, including vector retrieval and generated-type comparison
- [ ] Real authenticated web/backend quiz journey and bounded live-provider quality verification
- [ ] Hosted/native/offline release gates; no production deployment is claimed

Following explicit user approval, Supabase CLI applied `20261026100000_quiz_lifecycle.sql` to staging. Six-table RLS/grants and preserved document/chunk counts were checked. Local `ENABLE_QUIZ=true`, API health, worker/Redis connectivity and the server-only web proxy are verified; production remains unchanged.

---

## 📝 PHASE 14 — Notes System

### 14.1 Backend Notes API (`apps/api/app/routers/notes.py`)

- [ ] CRUD endpoints on `general_notes`: create, get, list, update, soft-delete (`deleted_at`)
- [ ] Document-linked notes endpoints (`POST /api/notes/documents/{id}`)
- [ ] Document highlights sync endpoints (`/api/documents/{id}/highlights`)
- [ ] Full-text search via Postgres `tsvector` on `general_notes.content`
- [ ] Note restore within 30 days & scheduled purge cron for expired notes

### 14.2 Frontend Notes System (Web & Desktop)

- [ ] **Tiptap** editor (web + desktop) — extensions: headings, bold/italic, bullet list, task list, code block, KaTeX math, image embed
- [ ] **Offline-first**: every keystroke saves to IndexedDB (`idb-keyval`) — data persists without network
- [ ] Sync-on-reconnect: `online` event → push local changes to Supabase (`general_notes`)
- [ ] Conflict resolution: last-write-wins on `updated_at`
- [ ] Note organization: title, optional document link
- [ ] Soft delete (`deleted_at`) — restored within 30 days; purge cron clears after
- [ ] Export: copy as Markdown, download `.md` file

---

## 🗓️ PHASE 15 — Timetable + Student Dashboard

The V1 Planner loads the institution's weekly schedule from FastAPI. Planner and Home use the authenticated institution and level, active academic term and date-effective classes. Governance publishes and removes timetable entries. See the [Stage 5 results](v1-stabilization-stage-5-2026-11-27.md#timetable-and-product-integration). Tasks and Streaks remain available pending a founder decision.

2 November 2026 implementation slice: student task CRUD, task favorites, the recurring timetable read/admin CRUD APIs, a task manager inside one Settings-sized Study Planner modal, and a completed-task streak heatmap are implemented. The modal uses `/app?modal=planner&tab=tasks` or `/app?modal=planner&tab=timetable`; separate Tasks/Timetable navigation entries are omitted. The API is versioned under `/api/v1`; student task changes derive user/university scope from the verified API identity. Streak activity follows the selected browser IANA timezone and reflects completed tasks only; actual study duration is not recorded. `NEXT_PUBLIC_DEMO_MODE` defaults to `false`. The new timetable columns and task favorite field are in a mirrored migration. API tests, migration application, staging/device journeys and the full Home aggregator (including recents) remain open.

### 15.1 Backend Timetable & Dashboard APIs (`apps/api/app/routers/academic.py`)

- [x] Student timetable occurrences: `GET /api/v1/timetable` (bounded dates, verified university and level)
- [x] University-admin timetable CRUD: `/api/v1/admin/timetables`
- [x] `GET /api/v1/home/dashboard` returns scoped tasks, class occurrences, timezone-aware activity and streak. Home loads student identity, recent documents and Chat history independently. Hosted load and latency remain open.
- [x] Student task CRUD: `GET|POST /api/v1/tasks`, `GET|PATCH|DELETE /api/v1/tasks/{id}`; completion accepts the desired boolean state. Independent active/completed pages use `GET /api/v1/tasks/page`; legacy array reads remain compatible.
- [ ] Upcoming class/exam context injected into AI system prompt (via `get_timetable` tool)

### 15.2 Timetable UI & Student Dashboard (`apps/web/components/shell/planner-modal.tsx`, `apps/web/components/shell/tasks-modal-view.tsx`)

- [x] Add typed `start_time_local`, `end_time_local` and optional effective date bounds while retaining legacy `time_slot`/`start_time` values.
- [x] The weekly student view replaces the Planner placeholder. The existing Governance workspace publishes classes and keeps their history when removing them. Hosted acceptance remains open.
- [x] One Settings-sized Study Planner modal contains Timetable and Tasks tabs (`/app?modal=planner&tab=timetable|tasks`); the Home activity card opens the matching tab and closing restores the previous URL state.
- [x] Home activity tabs use the same server-resolved class occurrences and support optimistic task completion.
- [ ] `exam_restrictions` — time-locked windows that disable AI assistance during exams
- [ ] **Omni-recent carousel** (polymorphic): Document (last read page) | Note | AI Chat | Quiz — horizontal scroll
- [x] Keep timetable classes and personal tasks in the approved separate activity tabs; overdue tasks remain visible in the task manager.
- [x] Task checkbox → optimistic UI update → `PATCH /api/v1/tasks/{id}` with `is_completed`.
- [ ] Floating action bar: Quick Search | Ask AI | New Note/Task

---

## 🏫 PHASE 16 — Portals + Governance

Implementation update (13 November 2026): administrative frontend/API work is on `feat/admin-workspaces`; see [implementation and verification handoff](admin-implementation-2026-11-13.md). Local review/account journeys run through the browser, FastAPI and an isolated PostgreSQL database. Invitation handoff approval and hosted integration/release gates remain open; the phase is not certified complete.

### 16.1 Backend Governance & Exam Restriction APIs (`apps/api/app/routers/exam.py` & `admin.py`)

- [ ] Exam restriction enforcement middleware: time-locked windows that disable AI assistance during exams
- [ ] Exam restriction management endpoints: CRUD on `exam_restrictions` per course/level
- [ ] User management endpoints: search, invite, suspend, delete students and lecturers
- [ ] Timetable management: CRUD on `timetables`
- [ ] Academic context management: `course_knowledge`, `academic_terms`
- [ ] AI usage analytics from `ai_telemetry` (per-university & cross-university)
- [ ] `system_settings` changes with `system_settings_history` audit trail
- [ ] Immutable `audit_logs` for all admin actions
- [ ] Super Admin cross-university lifecycle controls (`active | suspended` on `universities.status`)

### 16.2 Frontend Portals (Lecturer, University Admin, Super Admin)

#### 16.2.1 Lecturer Portal

- [ ] Lecturer invite flow: admin generates multi-use invite link → Resend email → lecturer sets password → profile created
- [ ] Material submission: select course + level + semester → upload file → submit for review (`document_status = 'pending_review'`)
- [ ] Submission status tracker: `draft → pending_review → approved / rejected`
- [ ] On approval by admin → auto-enqueue `ingest_document` ARQ job → document enters Phase 5 pipeline

#### 16.2.2 University Admin Portal

- [ ] User management: search, invite, suspend, delete students and lecturers
- [ ] Exam restriction management: create time-locked AI disable windows per course/level
- [ ] Timetable management: CRUD on `timetables`
- [ ] Academic context management: `course_knowledge`, `academic_terms`
- [ ] AI usage analytics from `ai_telemetry` (per-university)
- [ ] `system_settings` changes with `system_settings_history` audit trail
- [ ] Immutable `audit_logs` for all admin actions

#### 16.2.3 Super Admin Portal

- [ ] Cross-university user management
- [ ] University lifecycle: `active | suspended` on `universities.status`
- [ ] Global `ai_telemetry` cost + token dashboard

---

## ⚙️ PHASE 17 — Settings + Profile + Feedback

### 17.1 Settings + Profile

16 November 2026 functionality: Data & Storage (device-measured private Cache Storage, individual document copy removal, downloads removal, preview cache clearing) and scoped Privacy & Data (data protection disclosures, owned chat attachments management with in-use status enforcement, feedback ticket history with internal staff notes excluded, archived chats unarchive, 30-day deleted chats restore, review-before-delete soft-delete flow) now have typed contracts, backend endpoints, and web integration. Local API tests, web unit tests, and Playwright desktop/mobile browser tests are verified. Account-level export/DSAR and public chat sharing remain separate future increments; hosted provider/device checks remain open. This advances but does not complete Phase 17.

15 November 2026 functionality: password updates/confirmation and owned active-session listing, individual logout and logout of other devices now have backend contracts and web integration. Local API, PostgreSQL and synthetic browser verification are recorded in [Settings functionality](settings-functionality-2026-11-15.md). Hosted Supabase Auth and actual device acceptance remain open; this does not complete Phase 17.

Next implementation handoff: [Data & Storage, then Privacy & Data](settings-storage-privacy-agent-handoff-2026-11-15.md). Preserve the approved UI, replace sample storage with scoped measurements, reuse owned privacy/conversation APIs, and return the work for independent review before the core study journeys. New general exports/DSAR and public-sharing infrastructure remain separate increments.

UI preview (29 October 2026): separate settings categories, standalone Security, retained storage/privacy management controls and compact actions are under review. See [settings UI refinement](settings-ui-refinement-2026-10-29.md). This preview does not complete the live acceptance items below.

Settings navigation follow-up: field-level search uses a floating result list with section/setting labels and direct focus. Mobile uses the profile card as its single Account entry; Account no longer contains Log out.

Settings visual follow-up: Credits uses the balance coin icon; shared custom scrollbars include settings and nested content. The Account reference informs simpler grouped rows on mobile, preserving card backgrounds/corners and internal dividers while removing outer borders and duplicate mobile headings. Desktop retains its earlier form layout and flat sections; shared custom dropdowns and the on-demand feedback row remain.

- [ ] Profile editor: first_name, last_name, current_level, university_id
- [ ] `<UserInitialsAvatar />` — first initial from `first_name`, deterministic color
- [ ] AI response style preference: `concise | balanced | detailed` → stored in user preferences
- [ ] Theme selector: Light / Dark / Sepia Warm
- [x] Active session list + owned session revocation: API and web implementation, locally verified
- [x] Password change + provider confirmation: API and web implementation, locally verified
- [ ] Hosted password/confirmation and real device revocation acceptance
- [ ] Account deletion: 30-day soft delete → GDPR purge cron

### 17.2 Feedback + Support

- [x] Authenticated in-app feedback/bug reports saved as support tickets with idempotent retry
- [ ] Optional device diagnostics + Sentry event ID (not collected by the implemented form)
- [ ] CSAT rating prompt after quiz completion + learn mode section mastery
- [ ] Admin feedback triage dashboard (view, tag, resolve reports)

---

## 💰 PRICING DECISION GATE (Must Complete Before Phase 18)

> 📖 See implementation_plan.md § Section 5 — Pricing / Business Model (L2139)
> ⚠️ Section 5 is currently marked PENDING FOUNDER ALIGNMENT. These decisions must be made before building any payment flow.

### Pricing Model Decisions

- [ ] Decide: Free tier credit allowance per month (e.g., 100 AI responses free)
- [ ] Decide: Credit pack pricing (e.g., 500 credits = ₦500 via Paystack)
- [ ] Decide: Subscription tier pricing if applicable (monthly/annual)
- [ ] Decide: University bulk licensing model (B2B vs B2C)
- [ ] Decide: Which features are gated (AI chat, quiz generation, document upload limits)
- [ ] Document decisions in implementation_plan.md Section 5
- [ ] Update `credit_pricing` seed data in `supabase/seed.sql`
- [ ] Update `ai_skills` cost weights in database

---

## 💳 PHASE 18 — Credits + Payments

_(Full architecture documented in `credits_pricing_architecture.md` — pricing packages pending co-founder alignment)_

- [ ] **Double-entry credit ledger**: `user_credits` (fast balance) + `credit_ledger` (immutable transaction log)
- [ ] Atomic balance deduction: `deduct_user_credits(user_id, amount, reason)` stored procedure — uses `SELECT FOR UPDATE` to prevent race conditions
- [ ] Insufficient credits → `402 Payment Required` before opening SSE stream
- [ ] **Paystack**: checkout session + webhook listener with idempotency key
- [ ] **Flutterwave**: checkout session + webhook listener with idempotency key
- [ ] Credit balance display in header + settings
- [ ] Purchase history in settings
- [ ] Receipt email via Resend (ARQ worker) on successful purchase
- [ ] Dynamic pricing per action via `credit_pricing` table (not hardcoded)

---

## 📧 PHASE 19 — Email System

- [ ] Configure **Resend** (replaces Zoho SMTP entirely)
- [ ] Verify domain: DKIM, SPF, DMARC DNS records
- [ ] React Email templates:
  1. Welcome email (post-signup)
  2. Email verification
  3. Password reset
  4. Credit purchase receipt
  5. Lecturer invite
  6. University admin announcement (bulk)
  7. Re-engagement (inactive for 14 days)
- [ ] **All emails sent via ARQ worker** — API never blocks on email send
- [ ] RFC 8058 one-click unsubscribe header on all marketing emails
- [ ] Test every template on Gmail, Outlook, Apple Mail, and mobile before deploying

---

## 📱 PHASE 20 — Mobile App (Expo)

### Build Order Within Mobile

1. Auth + Walking Skeleton → 2. PDF Reader → 3. AI Chat → 4. Quiz → 5. Notes → 6. Timetable + Dashboard → 7. Portals

### 20.1 Mobile Walking Skeleton

- [ ] Initialize Expo SDK 52+ in `apps/mobile/`, configure Expo Router v4 (file-based, same mental model as Next.js)
- [ ] NativeWind v4 — Tailwind CSS utility classes in React Native (same class names as web where possible)
- [ ] Supabase auth: `expo-secure-store` for JWT persistence
- [ ] Biometric auth: `expo-local-authentication` (FaceID / TouchID)
- [ ] `@sentry/react-native` wired in from day 1
- [ ] Confirm auth works on iOS Simulator and Android Emulator

### 20.2 Mobile PDF Reader

- [ ] `react-native-pdf` (Apple PDFKit on iOS, Android PdfRenderer / PdfiumAndroid — hardware-accelerated)
- [ ] 120Hz ProMotion scrolling, pinch-to-zoom, Apple Pencil support
- [ ] Text selection menu → in-reader AI bottom sheet

### 20.3 Mobile Chat + Notes

- [ ] `@assistant-ui/react-native` — same thread state model as web
- [ ] Voice input via `expo-av`
- [ ] Push notifications for async AI task completion (FCM + APNs via Expo Notifications)
- [ ] `@10play/tentap-editor` (React Native Tiptap bridge — same JSON schema as web Tiptap)
  - [ ] **Early prototype validation required** — keyboard accessory performance + custom node rendering must be confirmed before full integration
- [ ] **MMKV** for offline storage (10x faster than AsyncStorage)

### 20.4 Mobile Extras & Onboarding

- [ ] **Mobile Discoverability & Onboarding App Tour**: Guided interactive walkthrough for first-time mobile students highlighting the 5-tab bottom dock, reader gesture controls, and floating Ask AI button
- [ ] iOS home screen widget + lock screen widget: today's classes (WidgetKit)
- [ ] Android home screen widget: today's classes (Glance)
- [ ] ML Kit camera scanner: physical lecture handout → photo → ingest as document

### 20.5 EAS Build Pipeline

- [ ] `eas.json` — `development`, `preview`, `production` build profiles
- [ ] GitHub Actions: trigger EAS build on merge to `main`
- [ ] OTA updates for JS-only changes (no app store review wait)
- [ ] TestFlight (iOS) + Google Play Internal Track (Android) pre-release distribution

---

## 🖥️ PHASE 21 — Desktop App (Electron)

- [ ] Initialize Electron 33 in `apps/desktop/`
- [ ] Load `apps/web` Next.js build as the renderer (90% code share)
- [ ] **Local SQLite** (`better-sqlite3`): notes, chat history, quiz results, reading progress — all readable offline
- [ ] `safeStorage` — OS keychain encryption for local DB key at rest + JWT storage
- [ ] Local PDF file cache: download once → serve from disk on subsequent opens (no R2 request)
- [ ] Background sync: online detection → push local SQLite mutations to Supabase
- [ ] System tray: today's class schedule, quick Ask AI shortcut
- [ ] Native window controls (macOS traffic lights, Windows title bar)
- [ ] Auto-updater via `electron-updater` + GitHub Releases

**90% offline means:**

- Notes, reading, quiz review, library browsing, chat history → all work offline
- AI calls, DB sync, auth refresh → require internet

---

## 📲 PHASE 22 — PWA + Offline (Web)

- [ ] Install and configure `@serwist/next` (successor to `@ducanh2912/next-pwa` — supports Next.js App Router + Workbox v7)
- [ ] Service worker caching strategy:
  - `NetworkFirst` — all API calls (`/api/*`) — never serve stale API data
  - `CacheFirst` — static assets (JS, CSS, fonts, icons)
  - `CacheFirst` — Cloudflare R2 PDFs (cached after first load)
  - `StaleWhileRevalidate` — fonts + icon sprites
- [ ] **User Message Offline Queueing & Re-Sync (IndexedDB Outbox)**: Queue outgoing chat prompts locally when offline (`idb-keyval`); auto-send and stream completions upon network reconnection
- [ ] IndexedDB offline outbox: queue failed mutations (note saves, task toggles) when offline → auto-flush on reconnect
- [ ] Offline fallback page (shown when navigation fails while offline)
- [ ] PWA install prompt banner (shown after 3 visits)
- [ ] `manifest.json`: name, icons (all required sizes), `display: standalone`, theme colors
- [ ] Web Push API registration for push notifications
- [ ] Test: disable network in DevTools → confirm notes save, pending chat messages queue, and sync on reconnect

**Web never supports full offline** (AI calls require internet). PWA offline covers: reading cached PDFs, notes drafts, task list.

---

## 🌐 PHASE 23 — Public Pages + SEO

25 October: the user approved the branded coming-soon holding page with existing Log in / Sign up destinations. Verified sessions now redirect from `/` to `/app`; anonymous visitors keep the public page. All 28 web Node tests, web typecheck and affected-file lint passed. This does not complete the full marketing landing page below; hosted auth verification remains open. [Scope and verification limits](public-coming-soon-2026-10-25.md).

- [ ] Landing page: hero, features, social proof, CTA
- [ ] Pricing page: credit packages, plan comparison (updated once Section 5 is finalized)
- [ ] About, University Partnerships pages
- [ ] Blog / Changelog (MDX-powered)
- [ ] Legal: Privacy Policy, Terms of Service
- [ ] Download page: PWA install, Electron download, iOS App Store, Google Play
- [ ] Next.js 16.3.8 Metadata API: `title`, `description`, `canonical`, `robots` on every public page
- [ ] Dynamic Open Graph images via `@vercel/og` for blog posts + quiz share cards
- [ ] JSON-LD structured data: `SoftwareApplication`, `EducationalOrganization`, `Article`
- [ ] Auto-generated `sitemap.ts` (all public pages + blog posts)
- [ ] `robots.ts`: disallow `/app/**`, allow all public pages
- [ ] Target Core Web Vitals: LCP < 2.5s, CLS < 0.1, INP < 200ms

---

## 🔒 PHASE 24 — Security Hardening

### 24.1 API Security

- [ ] CORS: whitelist only production + staging frontend domains — no `*`
- [ ] HTTPS enforced; HSTS: `max-age=31536000; includeSubDomains`
- [ ] Next.js security headers (`next.config.ts`):
  - `X-Frame-Options: DENY`
  - `X-Content-Type-Options: nosniff`
  - `Referrer-Policy: strict-origin-when-cross-origin`
  - `Content-Security-Policy`
- [ ] `rehype-sanitize` on all user-generated Markdown rendered in UI
- [ ] Rate limits per route (SlowAPI):
  - `POST /api/chat/sessions/{id}/messages` — 30 req/min per user
  - `POST /api/quiz/generate` — 10 req/min per user
  - `POST /api/auth/login` — 5 req/min per IP

### 24.2 Data + Compliance

- [ ] **NDPA 2023** (Nigeria Data Protection Act) compliance review completed
- [ ] **GDPR** data minimization: only collect fields actively used
- [ ] DSAR flow: student can request full data export
- [ ] Account deletion: `purge_soft_deleted_records()` cron clears all PII within 30 days
- [ ] **ZDR verification**: confirm no user PII appears in LLM API call logs
- [ ] Clinical disclaimer injected on all medical/pharmacology responses: _"Educational Study Aid: Always verify with official departmental guidelines."_

### 24.3 Secrets + Dependencies

- [ ] API keys stored as `SHA-256(key)` — plaintext never persisted
- [ ] GitHub Dependabot enabled for vulnerability PRs
- [ ] `pip-audit` + `npm audit` run in every CI pipeline run
- [ ] Critical CVEs reviewed and merged within 7 days

---

## 📊 PHASE 25 — Observability + Monitoring

### 25.1 Error Tracking — Sentry (All 4 Apps)

- [ ] `SENTRY_DSN_WEB`, `SENTRY_DSN_MOBILE`, `SENTRY_DSN_DESKTOP`, `SENTRY_DSN_API` — all separate projects
- [ ] Performance monitoring: trace API request → route handler → DB query
- [ ] Release tracking: every deploy tagged with git commit SHA
- [ ] Source maps uploaded in CI (real TS file/line numbers in stack traces)
- [ ] Alert: error rate > 5% or spike of new issues → Slack + email

### 25.2 Product Analytics — PostHog (Web + Mobile)

Core events tracked (behaviour only — never PII):

- `document_uploaded`, `document_opened`, `document_ingested`
- `chat_message_sent`, `chat_skill_used`, `voice_input_used`
- `quiz_generated`, `quiz_completed`, `quiz_score`
- `learn_mode_started`, `section_mastered`, `retest_triggered`
- `note_created`, `note_synced_offline`
- `credit_purchased`, `credit_deducted`
- Session replay on web (input fields anonymized)
- Feature flag evaluation events tracked

### 25.3 Uptime

- [ ] Better Uptime pings `GET /health/ready` every 60 seconds
- [ ] Alert: downtime > 2 minutes → SMS + email
- [ ] `/health/ready` deep probe validates: DB connection, Redis, R2

### 25.4 Structured Logging (`apps/api`)

- [ ] `structlog` — JSON log lines with: `timestamp`, `level`, `service`, `request_id`, `route`, `user_id`, `university_id`
- [ ] `X-Request-ID` header on every API response (for tracing across Sentry + logs)
- [ ] AI cost tracking per `ai_telemetry` row: `model`, `provider`, `prompt_tokens`, `completion_tokens`, `latency_ms`

---

## ⚡ PHASE 26 — Performance + Load Testing

### 26.1 Web Performance

- [ ] Lighthouse audit all public pages: Performance > 90, Accessibility > 95
- [ ] `@next/bundle-analyzer` — identify + eliminate large unused packages
- [ ] All images: `next/image` with WebP format
- [ ] All fonts: `next/font` with `display: swap`

### 26.2 API Load Testing (k6)

- [ ] Load test: `POST /api/chat/sessions/{id}/messages` — 100 concurrent users, SSE streaming
- [ ] Load test: `POST /api/quiz/generate` — job enqueue throughput
- [ ] Load test: `GET /api/v1/home/dashboard` — full aggregator query under real data volume
- [ ] Target: **p95 API latency < 500ms at 100 concurrent users**

### 26.3 Database Query Performance

- [ ] `EXPLAIN ANALYZE` on all queries at production-like volume
- [ ] HNSW vector search benchmarked: target < 100ms at 100,000 vectors
- [ ] Missing indexes identified during analysis and added

---

## ✅ PHASE 27 — Pre-Launch Checklist

Every item must be confirmed before DNS points to production:

**Secrets + Config**

- [ ] All production env vars set in Vercel (Production environment only)
- [ ] All production env vars set in Render (Production service only)
- [ ] Production Supabase URL/keys are different from staging
- [ ] Production Sentry DSN is different from staging
- [ ] Production Paystack/Flutterwave keys are **live mode** (not test mode)
- [ ] Secret scan confirms no secrets in any git commit

**Database**

- [ ] All migrations applied to production: `supabase db push --linked` (production project)
- [ ] RLS isolation test passed on production DB (Student A cannot read Student B's data)
- [ ] `purge_soft_deleted_records()` cron verified active

**Infrastructure**

- [ ] Render production: `/health/ready` returns 200
- [ ] Render production: minimum 1 instance (no cold starts for first users)
- [ ] cron-job.org keep-alive active for production API
- [ ] Vercel: custom domain with HTTPS active
- [ ] R2: production bucket isolated from staging bucket

**Monitoring**

- [ ] Sentry: production project receiving data, zero open critical errors
- [ ] PostHog: production project receiving events
- [ ] Better Uptime: production URL monitored

**Legal + Email**

- [ ] Privacy Policy + Terms of Service published and linked from app
- [ ] Resend domain: DKIM, SPF, DMARC all verified
- [ ] All 7 email templates tested on Gmail, Outlook, and mobile

---

## 🚀 PHASE 28 — Production Launch

- [ ] Apply all migrations to production: `supabase db push --linked`
- [ ] Deploy `apps/api` to Render Production (confirm health check passes)
- [ ] Deploy `apps/web` to Vercel Production
- [ ] DNS cutover: point custom domain to Vercel
- [ ] **Smoke test full student journey on production URL**:
  - Sign up → receive welcome email → verify email → log in → upload document → ingestion completes → open PDF → chat → get AI response → generate quiz → complete quiz → create note
- [ ] Monitor Sentry: zero unresolved errors 30 minutes post-launch
- [ ] Confirm PostHog receiving real events
- [ ] Announce to pilot university cohort

---

## 🔄 PHASE 29 — Post-Launch Iteration

### Feature Rollout Process (All New Features)

1. Ship behind a **PostHog feature flag** — disabled by default
2. Enable for internal team (dogfood for 1 week)
3. Enable for 5% of users (canary release)
4. Monitor Sentry error rate + PostHog funnel for 48 hours
5. Roll out to 100% if metrics clean
6. Remove the feature flag from code within 2 weeks — no flag debt

### Ongoing Engineering Culture

- [ ] Weekly sprint planning using PostHog data + user feedback + Sentry issue count
- [ ] Every GitHub bug issue links to its Sentry event
- [ ] Post-incident retrospective for every outage > 30 minutes
- [ ] Track **DORA Metrics** monthly:
  - **Deployment Frequency** — target: multiple times/week
  - **Lead Time for Changes** — time from first commit to production
  - **Change Failure Rate** — % of deploys causing incidents
  - **MTTR** — mean time to recovery from incident
- [ ] Quarterly: dependency upgrade sprint, secret rotation, RLS policy review, security audit
- [ ] **"You build it, you watch it"**: whoever ships a feature owns its Sentry alerts post-deploy

---

## 📐 Technology Reference

All decisions locked in `implementation_plan.md` Section 1:

| Layer             | Technology                                                  |
| ----------------- | ----------------------------------------------------------- |
| Monorepo          | Turborepo + pnpm workspaces                                 |
| Web Framework     | Next.js 16.3.8, App Router, React 19, TypeScript strict     |
| Web Styling       | Tailwind CSS v4, OKLCH tokens, Framer Motion                |
| Web PDF           | `pdfjs-dist` + TanStack Virtual                             |
| Web Chat UI       | `@assistant-ui/react`                                       |
| Web Notes         | Tiptap                                                      |
| Web PWA           | `@serwist/next`                                             |
| Web Forms         | React Hook Form + Zod                                       |
| Web State         | Zustand (global) + TanStack Query (server)                  |
| Web Components    | Radix UI                                                    |
| Mobile Framework  | Expo SDK 52+, React Native New Architecture                 |
| Mobile Navigation | Expo Router v4                                              |
| Mobile Styling    | NativeWind v4                                               |
| Mobile Chat UI    | `@assistant-ui/react-native`                                |
| Mobile Notes      | `@10play/tentap-editor`                                     |
| Mobile PDF        | `react-native-pdf` (PDFKit / PdfRenderer)                   |
| Mobile Offline    | MMKV                                                        |
| Mobile Build      | EAS (Expo Application Services)                             |
| Desktop           | Electron 33, offline-first, local SQLite (`better-sqlite3`) |
| Backend           | FastAPI, Python 3.12, Pydantic v2, Uvicorn + Gunicorn       |
| Task Queue        | ARQ + Upstash Redis                                         |
| PDF Extraction    | PyMuPDF                                                     |
| Primary chat LLM  | `openai/gpt-oss-120b`, `qwen/qwen3.8-27b` via eligible Groq |
| Fallback LLM      | `gemma-4-31b-it`, `gemma-4-26b-a4b-it` via Google AI Studio |
| Safety Net LLM    | NVIDIA Nemotron models via OpenRouter (free `:free` tier)   |
| Embeddings        | `gemini-embedding-2` (1536 dimensions, HNSW index)          | <!-- [DIM 1536] --> |
| Voice STT         | `whisper-large-v3-turbo` / `whisper-large-v3` via Groq      |
| Web Search        | Tavily (feature-flagged via PostHog)                        |
| Database          | Supabase Postgres + pgvector, UUIDv7 PKs                    |
| Auth              | Supabase Auth, RS256 JWT, JWKS validation in FastAPI        |
| File Storage      | Cloudflare R2 (presigned URLs, $0 egress)                   |
| Frontend Host     | Vercel (free tier)                                          |
| Backend Host      | Render (free tier + cron-job.org keep-alive)                |
| Email             | Resend (replaces Zoho SMTP) + React Email templates         |
| Error Tracking    | Sentry (all 4 apps — separate DSNs)                         |
| Analytics         | PostHog (web + mobile, feature flags, session replay)       |
| Uptime            | Better Uptime                                               |
| Payments          | Paystack + Flutterwave (credit debit/refund journal)        |
| Testing (Backend) | pytest + HTTPX                                              |
| Testing (Web)     | Vitest + React Testing Library + Playwright E2E             |
| Testing (Mobile)  | Jest + React Native Testing Library + Maestro E2E           |
| Testing (Desktop) | Vitest + Playwright (Electron mode)                         |

> **2026-10-27 quiz performance update:** User requested removal of the second AI review. Generation uses one model pass per batch, bounded provider failover/cooldown, two concurrent batches and bulk writes. Main worker launch is `python -m workers.runner` (immediate notification plus durable fallback). Eligible question-bank reuse avoids AI calls and creates globally bounded, hidden background replenishment; source eligibility is rechecked locally. Untimed attempts can start after the first batch, while timers and submission wait for the full set. See [implementation and verification](quiz-performance-2026-10-27.md).

> **2026-10-27 quiz UX:** Simplify the dashboard and result presentation, remove promotional copy and decorative artwork, and replace the three-step builder with one settings form. Behavior for generation, early practice, timers, autosave and grading is preserved. See [UX implementation](quiz-ux-2026-10-27.md).

> **2026-10-27 quiz capacity:** Shared provider token/request admission and reset headers, compact provider-only generation, valid-sibling retention, scoped request coalescing and idle/ingestion inventory warming are implemented. Capacity waits preserve questions and attempts. Google synthetic probes still returned internal errors; a shared cooldown avoids repeated user-facing waits. See [capacity implementation and verification](quiz-capacity-2026-10-27.md).

> **2026-10-27 matrix ordering:** Matrix questions use three true/two false statements with independently shuffled statement/key pairs persisted on the server. Generation now targets plausible near-miss distractors with content-based explanations. Old matrix inventory is excluded from new quiz assembly; existing attempts and results stay unchanged. See [implementation and verification](quiz-matrix-randomization-2026-10-27.md).
