# Branch consolidation — 21 November 2026

The user authorized committing all current application work, consolidating the
remaining branches into main, and pushing the result to GitHub.

## Included history

- `feature/settings-storage-privacy` includes `fix/reader-loading-ux` and the
  committed reader/chat/settings work after local main at `a60817f`.
- `integrate/all-branches-20261104` is already an ancestor of main. No historical
  Library experiment or reverted design is restored.
- `91948f3` records all 135 previously changed/new files, including the current
  chat reliability work, rich study outputs, tests, documentation and dependency
  locks. Python lock metadata was synchronized for the two direct dependencies.
- There is one worktree. No branch deletion or history rewrite is needed.

## Verification and integration

Publish through `verify/consolidate-20261121`, require the existing GitHub CI
pipeline, then advance main by fast-forward to the verified commit. Check branch
ancestry and remote main after the normal push. Preserve the source branches.

Fresh local baseline checks: six workspace typechecks passed, 140 web helper
tests passed, and 1,271 API tests passed with 103 service-dependent skips and two
existing framework deprecation warnings. GitHub also passed lint/typecheck,
backend tests, secret scanning and the web build on the initial commit.

The initial container check failed at packaged reranker loading. The Docker image
ships a read-only model directory, but the new cache code attempted to create a
lock before checking whether its model was already complete. Completed caches
now require no write access; incomplete caches retain locking and atomic
publication. All 15 cache tests passed, including a simulated read-only cache
with both locking and downloading forbidden. The existing non-root container
smoke remains the real deployment verification gate; it is not bypassed.

The next container run exposed a second layout boundary: a module-level default
assumed five filesystem ancestors and raised `IndexError` under `/app/app/engines`.
Default cache discovery now finds an actual workspace marker or uses the OS
temporary directory, without changing the explicit container cache setting.
Regression coverage includes the shallow installation and local workspace paths.

The disposable auth browser job also failed on successive runs. Its existing
list-only reporter exposed only an exit code through public check annotations.
CI browser commands now add Playwright's GitHub reporter alongside list output,
so failed assertions can be diagnosed without credential extraction or weakening
the tests. Local runner behavior is unchanged.

The annotations identified a stale auth-shell assertion for the removed
`Remove Document action` button. The approved composer uses an inline tool
prefix removed by Backspace. The journey now verifies that prefix, absence of
the old button, Backspace removal and retained input focus. Product behavior is
unchanged; the real signup/onboarding/security portions remain intact.

The updated assertion then exposed an actual focus regression: selecting a
welcome tool focused the old textarea before React committed the prefix wrapper.
The tool now focuses the replacement input in the next animation frame, scoped
to its welcome surface. Both the full auth journey and the existing chat welcome
regression assert focus and Backspace removal without sending an inference.
The focused local Chrome case passed (27.3 seconds), and scoped ESLint passed.

The full combined browser gate then identified nine failing cases. Composer-time
uploads now legitimately create sessions and upload snips before Send; the
affected assertions instead enforce no inference before Send and no new posts
or retained private drafts across an account change. A persisted Retry check now
waits for its actual second inference request rather than finding old answer
text. Failover fixtures preserve the approved public task heading instead of
requiring the removed "Trying again" heading.

A failed direct snip upload also duplicated its notice: the reader reported the
failure globally while retaining an attachment with its own error and Retry.
The retained attachment now owns upload failure feedback. A composer error is
reserved for failure to retain the file. Recovery cases explicitly retry the
upload and wait for it to become sendable; they do not bypass an incomplete
attachment. All 10 targeted Chrome browser cases passed in 5.8 minutes, including
desktop/mobile recovery, upload-before-Send, snip retry and account switching.
The final exact-commit GitHub pipeline remains required before main advances.

On 26 November the interrupted consolidation resumed on the same branch and
commit, with only these five expected corrective files modified. Saved test
results were checked before committing the remaining correction; no source
branch or uncommitted work was discarded.

The final reader browser slice still asserted that slow-response copy replaces
the thinking heading. Both desktop/mobile tests now check the approved separate
wait hint while confirming that the heading remains intact, with one thinking
animation and no error/retry banner. No product copy or timeout was changed.

Hosted worker, provider availability, native-device and student release gates
remain open. Repository consolidation does not certify these integrations.

## Engineering gallery handoff

No Notion connector is available in this session. Pending concise updates:

- Session / Change Log: consolidate committed chat/reader/settings history;
  synchronize dependency locks; correct immutable model-cache loading. Area:
  Repository / API / Web. Verified only for the completed checks above and the
  final GitHub checks reported in the user handoff.
- Decision Log: preserve branch ancestry with a verified fast-forward; read
  packaged models without creating locks, while keeping locks for preparation.
  Alternatives: unnecessary merge commits, runtime-writable packaged models,
  or bypassing the failing container check.
- Product Roadmap: consolidation verification; existing hosted release gates stay
  open. Knowledge Base needs no change for this integration/corrective fix.
