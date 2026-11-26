# Dependency security remediation

On 26 November 2026, the repository reported 366 open Dependabot alerts and one
separate secret-scanning alert. The same advisory can appear in multiple GitHub
manifests. The local audits below count findings in their own advisory feeds.

| Check                                    |                                Before |                        After |
| ---------------------------------------- | ------------------------------------: | ---------------------------: |
| pnpm workspace audit                     | 154, including 5 critical and 62 high |                            0 |
| uv/OSV Linux Python 3.12 production lock |                 116 across 5 packages | 0 across 97 audited packages |

Next.js and its ESLint preset move to 16.4.6. Sentry stays on its patched 10.x
line. Electron moves from 33 to a patched 42.x release. The patch also upgrades
affected web tooling and math rendering packages. Expo 52 keeps its current SDK
while targeted overrides replace vulnerable tooling dependencies. Two small
patches adapt Metro's `image-size` import and React Navigation's `query-string`
dependency to the patched package exports. Revisit these patches and overrides
when upgrading Expo, Metro or React Navigation.

The Python lock upgrades Pillow, aiohttp, certifi, filelock and pyasn1. Docker
installs the hashed `requirements.txt` export from that lock. CI compares the
export with the checked-in file, audits the pnpm workspace at moderate severity
or higher, and audits the API's Linux Python 3.12 production lock with OSV. The
existing secret scans remain in the same CI job. Their historical fixture and
documentation exclusions still need review against the actual alert.

The unauthenticated GitHub alerts API returned HTTP 401. The alert still needs
its type, validity and location confirmed through an authorized view. For a real
active or unconfirmed credential, revoke or rotate it at the provider and update
the affected services before closing the alert. Keep credential values private.
Verify the installed versions in the deployed web/API images and recheck GitHub
after its dependency graph refreshes.

## Engineering gallery handoff

- Session / Change Log, 26 November 2026. Area: API, Web, Mobile, Desktop, CI.
  Files: workspace manifests, locks, two Expo dependency patches, and CI.
  Verification: before/after dependency audits and Docker pin export comparison.
- Decision Log. Use patched supported package lines and narrow compatibility
  patches to keep native SDK migration separate. Alternatives considered were
  ignoring alerts and replacing the entire mobile SDK alongside the security fix.
- Product Roadmap. Dependency remediation is ready for CI and release verification.
  Secret investigation remains open. No Notion connector was available.
