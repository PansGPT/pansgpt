# Stage 6B staging execution runbook

**Readiness on 28 November 2026.** The application candidate and local preparation are ready for review. Hosted execution is on hold pending staging isolation, a permitted Preview origin, a verified database restore, backlog disposition and explicit approval of the execution window. The founder storage policy below is approved. Hosted, physical-device and institutional academic acceptance remain open.

Use this runbook for execution. The storage-remediation report, October deployment record and Stage 5 ledger document the history and previously tested behavior. [Storage remediation](storage-security-remediation-stage-6b-2026-11-28.md) · [Historical deployment record](staging-deployment-2026-10-20.md) · [V1 acceptance ledger](v1-stabilization-stage-5-2026-11-27.md#v1-acceptance-ledger)

## Execution checklist

1. Confirm the full approved checkpoint, Git triggers, protected aliases and separate execution authorization.
2. Verify staging isolation and compare runtime credentials privately.
3. Approve redacted backlog dispositions and enforce the staging write freeze.
4. Verify the encrypted backup by restoration, compare the fresh ledger, and rehearse both applicable migrations. Apply only the approved pending set in the authorized window.
5. Approve and stage the exact Preview, API, Auth and R2 settings. Validate the deploy and rollback targets.
6. Promote matched staging builds at the full approved SHA. Keep the existing Production alias outside promotion and verify the paired readiness checks.
7. Run authenticated cold-start, tenant and upload checks using synthetic accounts. Run the Cloudflare witness before approving its document for ingestion.
8. Start the supervised Windows worker window only for approved work. Finish the dependent journeys, measure consumption and shut down within the cutoffs.
9. Record the outcome, apply the scoped recovery procedure if needed, and recheck Production, worker disposition and all outstanding acceptance gates.

## 1. Exact candidate and deployment safeguards

| Revision | Verified identity |
| --- | --- |
| Reviewed application and migration baseline | `118b3b58ac50f732fb9dacf5d4a14711fde09480` on `fix/v1-stabilization-checkpoints` |
| Local `main` and last-known `origin/main` | `6cccd05040254062d63160513572cd39a2acd769` |
| Current hosted revisions in founder inspection | Render staging and Vercel Production-scope deployment both report `6cccd05`. Capture full SHA and deploy ID in each dashboard before the window. |
| Execution checkpoint | The operator must compare the full local preparation commit SHA with the separately recorded approval. Any difference from the reviewed application baseline must be limited to this runbook, historical report notices and the two preparation utilities. |

**Dashboard owners first.** Identify all Git-linked branches, Vercel Preview settings and ignored-build rules, Render deployment hooks, Blueprint source branch, automatic sync and any external automation. This repository's Render Blueprint manages both services, declares staging auto-deploy on and production auto-deploy off, and leaves the selected branches to the service/Blueprint configuration. Keep staging auto-deploy off through the window and establish that a Blueprint sync cannot reset it or touch production. Stage-only Render environment edits use **Save only** before manual deployment. A dashboard exact-commit deploy disables auto-deploy for that service, and recording the off state before branch publication prevents an earlier race. [Render Blueprint spec](https://render.com/docs/blueprint-spec) · [Render exact-commit deploys](https://render.com/docs/deploys#deploying-a-specific-commit) · [Render environment variables](https://render.com/docs/configure-environment-variables)

Use `verify/stage6b-20261128` as the reviewed publication ref after these checks. GitHub CI listens to `verify/**` and `main`; the disposable worker workflow requires a separate manual run or an `ops/staging-worker-check/**` branch. Review Actions variables and the scheduled `API and Web Availability` probe before the cold-start sample. Arrange a quiet interval without polling the staging API, including external uptime checks. Keep the existing production alias, branch, environment and deploy record protected. [Repository workflow](../CONTRIBUTING.md) · [CI](../.github/workflows/ci.yml) · [Worker verification](../.github/workflows/worker-verification.yml) · [Scheduled probe](../.github/workflows/keep_alive.yml)

The first block is local verification. Supply the 40-character SHA from the approval record, even if the local preparation tip looks correct. Save that same value for Render, Vercel, migration and worker evidence.

```powershell
$AppBase = '118b3b58ac50f732fb9dacf5d4a14711fde09480'
$ExpectedMain = '6cccd05040254062d63160513572cd39a2acd769'
$ApprovedSha = Read-Host 'Approved full Stage 6B checkpoint SHA'
if ($ApprovedSha -notmatch '^[0-9a-fA-F]{40}$') { throw 'Enter the full approved SHA' }
$Candidate = git rev-parse --verify 'fix/v1-stabilization-checkpoints^{commit}'
if ($LASTEXITCODE -ne 0 -or $Candidate -ne $ApprovedSha) { throw 'Candidate differs from approval' }
git merge-base --is-ancestor $AppBase $Candidate
if ($LASTEXITCODE -ne 0) { throw 'Storage checkpoint is missing from candidate' }
$PreparationPaths = @(
  'docs/staging-preparation-stage-6b-2026-11-28.md',
  'docs/staging-deployment-2026-10-20.md',
  'docs/storage-security-remediation-stage-6b-2026-11-28.md',
  'tooling/build-staging-fixture.py',
  'tooling/staging-worker-preflight.py'
)
$Unexpected = git diff --name-only $AppBase $Candidate |
  Where-Object { $_ -notin $PreparationPaths }
if ($LASTEXITCODE -ne 0 -or $Unexpected) { throw 'Review application changes before promotion' }
if ((git rev-parse --verify main) -ne $ExpectedMain) { throw 'Review the changed local main ref' }
$Candidate
```

From a clean detached checkout at that SHA, use the approved staging window for the following **publication commands**. Compare the live remote `main` ref, confirm the destination ref is fresh or already exactly equal to the candidate, and stop if the repository or automation differs from approval. The GitHub push may trigger a Preview and CI, so obtain approval for both before running it. Review the repository's effective rules and successful CI/disposable worker results before activating the paired services.

```powershell
$RemoteMain = git ls-remote --exit-code --heads origin refs/heads/main
if ($LASTEXITCODE -ne 0 -or ($RemoteMain -split '\s+')[0] -ne $ExpectedMain) {
  throw 'Review the live main ref before publication'
}
$PublishRef = 'refs/heads/verify/stage6b-20261128'
$Existing = git ls-remote --heads origin $PublishRef
if ($LASTEXITCODE -ne 0) { throw 'Unable to verify staging ref' }
if ($Existing -and ($Existing -split '\s+')[0] -ne $Candidate) { throw 'Staging ref already points elsewhere' }
git push --porcelain origin "${Candidate}:${PublishRef}"
if ($LASTEXITCODE -ne 0) { throw 'Staging ref publication failed' }
$Published = git ls-remote --exit-code --heads origin $PublishRef
if ($LASTEXITCODE -ne 0 -or ($Published -split '\s+')[0] -ne $Candidate) { throw 'Published SHA differs' }
```

## 2. Isolation and runtime identity

Founder dashboard readings are snapshots. Recheck them at execution. Historical usage reflects mostly one founder's development activity. Record service IDs, scope, plan, effective targets, redacted credential matches, UTC timestamps and pass/fail. Keep credentials, connection strings, authorization headers, signed URLs and private payloads in the approved secret store or operator workspace.

| Service | Founder evidence | Gate before execution |
| --- | --- | --- |
| Render | Staging is Free Docker in Frankfurt at `6cccd05`, currently reports `ENVIRONMENT=development`, and has Quiz and Governance true. Its CORS allowlist excludes the Vercel origin. Production's latest deploy failed and its environment is incomplete. | Verify staging service ID, linked ref, effective environment groups, outbound/instance allowances and rollback deploy. Map Production's settings privately enough to rule out shared resources. Preserve Production as observed. |
| Vercel | One project `pansgpt-web`, Production-scope `6cccd05`, alias `https://pansgpt-web.vercel.app`. Supabase public variables exist only in Production scope, and Preview builds have repeatedly failed. | Confirm eligible Hobby use, exact branch Preview origin, build-error cause, Preview-only variables, and operator access/protection. Privately resolve the existing alias's actual API and Supabase dependencies. |
| Supabase | One active Free Nano project, one paused archive, about 42 MB, scheduled backups unavailable, custom SMTP disabled, Auth references the current Vercel alias. | Verify that active ref `nrzbjhqtcxlfiyvoeanb` is exclusively staging or isolated from production-facing consumers. Identify exact DSN, Auth issuer/JWKS, pool mode, per-role backend pool and client limits. Certificate-verified read-only SQL reported PostgreSQL max connections 60 and six visible client connections at the snapshot. This is a single database sample. Effective session/transaction pooler limits and peak usage still require dashboard evidence. |
| Upstash | `profound-hookworm`, Free 500,000 commands/month, about 40,000 used, four main queue entries and zero picture entries. Production Render has no visible Redis configuration. | Attest exact TLS TCP resource across API and workers, verify inherited groups/other consumers, and prove exclusive staging use. Approximate snapshot headroom was 460,000 commands. Confirm time, reset and fresh usage before a worker window. |
| Cloudflare R2 | Private `pansgpt-library-staging`, Standard, development URL disabled, no custom domain or CORS policy. Account token scoped to this bucket with Object Read & Write. | Verify which credential each runtime actually uses by private comparison and authenticated HEAD of the exact bucket. Record a pass or mismatch without any credential identifier in shared logs. Confirm production and the archived project cannot share staging object ownership or writes. |
| Groq | Free, global ZDR enabled. Each relevant generation model shows 8,000 TPM and 200,000 tokens/day. | Match the active runtime account and models, recent RPM/concurrency and request ceilings, reset, and model eligibility. Treat displayed limits as per-model upper bounds pending confirmation of shared buckets. |
| Google | Free Embedding 2 shows 100 RPM, 30,000 input TPM and 1,000 requests/day. Historical embedding use reached 96 RPM. | Confirm active quota project, minute and daily headroom, 1536 dimensions, and actual Gemma generation limits separately. Preserve the approved retention exception and its disclosure. |
| OpenRouter | Balance is negative $0.20 and account privacy settings are permissive. | Exclude from the acceptance route and capacity model until billing availability, exact model/endpoint and privacy eligibility are independently approved. Preserve the privacy guard. |

Plan for up to 10 connections per API process and three per worker process, or 16 for one API and both workers, before external clients, deploy overlap, maintenance or recovery. Verify the actual application pool settings and distinguish session pooler client limits from PostgreSQL backend usage.

Inspect where config is inherited, including an attached environment group and workers' inherited process environment. A missing variable on the Production service screen is insufficient proof of isolation. A separate `AI_CAPACITY_SCOPE` isolates admission keys only. ARQ uses `arq:queue`, `arq:picture_queue` and Redis Pub/Sub includes `pansgpt:quiz:wake`. Use an exclusively staging Redis resource. Confirm provider account sharing and reconcile live capacity before a scope/key rollover. Use staging `AI_CAPACITY_SCOPE=pansgpt-staging`; preserve guard accounting and independently budget any shared provider account. [Upstash pricing](https://upstash.com/pricing/redis) · [Supabase connection settings](https://supabase.com/kb/troubleshooting/how-to-change-max-database-connections-_BQ8P5) · [Provider privacy exceptions](provider-privacy.md)

## 3. Existing backlog and write freeze

Operators record Redis queue counts and reconcile the four main entries to authoritative staging job state, ownership and expected action. Their count is a separate signal from PostgreSQL job counts. The current read-only SQL confirmed two active Quiz jobs, three storage-cleanup rows and zero pending/delivered ingestion outbox rows. Use the current staged ledger to record redacted job type, state, safe ownership alias, age/lease, and disposition for each eligible item. Include delayed and orphan-candidate jobs, expired leases, cleanup attempts and prefix jobs. Pause execution for an unknown owner, unexpected work or a shared queue. Use normal authorized cancellation/recovery paths only after approval. Keep the 65 unmatched historical objects untouched. No enumeration of raw Redis job payloads is needed.

Pause or positively gate staging writes before the consistent backup and migrations. Account for the active app, clients, workers and database cron jobs that can mutate relevant rows. Capture the last issued old PUT time, including both Library and Documents route aliases, then drain the 900-second signed PUT lifetime and check for transfers still in flight. Keep the old staging API's upload/confirmation URLs unavailable until the new pair is active. If a write freeze cannot be isolated and enforced, stop. Preserve current app and shared service state outside staging. [Cloudflare presigned URLs](https://developers.cloudflare.com/r2/api/s3/presigned-urls/) · [Storage lifecycle evidence](storage-security-remediation-stage-6b-2026-11-28.md#upload-and-cleanup-contract)

## 4. Verified encrypted backup and migrations

**Dashboard owner** supplies the verified staging ref, direct or session-pooler connection, project CA, and protected backup custody. **Operator** uses a dedicated staging-linked checkout with Supabase CLI 2.116.0 and Docker on an approved machine. The Supabase CLI dump procedure requires Docker; arrange that machine before the window. Use a private encrypted volume with restricted ACLs for temporary plaintext and the encrypted archive. Disable session transcription and verbose logs, authenticate from the local secret store, and keep database passwords and DSNs out of command-line arguments and shell history. Capture an encrypted artifact checksum, source ref, UTC recovery point, CLI versions, access list and recovery operator.

From the reviewed checkout, after verifying isolation and in the approved backup window, verify the source ref and take the dumps. Set `$BackupDir` to the previously created encrypted directory outside the repository. Check exit code and nonempty file after each export.

```powershell
pnpm exec supabase link --project-ref nrzbjhqtcxlfiyvoeanb
pnpm exec supabase migration list --linked
pnpm exec supabase db dump --linked --file (Join-Path $BackupDir 'roles.sql') --role-only
pnpm exec supabase db dump --linked --file (Join-Path $BackupDir 'schema.sql')
pnpm exec supabase db dump --linked --file (Join-Path $BackupDir 'data.sql') --data-only --use-copy --exclude 'storage.buckets_vectors' --exclude 'storage.vector_indexes'
pnpm exec supabase db dump --linked --file (Join-Path $BackupDir 'history-schema.sql') --schema supabase_migrations
pnpm exec supabase db dump --linked --file (Join-Path $BackupDir 'history-data.sql') --schema supabase_migrations --data-only --use-copy
```

Seal the five files using the operator's approved backup encryption. This example uses `tar.exe` and `age` with an approved public recipients file. Choose a new unique `$Archive` path and keep the recovery identity in the separate restricted secret store. Check the exit code at every stage.

```powershell
$Tar = Join-Path $BackupDir 'logical-backup.tar'
tar.exe -cf $Tar -C $BackupDir roles.sql schema.sql data.sql history-schema.sql history-data.sql
if ($LASTEXITCODE -ne 0 -or (Test-Path -LiteralPath $Archive)) { throw 'Check archive creation and destination' }
age -e -R $BackupRecipientsFile -o $Archive $Tar
if ($LASTEXITCODE -ne 0) { throw 'Backup encryption failed' }
Get-FileHash -LiteralPath $Archive -Algorithm SHA256
```

On the disposable restore host, verify the sealed checksum first. With a fresh ACL-restricted encrypted extraction directory as `$RestoreDir`, decrypt to a tar file there with `age -d -i $BackupIdentityFile -o $RestoreTar $Archive`. Check archive entries before extracting the five expected files with `tar.exe -xf $RestoreTar -C $RestoreDir`. Use that directory as `$BackupDir` in the restore example. Retain only encrypted artifacts in normal backup custody. [age CLI usage](https://github.com/FiloSottile/age#usage)

Use the supported logical restore sequence against an isolated, fresh, disposable Supabase-compatible instance with the matching managed schemas, roles and extensions. No blank hosted project or paid service is required if a compatible local stack is available. Use a separate closed-network local target with the role needed for restoration, secure local connection settings and testable Auth. Confirm the target through `SELECT inet_server_addr(), current_database(), current_user` before running restore. With `psql` pointed at that confirmed disposable target and the archive extracted on the encrypted volume, restore roles and schema, then import data with triggers disabled in the restore transaction. Restore the migration ledger separately, using the approved handling for any preexisting ledger schema on the disposable instance.

```powershell
# Set these three values for the disposable loopback restore target only.
if ($RestorePort -notmatch '^[0-9]{2,5}$' -or $RestoreDatabase -notmatch '^[a-z][a-z0-9_]+$' -or -not $RestoreUser) {
  throw 'Set the disposable restore target first'
}
$RestoreConnection = @('--host', '127.0.0.1', '--port', $RestorePort, '--dbname', $RestoreDatabase, '--username', $RestoreUser)
psql @RestoreConnection --no-psqlrc --variable ON_ERROR_STOP=1 --command 'SELECT inet_server_addr(), current_database(), current_user'
if ($LASTEXITCODE -ne 0) { throw 'Restore target check failed' }
# Continue after the operator compares the returned identity with the disposable instance.
psql @RestoreConnection --no-psqlrc --single-transaction --variable ON_ERROR_STOP=1 `
  --file (Join-Path $BackupDir 'roles.sql') --file (Join-Path $BackupDir 'schema.sql') `
  --command 'SET session_replication_role = replica' --file (Join-Path $BackupDir 'data.sql')
if ($LASTEXITCODE -ne 0) { throw 'Role, schema or data restore failed' }
psql @RestoreConnection --no-psqlrc --single-transaction --variable ON_ERROR_STOP=1 `
  --file (Join-Path $BackupDir 'history-schema.sql') --file (Join-Path $BackupDir 'history-data.sql')
if ($LASTEXITCODE -ne 0) { throw 'Ledger restore failed' }
```

Review actual dump coverage for Auth users and identities, custom Auth triggers/policies, roles/grants, `vector` and `pg_cron`, migration history and any encrypted tables or Vault dependencies before calling the backup recoverable. Verify counts, synthetic login or token issuer compatibility, trigger presence, representative RLS and critical job and storage reference tables. Restore any custom managed-schema objects using the reviewed versioned definitions rather than dashboard SQL edits. Record Auth settings and cron separately and keep outbound integrations and scheduled workers disabled on the restore target. Verify secrets and key material privately if the project actually uses Vault/column encryption. R2 bytes require a separate recovery inventory and plan. Keep existing R2 objects and the historical cohort untouched. Review archive retention and the recovery point before allowing staging writes. [Supabase CLI backup and restore](https://supabase.com/docs/guides/platform/migrating-within-supabase/backup-restore) · [Database backups](https://supabase.com/docs/guides/platform/backups)

The certificate-verified read-only retry found **39 of 41** local versions applied, zero remote-only versions and the two pending versions below. Repeat the comparison at the execution window. Stop for remote-only versions, duplicate live timetable groups, unreviewed schema drift, or an unexpected pending version.

1. `20261127120000_scope_live_timetable_uniqueness.sql`
2. `20261128120000_storage_ownership_and_upload_integrity.sql`

Inspect timetable duplicate counts (live rows grouped by campus, level, day, slot, course, academic session and semester), lock exposure, and relevant pre-existing upload and artifact references. Triage any old incomplete upload without guessing its verified state. On the verified staging-linked checkout, run the following only in the authorized migration window with the validated backup and confirmed database identity.

```powershell
pnpm exec supabase migration list --linked
pnpm exec supabase db push --linked --dry-run
# The operator compares the dry run with the approved pending set before proceeding.
pnpm exec supabase db push --linked
pnpm exec supabase migration list --linked
```

Verify both ledger entries, term-aware live uniqueness, storage verification columns/constraint, restrictive document RLS, revoked direct document mutation, the guarded ingestion claim, reference backfill and retention function/index. Confirm Quiz answer-key grants, active cron registrations, storage/outbox counts and application role boundaries. Earlier local PostgreSQL/Redis rehearsals included these contracts on a disposable fixture. A compatible, restore-tested staging procedure is still required. [Timetable migration](../supabase/migrations/20261127120000_scope_live_timetable_uniqueness.sql) · [Storage migration](../supabase/migrations/20261128120000_storage_ownership_and_upload_integrity.sql)

## 5. Dashboard configuration and paired promotion

1. **Vercel owner.** Proceed only after Vercel Hobby eligibility is confirmed for this use or an already entitled environment is approved. Use a Git Preview on the reviewed verification ref. A read-only GitHub metadata check confirmed a public organization repository with default branch `main`. This clears the published private-organization Git restriction, while Hobby use eligibility and the project build failure still require owner review. Identify the branch-specific generated HTTPS origin in Deployment Details or project Preview Domains, including the actual Vercel scope suffix, and pin that ref for the window. Confirm Preview protection and invited operator access. Configure `NEXT_PUBLIC_APP_URL` to that same stable origin, `NEXT_PUBLIC_API_URL` to staging Render, and `NEXT_PUBLIC_SUPABASE_URL` plus `NEXT_PUBLIC_SUPABASE_ANON_KEY` to the verified staging Auth project. Align the server-side `X_API_KEY_WEB` with staging Render. Set only the approved branch's Preview variables. If branch selection needs an existing build/ref, coordinate the initial Preview creation as an approved potentially nonfunctional build and keep it protected. Diagnose its build log, settings, branch/commit author access and missing variables, then redeploy the exact same ref in Preview scope. Leave `main` and the existing alias at their recorded deployment. If eligible branch Preview or isolation cannot be established, continue local verification and hold hosted acceptance. [GitHub repository metadata](https://api.github.com/repos/PansGPT/pansgpt) · [Vercel Git eligibility](https://vercel.com/docs/git) · [Vercel Hobby](https://vercel.com/docs/plans/hobby) · [Preview scope](https://vercel.com/docs/deployments/environments#preview-environment-pre-production) · [Branch variables](https://vercel.com/docs/environment-variables#preview-environment-variables) · [Generated URLs](https://vercel.com/docs/deployments/generated-urls)
2. **Supabase owner.** On the verified isolated project, add only the actual Preview callback paths and approved query variants needed for signup and recovery, checking the app's `/auth/callback` and allowed `next` routes. Match the web app's canonical URL to that origin. Confirm any OAuth redirect and email template behavior with the intended app. A default-SMTP trial can use already authorized team-controlled inboxes within the currently documented two-mails/hour limit. Full external-recipient acceptance requires working custom SMTP and a verified sender. `pansgpt.com` is a placeholder and there is no assumed sending domain. Preserve any existing site's Auth settings until ownership and isolation are established. [Supabase redirects](https://supabase.com/docs/guides/auth/redirect-urls) · [Default SMTP limits](https://supabase.com/docs/guides/auth/auth-smtp)
3. **Render owner.** On staging only, save `ENVIRONMENT=staging`, `LOCAL_DEV_MODE=false`, exact `FRONTEND_URL` and `ALLOWED_ORIGINS`, and the verified staging DB/TLS, JWKS/issuer, Supabase server keys and Redis/R2 settings. Keep `AI_CAPACITY_ENABLED` and `CHAT_ACTION_RATE_LIMIT_ENABLED` true. For the acceptance window verify `ENABLE_AI`, `ENABLE_INGESTION`, `ENABLE_QUIZ`, `ENABLE_GOVERNANCE` true and `ENABLE_QUIZ_INVENTORY`, `EMBEDDER_FAKE_MODE`, `VISION_FAKE_MODE` false. Match eligible Groq credentials and ZDR evidence to `GROQ_ZDR_CONFIRMED`, and preserve the existing approved Google exception and embedding identity. Leave OpenRouter ineligible and payments unarmed. Review settings against workers. Use **Save only** followed by **Deploy a specific commit** at the approved full SHA after the migrations and gates pass.
4. **Cloudflare owner.** In R2 → staging bucket → Settings → CORS Policy, replace the illustrative origin below with the exact approved Preview origin. Verify the private bucket settings and runtime credential match. The browser sends the API-signed `Content-Type` and `If-None-Match` for PUT. The optional signed GET needs only browser-safelisted response headers. API CORS separately covers authenticated PDF range requests and the API exposes range response headers. The production-scope Vercel alias stays outside the staging allowlists. [R2 CORS](https://developers.cloudflare.com/r2/buckets/cors/) · [R2 atomic conditions](https://developers.cloudflare.com/r2/api/s3/conditional-operations/)
5. **Paired verification.** Match Render Deployment Details and Vercel Preview Deployment Details to the same full approved SHA and record both deploy IDs. Keep staging access limited to operators while either half is pending. Check `/health/infrastructure` and `/health/ready`, preflight for the exact Preview origin, issuer, authenticated app request and a denied unrelated origin. Ensure the staging Vercel build no longer uses the Production-scope env values. Check the Production alias and old commit after the window, without publishing to it. Enable workers only after the backlog, budget and acceptance safety gates below are satisfied.

```json
[
  {
    "AllowedOrigins": ["https://REPLACE-WITH-APPROVED-PREVIEW.vercel.app"],
    "AllowedMethods": ["PUT"],
    "AllowedHeaders": ["Content-Type", "If-None-Match"]
  },
  {
    "AllowedOrigins": ["https://REPLACE-WITH-APPROVED-PREVIEW.vercel.app"],
    "AllowedMethods": ["GET"]
  }
]
```

**Founder storage policy.** Conversations, attachments and artifacts are owner-only. Platform super-admins have no automatic access. Institutional learning materials follow academic permissions. Personal ownership survives an affiliation change, and known restricted derivatives follow current source authorization and revocation. Retain historical objects with uncertain ownership or provenance and withhold uncertain access pending resolution. The 65 unmatched objects stay untouched. Old saved references with verified owner and campus can still lack source metadata, so limit the acceptance window to synthetic accounts and fixtures and keep the historical-provenance release gate open. Institution transfers and physical key reorganization are deferred.

## 6. Supervised Windows workers and Redis budget

These commands are for the approved acceptance window. Use the reviewed candidate's tooling and Python dependencies from a clean checkout. Python 3.12 and frozen API dependencies are required. Confirm LibreOffice is installed for Office conversion and use the supported `SOFFICE_PATH` when needed. Workstation connectivity is outbound TCP 5432 for the verified Supabase session pooler and 6379 for TLS Redis, plus HTTPS for Supabase Auth, R2 and eligible inference. There is no server port to expose on the workstation. Keep AC power, sleep disabled for the window, and internet stable. Submit one heavy ingestion at a time until native extraction under load has been qualified.

Prepare the Windows virtual environment with `uv sync --frozen --no-dev --python 3.12` from `apps/api`, then return to the repository root. Use the prepared CLI below instead of the combined development launch, which can read development credentials and start additional services.

1. Use a fresh PowerShell console and an ignored directory such as `.tmp/stage6b-operator`. Put only the approved staging `.env` and trusted Supabase CA in that directory. Restrict access to the operator. Keep the worker file separate from the migration-login details. Copy exact flags from the readiness matrix. For verified Postgres TLS, use `sslmode=verify-full` and an encoded absolute or relative `sslrootcert` in the per-process DSN. In a run, a path in the Windows DSN must resolve from the operator directory. Let Render use its own verified certificate configuration and path.
2. Compare the full approved commit using `git rev-parse HEAD` and verify it equals section 1. Run the offline preflight below with the real TCP hostname from the verified staging-only Upstash project. It uses a separate dotenv, checks the target identifiers, rejects inherited app setting overrides, and does not open network connections. A pass reflects local configuration. Record dashboard checks for isolation and quotas separately.
3. Before workers, check authenticated API readiness, the PostgreSQL migration ledger and read-only backlog counts. Inspect Upstash Usage and queue cardinality with `ZCARD arq:queue` and `ZCARD arq:picture_queue` in the verified staging Data Browser. Compare the current redacted counts and approved dispositions from section 3. The startup reconciliation and scheduled cleanup can touch this work. Have the service owner review ownership and expected disposition, then recheck counts before launch. Inspect R2 bucket access with a read-only HEAD and observe actual provider traffic only after approval. Avoid Redis commands that enumerate or expose job payloads.

```powershell
# Run at the repository root in each worker console.
$Repo = (Resolve-Path .).Path
$Operator = Join-Path $Repo '.tmp/stage6b-operator'
$Python = Join-Path $Repo 'apps/api/.venv/Scripts/python.exe'
$env:PYTHONPATH = Join-Path $Repo 'apps/api'
$env:PYTHONUTF8 = '1'
$env:AWS_EC2_METADATA_DISABLED = 'true'
$StagingRedisHost = Read-Host 'Verified staging-only Upstash TCP hostname'
& $Python (Join-Path $Repo 'tooling/staging-worker-preflight.py') --env-file (Join-Path $Operator '.env') --redis-host $StagingRedisHost
if ($LASTEXITCODE -ne 0) { throw 'Staging preflight failed' }
Set-Location -LiteralPath $Operator

# Console A, main worker
& $Python -u -m workers.runner

# Console B, instead of the preceding line, only when a picture job is due
& $Python -u -m arq workers.settings.PictureWorkerSettings
```

4. Keep each console in the foreground and assign one named operator. Record the UTC start, planned stop, revision, locally owned PID, work IDs and budget reading. Observe main worker PostgreSQL initialization, `quiz_wake_listening` or the durable polling fallback, document progress, Quiz lease state, and Redis reconnection warnings. Observe the picture burst's job count and exit. A future deferred job may keep the burst waiting. Check the budget and stop time before any second run. On a startup validation error, record the failed variable or dependency and keep the raw exception private.
5. Before the stop time, cease test submissions and wait for the approved jobs to complete or cancel through their owner-facing application paths. Stop an idle main worker with Ctrl+C once and allow up to 120 seconds for shutdown. If an owned process remains at the hard cutoff, stop only that verified process and its owned child tree and record an interrupted run. Confirm both workers exited and there are no unexpected queue claims. Keep manual control of the picture burst, without a scheduled restart or restart-on-failure loop.

In a monitoring console, list only process identifiers if an operator needs to confirm which worker is still running. Match the parent to the console that launched the reviewed worker before taking action.

```powershell
Get-CimInstance Win32_Process -Filter "Name = 'python.exe'" |
  Where-Object { $_.CommandLine -match ' -m (workers\.runner|arq workers\.settings\.PictureWorkerSettings)( |$)' } |
  Select-Object ProcessId, ParentProcessId
```

6. For interruption recovery, record the last job state and restore valid connectivity first. Restart one main worker in a new approved budget window. Existing code has a five-minute Quiz lease and can re-enqueue unfinished work after expiry and bounded attempts. Ingestion heartbeats are 30 seconds apart. An abandoned delivered document candidate is reconciled after 40 minutes with a missing or stale 10-minute heartbeat, subject to eligibility. Picture work uses its own queue, ownership checks and retry bound. Re-run a controlled burst when outstanding approved pictures are due. Validate terminal state, expected question/chunk counts and single publication. Avoid manual Redis key deletion, lease edits, or resets.

The native loopback rehearsal ran both exact module commands. The main worker subscribed on real Redis and exited after Ctrl+C with the Windows interrupt status `0xC000013A`. The empty picture burst exited normally with status 0. These checks covered idle shutdown. Verify drain and lease behavior with a synthetic job before relying on active Windows shutdown during the session. ARQ 0.28's test-only `handle_signals=False` close path uses `SIGUSR1`, which is unavailable on Windows.

[Main worker runner](../apps/api/workers/runner.py) · [Document outbox](../apps/api/app/engines/job_outbox.py) · [Quiz lease and dispatch](../apps/api/workers/quiz.py)

### Redis session budget

Use **one 30-minute main window and at most one 10-minute picture burst** within the window for the first run. Stop accepting new work at minute 20. The 30-minute limit includes startup, teardown, recovery and work under supervision. Set a separate countdown before issuing the command. A job not due or unable to complete in time moves to another approved window.

| Component | Initial planning reserve |
| --- | ---: |
| Main idle, queue polling, crons, normal bookkeeping | 2,100 commands at 4,200/hour |
| Startup, reconnect, reconciliation and cleanup variance | 1,000 commands |
| One 10-minute picture worker, including active polling | 1,250 commands before provider calls |
| Five Chat/Reader actions with artifact/fallback, two Quiz flows, ingestion and settlement | 2,000 commands as an allowance for scripted workload and retries |
| Existing API activity, other authorized users, dashboard lag and uncertainty | 3,650 commands |
| **Maximum session planning allowance** | **10,000 commands** |

Capture Upstash month-to-date commands, limit, reset, synchronized timestamp and other service activity at start, midpoint and end. Also record actual main/picture minutes, admitted calls, retries and observed job counts. Compare the dashboard's total delta with the estimate. Treat it as combined use of the Redis resource unless other activity can be measured explicitly. The loopback sample does not determine Upstash's treatment of Lua subcommands, pooled connections or upstream retries.

Open the first session only with **75,000 or more commands remaining** and usable dashboard evidence. Stop new jobs at **7,500 incremental commands** or **60,000 commands remaining**, whichever comes first. Use **10,000 planned commands** as the hard session limit and keep **50,000 commands** as a monthly buffer. If the meter is unavailable or stale, end the window at the supervised cutoff and reconcile before another session. Never bypass admission, trim receipts or suppress reconciliation to extend the window. The approximate 460,000-command dashboard headroom is from the founder snapshot. It does not extend either session cutoff. Compare the sum of daily worker, API and student demand with the monthly allowance in section 8.

[Upstash metrics](https://upstash.com/docs/redis/howto/metrics-and-charts) · [Upstash pricing](https://upstash.com/pricing/redis)

## 7. Controlled authenticated acceptance

Prepare operator-owned browser profiles and identities using email addresses the team controls. **A** is a new student at synthetic institution A and the target academic level. **B** is a student at synthetic institution B. **R** is the authorized institution A reviewer, separate from the submitting lecturer **L** where the role contract requires it. A designated platform administrator arranges two permitted test institutions and grants through the existing supported staging workflow. If only one test institution is available, foreign-institution acceptance stays open. Add a wrong-level student and a same-campus peer lecturer for required denial checks, a different same-campus student for private files, and an approved platform administrator for the owner-only negative case. Avoid profile reassignment of real users. Do not create records or send email until execution approval. Record how aliases and domains were verified. Remove only acceptance-owned records using normal product flows after evidence review.

At the candidate root run `apps/api/.venv/Scripts/python.exe tooling/build-staging-fixture.py`. It builds the existing six-source [Quiz benchmark](../apps/api/tests/fixtures/stabilization-quiz.json) into a text PDF with one raster interaction diagram on physical page 5. The 43,287-byte PDF reproduced the same SHA-256 in two runs. Real local extraction produced six chunks and one page-5 picture item with deterministic 1536-dimensional embeddings. Use a run-tagged synthetic course and upload title. Review the page 2 calculation **60 mg ÷ 20 mg/mL = 3 mL**, page 4 dissolution values, and page 5 predicted increase in Y exposure with insufficient evidence for an adverse-event rate. Use the same approved content for any presentation and chart prompt.

For every row, record UTC time, revision, browser/device, identity alias, synthetic IDs, HTTP and durable state, latency, dependency/resource error category, observed provider, actual results, and outcome. Keep secrets, full bearer tokens, private URLs, generated medical text containing personal data and private student information out of the evidence. Use a controlled loopback or process-local fault for infrastructure outage tests that would otherwise affect shared hosted services.

| Step | Execute in order | Acceptance evidence |
| --- | --- | --- |
| **B01 · Cold start and concurrency** | With the operator allowed to control the test window, allow existing Render staging to become cold without automated warm-up. Time first liveness, infrastructure, full readiness, then actual sign-in and authenticated reads. From A and B follow the 1/2/4/8 navigation ladder in section 8 before any inference concurrency. Monitor database pool utilization, Redis commands and Render memory. | Real authentication works across cold start. No cross-tenant data. Connection counts fit the actual pool budget, with bounded errors and recovery. For hosted reconnect drills use scoped fault injection approved for staging or a recorded natural interruption. Preserve separate loopback restart evidence when the hosted fault cannot be safely exercised. |
| **B02 · New student and isolation** | A signs up through the normal UI, receives verification using an approved test inbox, onboards, sees the correct institution and level, refreshes, logs out, logs back in, and uses recovery through the controlled inbox. B attempts A's protected URLs in a separate browser profile. | Record mail outcome, membership proof, issuer/signature verification and proper access denial. Verify unauthorized and suspended accounts as permitted. Use synthetic identities for all negative cases. |
| **B03 · Governance and ingestion** | L or another authorized submitter uploads the generated PDF and confirms the new record. Review pending state. R approves in Governance with an audit reason. This approval moves the document active and creates the **durable ingestion job**. Main worker picks it up, extracts text and writes embeddings. Once page 5 is queued, run picture burst. A then opens/searches the document after publication. Before approval, a same-campus peer lecturer attempts the unpublished file and its thumbnail and signed link. R checks access under the reviewer policy. B and wrong-level accounts try to access the same document ID. | Evidence includes upload/approval ordering, audit event, job UUID, job terminal states, 1536-dimensional indexed chunks, successful image processing, expected page context, and durable publication. Prove an ordinary student cannot upload into or approve the institutional library. Check student visibility during processing instead of equating an approval toast with completed indexing. |
| **B04 · Reader transport and Chat** | A opens the PDF and reloads. Inspect a valid byte range in browser Network. Select page 2 text, ask for the calculation, then snip the page 5 diagram and ask why exposure changes. Ask for the supplied adverse-event rate. Observe early naming before response finishes, close/reopen Reader, reload saved conversation, and follow cited physical pages. B attempts the owned PDF path in its own authenticated session. | Expected 206 with correct `Content-Range` for a valid bounded range, 416 for a truly unsatisfiable range and safe denial when unauthorized. Source support matches pages 2 and 5, uncertainty is clear, and saved answers/titles remain owned. Confirm no public document URL was required. |
| **B05 · Artifact and failure recovery** | Ask for a supported chart of page 4 dissolution by time. Verify same-university and platform-super-admin denials for another user's artifact and preview. Verify soft-deleted private access is denied until restore, with current source permission still required. In a separate conversation request a short PPTX. Refresh and reopen after a saved artifact. Exercise stop and retry or an approved controlled provider failure before and after a durable result. For contention, open the saved PPTX preview from two authenticated sessions while the worker processes one approved synthetic job and an authenticated Reader/Chat stream is active. Repeat once in isolation and once under this controlled load. | Graph values match the fixture. Artifacts and their authenticated downloads survive appropriate retry/reload with no duplicate charge. Record both parser and route latency, status, CPU/RSS and workload. The known preview has an eight-second child wait and a 15-second route budget. Any busy-run preview 503 is an open failure even if the isolated run passes. Process-restart durability for active Chat remains a distinct limitation. |
| **B06 · Quiz objective and written** | A selects the staged handout, generates a five-objective timed quiz, saves an answer/flag, refreshes, confirms the original server deadline and submits once plus an identical retry. Generate a short-answer quiz, use a defensible answer and an incorrect one checked against the resulting source, then reopen results. Inspect active taking responses and use B to attempt A's attempt and result IDs. | Worker completes the full set before attempts open. Server timing, revision and question snapshots survive refresh. Objective score matches the answer key, written grade matches source rubric, and a provider failure preserves submitted answers and shows its real status. Active responses expose no answers or explanations. Duplicate submit creates one result. Source navigation reaches authorized physical pages. |
| **B07 · Timetable, settings and accounting** | R creates an approved current-term slot and tests same-term conflict, future term and removal/recreation. A checks Home and Planner, both before and after refresh. Using A and B separately, verify browser PDF storage measurement/clear, sign-out, account switch and revocation. For Chat/Reader/Quiz record the existing policy's credit and admission deltas before and after accepted, failed and retried operations. | No wrong-term or cross-institution schedule; restricted actors cannot publish. No stale private data after switching accounts; cached bytes still require authorization. Charges and refunds agree with the configured policy, naming incurs no student charge, intent retries remain idempotent, and capacity failures differ from credit failures. |

**B08 · Cloudflare conditional-write witness.** Run this with a new synthetic document before approving or letting any worker ingest that document. Use the exact authorized Preview origin and record browser OPTIONS success for PUT with `content-type, if-none-match`, as well as a denied unrelated origin. The valid signed PUT must succeed with the actual file length. Retry its signed URL with the same headers and different same-length synthetic bytes, and require HTTP 412. Use fresh throwaway reservations for wrong MIME/length checks and confirm such writes cannot publish. Through the trusted staging route compare redacted size and ETag or a synthetic-byte digest before and after replay, confirm twice, and compare returned outbox job ID or pending-review state. Verify that current authorized Reader GET works via a signed URL when used, that revocation prevents new links and authenticated reads, and that a previously issued bearer GET is tested against its up-to-900-second lifetime. Keep all private URLs and payloads out of shared evidence. [R2 conditional writes](https://developers.cloudflare.com/r2/api/s3/conditional-operations/) · [Storage run history](storage-security-remediation-stage-6b-2026-11-28.md)

Compare synthetic academic responses to the fixture directly. A lecturer or other qualified reviewer must separately validate institutional citations, ambiguous percentage wording, repeated concepts, direct evidence versus inference, and generated rubric quality. Desktop/mobile browser checks stay separate from physical Android and iOS acceptance. [Academic checklist](v1-stabilization-stage-5-2026-11-27.md#academic-acceptance)

## 8. Hosted measurements and capacity worksheet

Reserve an explicitly approved synthetic traffic budget before increasing load. Begin with paired authenticated idle baselines with workers stopped, then a separate worker-only baseline, each using equal start/end intervals and matched scheduled activity. For each operation below, take at least three low-rate, serial observations when budget permits. Record cold and warm observations separately. Keep success, denial, reconnect, fallback and retry cases distinct; include failing attempts in the demand model. Verify attribution first, then run concurrency experiments. Where a metric cannot be isolated from other traffic, record its measured interval delta and attribution limit. Write `unavailable` for missing measurements.

Use a redacted record per operation with the full SHA, stage, run and request IDs, UTC interval, synthetic account and fixture aliases, request and job attempts, outcome, error category, HTTP status and retries. Add end-to-end and per-attempt latency, time to first useful Chat content, queue/lease wait and run time, provider/model and account alias, input/output/reasoning tokens where available, admission estimate versus reported use, embeddings requests/input tokens, Redis command delta and background baseline, PostgreSQL active and allocated connection peaks and pool wait/timeouts, worker CPU/RSS and R2 request/byte deltas. Track financially billed inference and imputed cost separately. Use dashboard-billed totals and actual applicable rates, with currency and collection date. If token use is estimated or account billing cannot be attributed, label the estimate and leave unknown cost unavailable. Record identity or reconnect evidence without payloads or signed URLs.

| Operation | Measure and attribute |
| --- | --- |
| Ordinary navigation | Login/session refresh separately, then Home, Library list, Timetable and governed Settings/Quiz pages. Record browser API count, cache warmth, response bytes, p50 and worst/peak latency per small sample, auth and database wait, Redis limiter use and errors. Verify the expected absence of inference or investigate unexpected calls. |
| Chat | One text turn, a grounded turn, vision, early title and controlled retry. Capture SSE start/first useful content/final state, provider attempts including internal title/fallback, tokens, embeddings and admission/settlement deltas. Keep single-turn and follow-up workloads separate. |
| Reader | Cold document open, authenticated range and cache reopen, text-selection Chat and snip/vision Chat as separate operations. Record range counts/bytes/status, R2 reads, auth checks, render time and Chat sub-operation attribution. |
| Quiz | Enqueue, objective generation, written question generation, submission and written grading separately. Correlate API job ID and worker lease with queued/running/terminal times. Capture batch retries, provider use and Redis/DB pressure. Include failed and replayed requests. |
| Ingestion | Verified upload, approval, main text or Office ingestion and picture burst as distinct stages. Record bytes, pages, chunks, embedding batches and retries, database and R2 operations, peak worker CPU/RSS, LibreOffice or picture time and terminal publication. |
| Artifacts | Generation, saved download, PPTX preview and reload as separate operations. Measure inference and R2 costs, bytes, parse subprocess duration, API latency and memory under isolated and controlled contention. |

Use existing request/run IDs, Render and Vercel deployment logs/metrics, process counters on the workstation, timestamped provider usage and error reports, and read-only SQL aggregation of relevant `ai_telemetry` and job rows. Application telemetry can be estimated and may omit worker or retry usage. Compare it with provider-reported tokens and account deltas, counting retries and auxiliary inference exactly once. Measure Upstash with start/end dashboard snapshots and billed command deltas. Subtract an independently measured idle/background baseline only when attribution is defensible, and retain both raw and adjusted values. Capture live pooler and PostgreSQL saturation separately with dashboard limits and redacted connection snapshots. Sample during operations as well as at the start/end. [Upstash metrics](https://upstash.com/docs/redis/howto/metrics-and-charts) · [Application telemetry schema](../supabase/migrations/20260906090005_ai_and_chat.sql) · [Stage 5 acceptance ledger](v1-stabilization-stage-5-2026-11-27.md#v1-acceptance-ledger)

**Concurrency ladder.** Exercise 1, 2, 4 and then 8 simultaneous authenticated navigation calls across synthetic identities. Include same-account and cross-account cases and mixed Reader ranges, and verify effective DB concurrency under cold and warm conditions. Start inference at one in flight, then try two only with measured headroom for the exact combined Groq/model and embedding minute budgets. Predict the next batch from observed tokens/commands and current dashboard headroom. Keep one heavy document running at a time, with the approved picture burst only when its job is due. Use the PPTX contention scenario as its own gate. Stop before the next rung for a tenant, role, receipt or storage invariant failure, quota/429s, rising pool wait or timeouts, growing backlog, a missed latency expectation, a loss of metric visibility, or any worker/Redis budget cutoff. Record the observed saturation point and replay isolated cases before attributing causation. Small synthetic samples establish behavior and a rough range, with no claim of production percentiles or a safe DAU limit.

**Projection method.** Define a representative workload from the pilot's expected learning journeys. For each operation, let `f_i` be operations per active student-day and `m_i` a measured resource vector per operation, inclusive of expected retries and background work triggered by that operation. Use low, typical and peak mixes and split by provider/eligible model. Faster bursts need a separate minute model. Let `U = sum(f_i * m_i)` for daily per-student demand, `B_day` for measured shared daily traffic, and `B_month` for shared monthly traffic including workers' idle schedule, reconciliation and other consumers. A constant-DAU 30-day scenario gives the following worksheet, with other active-day calendars recalculated.

| Daily active students | Daily demand | 30-day demand | Evidence status |
| ---: | --- | --- | --- |
| 10 | `B_day + 10 × U` | `B_month + 300 × U` | Await observed operation data and user mix |
| 25 | `B_day + 25 × U` | `B_month + 750 × U` | Await observed operation data and user mix |
| 50 | `B_day + 50 × U` | `B_month + 1,500 × U` | Await observed operation data and user mix |
| 100 | `B_day + 100 × U` | `B_month + 3,000 × U` | Await observed operation data and user mix |
| 500 | `B_day + 500 × U` | `B_month + 15,000 × U` | Await observed operation data and user mix |

Model peak-hour and rolling-minute arrival bursts from the measured operation mix and pilot schedule. Compare each provider's per-model input/total TPM as applicable, RPD/TPD, concurrency and combined account limits, preserving headroom and eligible fallback. Separately model Redis monthly commands against 500,000 with the 50,000 reserve, effective peak DB connections plus recovery/admin reserve, and worker service time against staffed worker minutes and queue SLA. Include HTTP egress, R2 usage and build/runtime allowance if they become limiting, and compare forecast inference spend to an independently approved ceiling. Use peak measured concurrency and queue delay for sizing, since connection peaks and latency do not scale linearly with total daily demand. Record the first binding limit for each scenario. Founder development usage is a baseline for concurrent traffic and risk review only.

## 9. Rollback and recovery

On a policy, quota, data or migration fault, stop test submissions and keep upload routes and staging ingress gated. Stop the identified staging workers gracefully and capture redacted job/outbox states, leases, deployment IDs, SQLSTATE and dashboard counters. Compare the actual SHA, schema, ledger and backend limits before retry. Keep production outside rollback.

- A Preview failure leaves the previous Production alias in place. Restrict the affected Preview and restore only its approved branch settings or replace it with a corrected Preview at a new reviewed SHA. Check the pinned origin and reconcile exact Auth and CORS entries before use.
- A Render application failure after migration requires a reviewed schema-compatible build. Older storage builds can issue unconditional PUTs and use weaker artifact rules. Keep those paths gated if a legacy build is needed for investigation. Prefer a reviewed forward application correction with a verified SHA. Review dashboard rollback triggers before use. [Render rollback](https://render.com/docs/rollbacks)
- For a migration failure, inspect which transactions committed, if any, and retain the backup and restore evidence. Treat reversal of timetable uniqueness as a schema change requiring review after new term rows exist. For committed data changes consider a reviewed forward migration or the designated encrypted restore plan after assessing post-backup writes. Never restore or apply SQL to a shared or production target.
- For interrupted workers, use durable job state, leases and the controlled restart procedure. Compare actual job completion and scheduled Redis consumption before a new window. Preserve historical and unowned storage objects during recovery.
- Record recovered status, remaining gates and owner sign-off. Recheck the original Production SHA/alias and staging automation before closing the window.

## Operator handoff and remaining approvals

| Dashboard or approval owner | Blocks execution until |
| --- | --- |
| Repository and Render owners | Approve the exact published SHA, staging-only deployment triggers, maintenance/write gate, commit selection, effective staging settings and dated rollback IDs. Arrange staging cold-start observation without scheduled warm-up. |
| Vercel owner | Confirm Hobby eligibility or an already entitled route, build-error diagnosis, exact branch Preview origin and protection, Preview values and preservation of the current alias. |
| Supabase owner and restore operator | Attest the active project's isolation from the current alias and other production use, expose read-only ledger and effective pooler limits, run an encrypted logical backup and prove restore, approve the pending version set and decide test inbox vs external-recipient SMTP. An owned sender must be verified before enabling broad email acceptance. |
| Redis and application owners | Verify exclusive resource identity, current metrics/reset, approved disposition of Redis, Quiz, outbox and cleanup work, and the first supervised worker and provider budgets. |
| Cloudflare owner | Privately match actual runtime credentials to the scoped private bucket, approve the exact Preview CORS origin and conditional-write witness, and preserve the 65 legacy objects. |
| AI account owners | Verify eligible runtime models, limits, exceptions, reset and allowable synthetic volume. Keep OpenRouter excluded until qualified. |
| Test, academic and device owners | Provide controlled synthetic accounts, fixtures and a Windows operator. Assign separate physical-device and academic reviews. |

**Agent/operator tasks after separate execution approval.** Verify refs and CI, perform read-only redacted ledger and backlog comparison, execute the approved backup/dry run from verified staging, coordinate paired rollout and check health under the runbook, drive synthetic requests, run time-boxed Windows workers and compile measurements. Dashboard owners control the scope, credentials and setting changes. No dashboard write, Git push, database migration, worker startup, inference purchase or hosted acceptance occurred in this preparation assignment.

The preparation checkpoint contains the current runbook, historical-report notices and the two previously prepared utilities. Previous evidence includes the complete local storage regression suite, disposable PostgreSQL/Redis checks, a loopback S3 protocol fixture, targeted browser checks and idle Windows shutdown of both worker commands. These support preparation while the hosted execution gates above remain open. [Storage verification](storage-security-remediation-stage-6b-2026-11-28.md#verification-and-release-gates) · [Worker preflight](../tooling/staging-worker-preflight.py) · [Synthetic fixture builder](../tooling/build-staging-fixture.py)
