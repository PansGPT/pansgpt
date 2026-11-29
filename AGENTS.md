# PansGPT 2.0 — Agent Engineering & Architectural Rules

> **Canonical Sources of Truth**: `docs/build_roadmap.md` (Phased Execution) & `docs/implementation_plan.md` (28-Section System Architecture).
> **Release status and evidence**: [Release-readiness ledger](docs/release-readiness-ledger.md) is authoritative for staging execution, hosted acceptance and student release gates. Update its applicable rows with scoped evidence as engineering work progresses. Carry open gates forward even when a later request omits them. Use the [Stage 6B runbook](docs/staging-preparation-stage-6b-2026-11-28.md) for execution.
> **Rule Precedence**: The rules in this file are non-negotiable and strictly enforced across all development sessions.

---

## 1. Core Non-Negotiable Engineering Principles

1. **Contract-First Parallel Development; Verified Integration**:
   - Infrastructure, database security and backend engines remain the foundation. Frontend coding may start before its backend is complete once the feature's typed request/response contracts, states and acceptance criteria are agreed and recorded. Frontend and backend implementation may then proceed in parallel.
   - Put shared TypeScript DTOs in `packages/types`; align backend Pydantic schemas and contract tests with them. Resolve schema and plan mismatches before treating legacy payloads as new contracts. Database row types alone are not public API contracts.
   - Frontend work may use deterministic, synthetic fixtures behind an explicit development/demo adapter. Identify sample data visibly; never silently replace live failures with mocks or use real student data as committed fixtures. Mock-driven UI may be reviewed and merged with unfinished live integration disabled or clearly identified.
   - Enable live feature integration only after the applicable migrations, backend authorization, validation and pytest API contracts pass. Mark the feature complete only after real frontend/backend journeys and required CI gates pass; a working mock proves only the frontend scope tested. Existing staging, native-device and provider privacy release gates remain open until verified.
   - Use sibling `../pansgpt-eli` as a reference for existing flows, components and data shapes. Adapt selected code into this monorepo using its current design system, auth, tenancy and API patterns; do not introduce runtime imports from the legacy folder, copy credentials or run legacy SQL scripts. Moving actual legacy records requires a separate reviewed mapping and non-destructive migration/import procedure.
   - Quiz generation, answer keys, grading, scores and authoritative timing remain backend-controlled. Live taking/progress responses must exclude answers and explanations until authorized review. Enforce this at database grants/RLS as well as API serialization; mock scores never become persisted attempts.

   This workflow was explicitly approved by the user on 22 October 2026 and supersedes the earlier prohibition on frontend implementation before backend completion. See [legacy reuse and parallel development handoff](docs/legacy-reuse-and-parallel-development-2026-10-22.md).

2. **Strict AI Engine Routing**:
   - **Clients (Web, Mobile, Desktop) NEVER invoke LLM providers directly.**
   - All AI inference, embeddings, prompt generation, tool execution, and streaming SSE MUST route through the FastAPI backend (`apps/api`).

3. **Database & Migration Governance**:
   - **Zero manual SQL Editor edits in any environment — ever.**
   - All schema changes must be versioned SQL files in `supabase/migrations/YYYYMMDDHHMMSS_<name>.sql`.
   - Deployments to Staging/Production must use the Supabase CLI (`pnpm exec supabase db push`).
   - Row-Level Security (RLS) must be enabled on every table at creation (`ALTER TABLE <t> ENABLE ROW LEVEL SECURITY`).
   - Primary keys must use **RFC 9562 UUIDv7** (`uuid_generate_v7()`) for time-ordered indexing and zero B-tree fragmentation.
   - Vector columns store `gemini-embedding-2` embeddings as `vector(1536)`. <!-- [DIM 1536] -->
   - ANN indexes use `USING hnsw ((embedding::halfvec(1536)) halfvec_cosine_ops)`. Retrieval RPCs use the same `halfvec(1536)` cast for indexed cosine search. <!-- [DIM 1536] -->

4. **Zero-Budget ($0) Free-Tier Architecture**:
   - **Primary LLM**: Eligible Groq `openai/gpt-oss-120b` and `qwen/qwen3.8-27b`. Use Qwen first for vision.
   - **Fallback LLM**: Google AI Studio Gemma 4 (`gemma-4-31b-it`, `gemma-4-26b-a4b-it`). Embeddings use `gemini-embedding-2` (1536d). <!-- [DIM 1536] -->
   - **Safety-Net LLM**: OpenRouter free-tier.
   - **Document Storage**: Cloudflare R2 (PDF monographs, slide conversions, note attachments).
   - **Queue & Cache**: Upstash Serverless Redis + ARQ background workers.
   - **Transactional Email**: Resend (3,000 free emails/month) + React Email.
   - **Database**: Supabase Free Tier (2 isolated hosted projects: Project #1 = Staging, Project #2 = Production).
   - **Keep-Alive**: Automated 10-minute HTTP ping to `GET /health/ready` to prevent Render free-tier instance sleep.

5. **Strict Quality & Code Gates**:
   - TypeScript: `"strict": true`. No `any` types permitted.
   - Python: Python 3.12, strict Pydantic v2 schemas, complete type annotations, Ruff formatting.
   - CI Quality Gate: Lint + Typecheck + Pytest + Next.js build must pass 100% on every pull request.

---

## 2. Notion Engineering Workspace Synchronization Protocol

From now on, after any meaningful change to the PansGPT codebase (new feature, bug fix, architecture change, or decision made), update the Engineering gallery in Notion (**Project Overview → 🎯 Engineering**) as follows:

1. **Session / Change Log**:
   - Add a row with `Summary`, `Date`, `Area`, `Files Touched`.
   - Check `Verified` ONLY if you actually tested the change.
2. **Decision Log**:
   - If the change involved choosing between approaches, add a row with the `Rationale` and `Alternatives Considered`.
3. **Product Roadmap & Features**:
   - Update the relevant row's `Status`, or add a new row if it is a new piece of work.
4. **Knowledge Base**:
   - ONLY touch Knowledge Base if the change altered the stack, architecture, or a core pattern — never for routine fixes.

> **Formatting Rule**: Keep entries concise and scannable — this is a structured log, not documentation prose.

---

## 3. Monorepo Structure & Workspace Topology

```
pansgpt/
├── apps/
│   ├── web/            # Next.js 15 App Router, React 19, Tailwind CSS v4, assistant-ui
│   ├── api/            # FastAPI, Python 3.12, Pydantic v2, ARQ Worker, PyMuPDF
│   ├── mobile/         # Expo SDK 52+, React Native New Architecture, MMKV, Nitro SQLite
│   └── desktop/        # Electron 33, SQLite embedded database, Context Isolation
├── packages/
│   ├── database/       # Migrations & database schemas (mirrored to supabase/migrations)
│   ├── ui/             # Shared Radix primitives & OKLCH token definitions (Light/Dark/Sepia)
│   ├── types/          # Shared TypeScript DTOs, API contracts, Supabase generated types
│   ├── eslint-config/  # Shared ESLint base configurations
│   └── typescript-config/ # Shared tsconfig bases
├── supabase/
│   ├── migrations/     # Supabase CLI tracked migrations
│   ├── config.toml     # Supabase project configuration
│   └── seed.sql        # Local & staging mock seed data
├── docs/               # Canonical specs (build_roadmap.md, implementation_plan.md)
└── tooling/            # Codegen & type sync utilities (gen-types.sh)
```

---

## 4. Canonical Workflow Commands

| Operation                  | Command                                        | Scope / Notes                                 |
| -------------------------- | ---------------------------------------------- | --------------------------------------------- |
| **Install Dependencies**   | `pnpm install`                                 | Monorepo root                                 |
| **Full Build**             | `pnpm build`                                   | Turbo pipeline (`dependsOn: ["^build"]`)      |
| **Lint All Workspaces**    | `pnpm lint`                                    | ESLint + Ruff                                 |
| **Typecheck TypeScript**   | `pnpm typecheck`                               | `tsc --noEmit` across all TS workspaces       |
| **Run API Pytest Suite**   | `cd apps/api && pytest`                        | Unit & engine integration tests               |
| **Run Web Vitest Suite**   | `pnpm test --filter=web`                       | UI component tests                            |
| **Push DB Migrations**     | `pnpm exec supabase db push`                   | Applies pending migrations to remote Supabase |
| **Reset Local DB + Seed**  | `pnpm exec supabase db reset`                  | Local Supabase Docker environment             |
| **Generate TS DB Types**   | `./tooling/gen-types.sh`                       | Outputs to `packages/types/src/supabase.ts`   |
| **Run Web Dev Server**     | `pnpm dev --filter=web`                        | `http://localhost:3000`                       |
| **Run FastAPI Dev Server** | `cd apps/api && uvicorn app.main:app --reload` | `http://localhost:8000` (`docs` at `/docs`)   |

---

## 5. Key Architectural Patterns & Guidelines

### A. Database Design

- **Unified Tables**:
  - `users`: Replaces split `profiles`, `user_roles`, and `lecturer_profiles`. Scoped by `role` enum (`student`, `lecturer`, `university_admin`, `super_admin`).
  - `documents`: Single table handling admin library monographs and lecturer submissions via `document_status` enum.
  - `chat_messages`: Tree-structured message history using `parent_message_id` for branch generation.
- **Tenancy Scoping**: Strict multi-tenant isolation by `university_id`.
- **Soft Deletes**: `deleted_at timestamptz` with automated daily 30-day purge worker (`purge_soft_deleted_records()`).

### B. Document Ingestion Engine (`apps/api/app/engines/ingestion.py`)

- 8-stage pipeline:
  1. Atomic claim lock (`claim_document_ingestion`)
  2. PyMuPDF parsing & metadata extraction
  3. Cloudflare R2 upload (original & converted)
  4. Structure & table extraction
  5. Semantic chunking (500–1000 tokens, 10% overlap)
  6. Batch vector embeddings via `gemini-embedding-2` (1536 dims) <!-- [DIM 1536] -->
  7. Postgres transactional write to `document_chunks`
  8. Ingestion heartbeat (`heartbeat_document_ingestion`) & status update to `active`.

### C. AI / LLM Orchestration (`apps/api/app/engines/ai.py`)

- Streaming SSE responses (`text/event-stream`) over HTTP/2.
- Dynamic AI Skill system (`ai_skills` registry) supporting Dosage Calculator, Drug Interaction Checker, Chemical Reaction Drawer.
- Semantic route-or-answer decisions run in FastAPI: eligible Groq -> Google -> eligible OpenRouter, using the message and bounded selected history. Simple answers/clarifications reuse that completion; do not restore phrase catalogs or generate a second simple answer. If no eligible model returns a valid decision within the budget, return a retryable error and refund/release the run; do not treat provider unavailability as evidence that RAG is needed. See `docs/semantic-routing-2026-10-23.md`.
- Grounded/deeper generation and vision use eligible Groq -> Google -> OpenRouter with their existing timeouts and capability controls. Scope, permissions, provider privacy and credits remain backend-authoritative.
- General questions are allowed by explicit user decision on 25 October 2026. Semantic routing distinguishes course evidence from public web evidence; current general facts must not enter pharmacy-document retrieval. Resolve relative dates using the configured request timezone and do not fabricate current answers when search is unavailable. See `docs/general-web-routing-2026-10-25.md`; hosted verification remains open.
- Save provisional titles with the first substantive accepted user message, then refine independently with bounded, dedicated provider capacity. Preserve provisional titles on failure and protect final generated and manual names. Use `last_message_at` for activity ordering so rename/pin/archive operations do not reorder unpinned history. Conversation search is owner/university scoped and indexes selected user/assistant message content, excluding private reasoning, hidden branches and deleted chats. See `docs/conversation-management-2026-10-24.md` and `docs/reader-stabilization-stage-3-2026-11-27.md`.
- Presentation previews must read the owned saved PPTX through the backend, not public R2/Office URLs or a synthetic replacement. Parse in a bounded subprocess; render typed allowlisted primitives, preserve download access on preview failure, and clear preview state across account/conversation changes. A requested slide total includes the single automatic cover and is validated before upload. See `docs/presentation-workspace-2026-10-25.md`.
- Deleted conversations are recoverable only by their owner within 30 days. Physical file cleanup uses the durable queue after retention purge; preserve generated files referenced by another chat.

### D. Authentication & Security

- Asymmetric RS256 JWKS verification in FastAPI against Supabase Auth.
- FastAPI dependency role guards: `require_role(["student", "lecturer", "university_admin", "super_admin"])`.
- Per-client API identity authentication (`X-API-Key` header with SHA-256 validation).
- Provider retention policy: Google/Gemini is exempt from the ZDR gate by explicit user decision on 22 October 2026. On 25 October the user approved a separate Tavily public-query retention exception (`TAVILY_PUBLIC_SEARCH_ALLOWED`), without approving uploaded files, full conversations or patient details. Disclose the applicable retention/review/sharing terms; never label either exception as verified ZDR. Other integrations still require verified ZDR. See `docs/provider-privacy.md`. Automated DSAR and Right-to-be-Forgotten deletion handlers remain required.
- Chat image inference resolves owned attachment UUIDs within the authenticated account, university and conversation. Upload does not invoke vision; Send analyses normalized image pixels against the question. Never let model-provided URLs/storage keys bypass this boundary. Authenticated previews stay in temporary browser blob URLs. See `docs/chat-images-2026-10-24.md`.

### E. Frontend & UI/UX Standards

- Three semantic themes: **Light**, **Dark (charcoal)**, and **Sepia Warm Reading Mode** using OKLCH color tokens in `packages/ui`.
- 4-layer virtualized PDF Reader with text highlights, snip-to-chat, and sticky AI sidebar.
- Offline-First PWA via `@serwist/next` with 3 caching tiers and IndexedDB outbox sync.

---

## 6. Platform Implementation Sequence

These phases define delivery dependencies and completion gates. Under Section 1.1, frontend coding against agreed contracts and mocks can proceed ahead of the corresponding backend; this does not certify the phase or bypass its integration/release gates.

1. **Phase 0–3**: Monorepo Scaffolding, Secrets Validation, Multi-Environment Wiring.
2. **Phase 4**: Database Foundation (Schema, Extensions, RLS, Seed, Functions).
3. **Phase 5–7**: Document Ingestion Engine, AI Orchestration, Auth Backend & Pytest API Gates.
4. **Phase 8–17**: Walking Skeleton UI, Design System, PDF Reader, AI Chat, Learn Mode, Quizzes, Notes, Portals.
5. **Phase 18–19**: Credits & Nigerian Payments (Paystack/Flutterwave), Transactional Email (Resend).
6. **Phase 20–22**: Mobile App (Expo SDK 52+), Desktop App (Electron 33), PWA Offline Engine.
7. **Phase 23–29**: Public Pages, Security Hardening, Observability (Sentry + PostHog), Load Testing, Production Launch.
