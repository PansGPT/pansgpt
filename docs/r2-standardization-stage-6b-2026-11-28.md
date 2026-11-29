# Stage 6B canonical R2 storage

## Storage contract

Use `pansgpt-staging` for staging and `pansgpt-production` for production. In each bucket, keys use stable UUIDs and extensions derived from validated file types.

```text
{university_id}/shared/documents/{document_id}/original.{ext}
{university_id}/shared/documents/{document_id}/converted.pdf
{university_id}/private/{user_id}/chat/{session_id}/{attachment_id}.{ext}
{university_id}/private/{user_id}/artifacts/{artifact_id}.{ext}
```

The shared document key survives course code edits. Office conversion writes a converted PDF only when needed. PDF uploads use their original object. Attachment extensions reflect the validated or normalized MIME type, including Reader snips and normalized JPEGs. Artifacts retain one object per artifact ID and can appear in multiple conversations. The names `platform/`, `tmp/` and the user's private `notes/` space are reserved. A root UUID cannot collide with these names. The current university requirement for writes and existing institute transfer boundary still apply.

PostgreSQL still determines ownership, visibility, source access and lifecycle. All file endpoints keep the Storage Security Remediation rules. Both historical artifact shapes and legacy session attachment keys are supported. An old saved artifact or document API URL resolves through an applied manifest alias and then through the same authorization query. Restored conversations can access a retained file when ownership and source permission still hold. Deleting one reference cannot remove an artifact while another saved reference exists.

The picture worker reads the saved document PDF and re-extracts image pixels for captioning. `document_images` and the resulting retrieval records are stored in PostgreSQL. There are no standalone picture objects to migrate. The library thumbnail route renders a PNG from the authorized original or converted PDF into a temporary local file, then returns the response bytes. Browser thumbnail caching adds no R2 writer. PPTX previews also read the existing artifact and return rendered preview data. [Picture extraction](../apps/api/app/engines/ingestion.py) · [Thumbnails](../apps/api/app/engines/thumbnail.py) · [Presentation previews](../apps/api/app/engines/presentations.py)

## Bucket routing and founder setup

Preserve the configured legacy bucket and legacy credentials. For each environment, the API and both workers use those credentials for legacy keys and a separate explicit binding for canonical keys. Hosted canonical operations fail if the new bucket has not been explicitly configured. Local development can use one disposable bucket for both layouts. The runtime checks the configured buckets independently. No automatic fallback probes the other bucket for a missing key.

1. In Cloudflare → R2 Object Storage → Create bucket, enter `pansgpt-staging`. Select **Standard**. Choose Western Europe as a best-effort location hint for the Frankfurt API, subject to approved data jurisdiction and account configuration. A location hint alone provides no residency guarantee. Leave the public development URL disabled and custom domains empty. [Cloudflare location hints and jurisdiction](https://developers.cloudflare.com/r2/reference/data-location/)
2. In Manage R2 API Tokens, create an Object Read & Write credential limited to the new staging bucket. Preserve the current staging-legacy credential. Give the staging API and approved operator/worker setups the approved endpoint plus `CLOUDFLARE_R2_CANONICAL_BUCKET=pansgpt-staging`, `CLOUDFLARE_R2_CANONICAL_ACCESS_KEY_ID` and `CLOUDFLARE_R2_CANONICAL_SECRET_ACCESS_KEY`. Compare resource identity and scope privately. A later production window uses `pansgpt-production`, separate credentials and its own approvals. [R2 API tokens](https://developers.cloudflare.com/r2/api/tokens/)
3. On the new bucket, open Settings → CORS Policy. Use the exact authorized staging Preview origin selected in the runbook. Keep origins exact and leave the bucket private. The API serves authenticated Reader ranges and exposes the appropriate response headers. Direct browser PUT includes `Content-Type` and `If-None-Match`. Direct signed GET needs no extra request or exposed response headers. The same origin must be reflected in API CORS and applicable Auth redirects. [R2 CORS](https://developers.cloudflare.com/r2/buckets/cors/)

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

Keep lifecycle expiration disabled for these prefixes. Outstanding uploads, retries, trash, shared files and migration recovery require database decisions. Any future `tmp/` expiration policy needs documented maximum leases, retry/recovery horizons and a reconciler proving that an expiring object has no live or recoverable reference.

Use one approved R2 endpoint compatible with both staging buckets and two distinct bucket-scoped credentials. The migration-only operator uses **Object Read only** on `pansgpt-library-staging` through `CLOUDFLARE_R2_ACCESS_KEY_ID` and `CLOUDFLARE_R2_SECRET_ACCESS_KEY`, and **Object Read & Write** on `pansgpt-staging` through the two `CLOUDFLARE_R2_CANONICAL_*` credential variables. Store the operator's credentials separately from the runtime credentials. Staging runtime reads keep the legacy bucket binding. An approved worker that executes exact-key cleanup needs legacy **Object Read & Write** on that bucket only. The canonical runtime credential needs canonical bucket access for writes and cleanup. Confirm each credential's bucket scope in Cloudflare and independently check the two S3 clients during the approved window. Record the bucket and outcome without access keys or signed URLs. [Cloudflare R2 token permissions](https://developers.cloudflare.com/r2/api/tokens/) · [Runtime client selection](../apps/api/app/engines/storage.py) · [Copier](../apps/api/app/engines/storage_migration.py)

## Controlled migration

The source is `pansgpt-library-staging` and the target is `pansgpt-staging`. The earlier inventory reported 86 objects and about 31.95 MB, including 18 referred to by saved records, three cleanup entries and 65 historical artifacts with unresolved individual ownership. Treat this as a snapshot. Before the window, reconcile the live counts and add only verified objects to the migration manifest. Leave the 65 historical objects and references of uncertain provenance out of the manifest. Require explicit disposition of cleanup and work already in Redis or PostgreSQL.

1. Pause staging writers, ingestion, consumers and retention that might touch the cohort. Wait out the last legacy PUT's 900-second lifetime and in-flight uploads. Secure and restore-test the logical backup, preserve the original bucket, and compare effective runtime credentials, ledger and scopes. Apply the two earlier pending migrations first when the fresh ledger confirms them, then apply `20261128180000_canonical_r2_storage.sql`. This creates an RLS-protected manifest and a database-owner-only reference rebind procedure. It changes no existing object references on its own.
2. Populate `public.r2_storage_moves` with explicitly reviewed `planned` rows. For each record, record `source_bucket, source_key, destination_bucket, destination_key, kind, university_id, record_id, owner_id, session_id, byte_size`. Derive document keys from `documents.id` and campus, attachment keys from the saved attachment, owner, session and MIME, and artifact keys from the original identifying UUID, saved owner and historical campus. Keep one row per physical object, even for multiple saved artifact references. Compare all live and trashed references and pending jobs. Require an exact trusted object identity, valid original or converted metadata, consistent provenance, no cleanup match and a unique destination. Hold any exception outside the batch. Store the manifest and its rollback snapshot under database access controls.
3. From the checked-out candidate, use the restricted staging operator environment approved in the runbook. Verify the staged targets and distinct credentials before each command. The database owner performs the operations from the staged shell. The CLI returns only counts or error class. Execute these commands only in the separately approved window.

```powershell
# From the verified operator directory, with the approved .env and candidate PYTHONPATH.
& $Python -m app.engines.storage_migration copy --confirm-staging-window
```

The copier reads an exact source version using HEAD and conditional GET, hashes the bytes with SHA-256, performs a create-only PUT and independently hashes the destination version. Same-size different bytes stop the run. A matching destination can be resumed if a response or database commit was lost. The copier records observed size (pre-checked against the manifest), digest, both ETags and verification time. No ETag is treated as a content hash. Copying is serial with a 50 MiB per-object limit. Review larger objects separately. Recheck the batch during the freeze, including accepted copy and replay behavior against real Cloudflare. The tool uses the documented R2 conditional GET/PUT features with separate tokens. It does not depend on an AWS CopyObject destination condition. [R2 S3 compatibility](https://developers.cloudflare.com/r2/api/s3/api/) · [R2 atomic conditions](https://developers.cloudflare.com/r2/api/s3/conditional-operations/)

4. Check that all reviewed rows are verified and that active jobs and leases are drained. Confirm no Redis payload can import or write stale references. Keep staging traffic closed while rebinding references. The database function updates document originals and converted PDFs, attachment references, saved artifact references and download routes, and durable job references in one transaction. It preserves artifact source and ownership metadata and rejects missing, conflicting or unhandled references. Historical API aliases become active only after the rebind.

```powershell
& $Python -m app.engines.storage_migration rebind --confirm-staging-window
```

5. Recheck row counts, object digests, source retention and applied status. Promote the verified API and web pair with the explicit two-bucket bindings before reopening acceptance access. Keep the original bucket and applied-source retention hold through the rollback window. Verify both bucket credentials, private policy, Preview preflight and actual conditional replay, campus and lecturer/reviewer scope, anonymous and private cross-user denial, PDF range requests, historical links, artifact recovery, and cleanup of approved synthetic objects.
6. During the original write freeze, rollback only after confirming the preserved original bytes and exact manifest/source receipts. The two bucket-scoped clients can verify the legacy originals and canonical copies. Use `rollback --confirm-staging-window` with the same module and staged credentials. The command reverses database references and aliases atomically and retains both physical copies. Keep the compatible API, frontend and both bucket bindings available. Once canonical writes resume, require a reviewed reverse mapping for newly created objects and changed versions or fix forward. Reverting a bucket environment variable after writes can strand records.
7. Close the rollback window with a reviewed retention and erasure reconciliation. Applied source copies remain protected from automatic cleanup during the hold. Inventory the source and target again and resolve attribution before any separate retention action. No sweeping of unreferenced objects or deletion of unowned historical objects belongs to this cutover.

## Allowance and verification

At the previous inventory size the extra verified copies are bounded by about 32 MB before test activity and retries. If all 18 known references qualify, an initial successful copy takes roughly 18 Class A PUTs and 72 Class B HEAD/GET operations, plus listings, rechecks and any replay. Standard's account-wide allowances are 10 GB-month, one million Class A and ten million Class B monthly. Standard overages are $0.015 per GB-month, $4.50 per million Class A and $0.36 per million Class B with Cloudflare rounding. Confirm actual account headroom and billing policy before execution. [R2 Standard pricing](https://developers.cloudflare.com/r2/pricing/)

Hosted bucket creation, configuration, copy verification and cutover require a separate approved window. The [execution runbook](staging-preparation-stage-6b-2026-11-28.md) keeps the capacity measurement plan and existing acceptance gates.

Local verification passed 1,325 offline API tests, with 118 skipped. Seven focused checks used disposable PostgreSQL and Redis and a synthetic loopback S3 endpoint. They covered transaction rollback on a manifest conflict, idempotent rebind and reversal, historical link resolution, shared artifact references, course-code edits and exact-key account erasure. Copy fixture tests independently exercised lost PUT replies, same-size collisions, and SHA-256 verification. Cloudflare bucket credentials, real copy behavior, CORS and the actual staging cutover remain unverified.

The initial web run left three missing-module failures and could not start typecheck or lint. See the [final verification record](final-predeployment-verification-2026-11-29.md) for the frozen-lockfile reinstall and subsequent local results.
