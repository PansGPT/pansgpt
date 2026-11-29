# Stage 6B final pre-deployment verification

<!-- local-quality-gate=pass -->

The frontend and offline API quality gates passed locally. Request controlled staging execution only after the operational gates in the runbook are satisfied.

The reviewed application baseline is `0784c28a48acdcf88c44d5e1e6a2ebc543238b04`. Local `main` is `6cccd05040254062d63160513572cd39a2acd769`. The verification checkpoint is on `fix/v1-stabilization-checkpoints`. The [execution runbook](staging-preparation-stage-6b-2026-11-28.md) requires that checkpoint's full SHA from the approval record. No hosted operation was performed.

## Locked dependencies

The failed web run had an incomplete pnpm workspace installation. The virtual store and install state existed, but the web workspace lacked package links and the executable shims for its tools. Test imports could not find `@supabase/ssr`, `next/server`, or `mdast-util-gfm`. TypeScript and lint could not start. The available evidence does not identify which earlier installation step left the tree incomplete.

On Windows with Node `22.22.2` and the pinned pnpm `11.9.0`, `pnpm install --frozen-lockfile --force --offline` completed from the existing cache, ran the repository prepare hook, and restored workspace links. On a fresh checkout, use `pnpm install --frozen-lockfile` with a populated cache or approved registry access. Use the forced frozen reinstall to repair an incomplete generated tree. No dependency versions, package manifests, lockfile, or security checks were changed. All three imports resolved through pnpm's linked installation after the repair. [pnpm install](https://pnpm.io/cli/install)

A leftover `node_modules/@commitlint` junction from the previous tool repair redirected pnpm's package links through a temporary directory. The commit message hook exposed the stale link. The local scope now points directly to the two pinned packages already installed by pnpm. This repair affects only the ignored dependency tree.

## Local checks

| Check                                  | Result                                                                                                               |
| -------------------------------------- | -------------------------------------------------------------------------------------------------------------------- |
| `pnpm --filter @pansgpt/web test`      | 143 passed, 0 failed, 0 skipped.                                                                                     |
| `pnpm --filter @pansgpt/web typecheck` | Passed.                                                                                                              |
| `pnpm --filter @pansgpt/web lint`      | Passed.                                                                                                              |
| `pnpm --filter @pansgpt/web build`     | Passed with Next.js 16.4.6 and the CI synthetic environment. Compilation, TypeScript, and 22 static pages completed. |
| Targeted Playwright in Chrome          | 13 passed, 0 failed, 0 skipped.                                                                                      |

The Chrome run used the repository fixture server and synthetic API responses. It covered university-admin and lecturer document uploads, successful and interrupted Reader snips, Chat attachment upload and recovery, artifact download retry, desktop and mobile owned-attachment downloads, and conversation soft deletion and restoration. Cloudflare preflight, signed request enforcement, ownership checks on hosted data, and persisted state across hosted services are verified separately in the acceptance window.

```powershell
# CHROME_EXECUTABLE points to the local Chrome binary.
pnpm --filter @pansgpt/web test:chat library.spec.cjs reader.spec.cjs interactions.spec.cjs settings-storage-privacy.spec.cjs --grep 'private PUT|snip Ask AI|send an owned document crop|during snip upload|image tiles preview locally|draft uploads start before Send|presentation download retries|archive/delete undo recovery|owned upload previews and downloads'
```

## API skip inventory

The serial offline run completed with 1,325 passed, 118 skipped, and two warnings. An earlier run that overlapped the forced package reinstall produced eight failures in timing-sensitive Chat fallback, intent routing, thumbnail, PPTX preview, and Reader snip cases. All eight passed in the full serial rerun with the original deadlines. Hosted load testing still includes presentation-preview and Reader/render latency under contention. [Hosted concurrency checks](staging-preparation-stage-6b-2026-11-28.md#8-hosted-measurements-and-capacity-worksheet)

The seven focused storage cases also passed on this verification run in 10.36 seconds. They used disposable PostgreSQL 18, loopback Redis, and a synthetic loopback S3 fixture. The rehearsal covered the six database skips and the signed PUT test below, including manifest reversal, historical ownership, and exact-key cleanup. [Canonical storage verification](r2-standardization-stage-6b-2026-11-28.md#allowance-and-verification)

| Skip reason                                                  |   Count | Acceptance implication                                                                                                                             |
| ------------------------------------------------------------ | ------: | -------------------------------------------------------------------------------------------------------------------------------------------------- |
| Transactional Chat database absent                           |      16 | Persisted conversation, attachment, discovery, and lifecycle behavior must be witnessed with staging accounts.                                     |
| Dedicated PostgreSQL stabilization database absent           |       2 | Hosted cold start, pool limits, and reconnect behavior remain open.                                                                                |
| Disposable RLS database absent or unreachable                |      11 | Actual grants, academic scoping, and cross-tenant access are release gates.                                                                        |
| Disposable Governance database absent                        |      22 | Actual role, review, and publication boundaries are release gates.                                                                                 |
| Disposable Quiz database absent                              |      42 | Durable generation, submissions, and attempt integrity need the staged worker and migrated database.                                               |
| Disposable Settings database absent                          |       3 | Include account and settings persistence in authenticated acceptance.                                                                              |
| Disposable Governance and Storage schema absent              |       6 | The seven-case focused storage rehearsal covers these six cases and the loopback S3 case below. The actual staging ledger and cutover remain open. |
| Designated Redis for Chat limits or provider capacity absent |      11 | Admission, idempotency, and actual quota accounting must be measured on the verified staging instance.                                             |
| Dedicated database and Redis for the worker absent           |       2 | Supervised staging pickup and recovery remain release gates.                                                                                       |
| Live LibreOffice conversion opt-in absent                    |       1 | Include a synthetic Office upload through actual conversion, indexing, and Reader download.                                                        |
| Live embedding opt-in absent                                 |       1 | Verify the eligible embedding account and quotas on synthetic ingestion during the window.                                                         |
| Loopback HTTP opt-in absent for S3                           |       1 | A loopback replay checks client behavior. Actual Cloudflare conditional writes and CORS still need their hosted witnesses.                         |
| **Total**                                                    | **118** | **Hosted acceptance remains open.**                                                                                                                |

## R2 writer and access review

| Path                                              | Verified storage behavior                                                                                                                                                                                           |
| ------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Library and Governance uploads                    | The shared initialization route uses the validated canonical document ID key for its create-only PUT. The upload receipt guards confirmation and the governance workflow.                                           |
| Office ingestion                                  | The worker writes a canonical `converted.pdf` when needed. A PDF original is read through its saved key.                                                                                                            |
| Chat attachments and Reader snips                 | Both save through the canonical private per-session attachment key. Ownership, lifecycle, and Reader source access come from saved records.                                                                         |
| DOCX, PDF, PPTX, and Markdown artifacts           | File-generating tools use the canonical private artifact key. Saved references preserve ownership and shared references. Inline tool output does not create an R2 file.                                             |
| Picture extraction and thumbnail or PPTX previews | These read existing stored files. Picture metadata and captions persist in PostgreSQL. Thumbnails and previews return generated response data with temporary local processing. None creates a standalone R2 object. |
| Migration, purge, and account erasure             | The copier writes only to a verified manifest destination. The retention paths use saved exact keys and preserve live references and the source-copy rollback hold.                                                 |

The copier opens two clients, reads the versioned source using an Object Read only credential on `pansgpt-library-staging`, and create-checks the copy using Object Read & Write on `pansgpt-staging`. Legacy runtime reads and reference rollback use the legacy binding. Runtime cleanup also needs bucket-scoped write permission for the bucket it cleans. Keep the separately scoped tokens, both objects, and database backup available through the rollback window. Confirm actual runtime identities, bucket scopes, signed PUT replay, CORS, and checksum verification privately during the authorized execution. [Two-bucket credential and rollback procedure](r2-standardization-stage-6b-2026-11-28.md#controlled-migration) · [Cloudflare R2 token permissions](https://developers.cloudflare.com/r2/api/tokens/)

The Library's fabricated upload URL is limited to explicit local development and creates no R2 object. The staging gate requires `ENVIRONMENT=staging` and `LOCAL_DEV_MODE=false`.

## Next execution gate

The founder's first dashboard check is **Render → staging service → Settings**. Verify the tracked branch, Auto-Deploy and Blueprint sync ownership before publishing the staging ref. The documented window requires staging auto-deploy off and production triggers protected. The remaining gates include staging isolation and backlog disposition, a permitted Vercel Preview origin, a verified encrypted database restore and fresh migration ledger, independently checked R2 credentials and Cloudflare behavior, and paired synthetic acceptance within the existing worker and inference budgets. [Ordered execution gates](staging-preparation-stage-6b-2026-11-28.md#execution-checklist)
