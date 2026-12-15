# Code behind each sealed forecast

Each `forecasts/<date>/manifest.json` records `code_commit`, the commit that produced it, and its
OpenTimestamps proof covers the manifest file itself (so the proofs are unaffected by anything below).

On 2026-12-15 the main branch history was rewritten to edit commit messages only (no file changed).
The original commits named in the first two manifests are kept unchanged on the branch
`ledger-code-2026-12`, so `git checkout <code_commit>` still works after fetching that branch.
Each rewritten commit has exactly the same tree (identical code) as its original:

| forecast | code_commit in manifest (original) | same code on main | tree |
|---|---|---|---|
| 2026-12-14 | 5692739f9370932fe7d1d2e2163e3ccd9743ae0a | bb9a681f30bfdaba89dc3b5437b91a8e9219fb17 | da676e6a5a534814ee8e7e1b462bd86713e7199c |
| 2026-12-15 | 6a9f4b5d70873a827b77dc19b4733c801896d449 | cf2f8f9241bc21380e91f4276c521505b0ad1f42 | 307e2f0ef7d393bb666bca3087356fb86c77832e |

Verify: `git fetch origin ledger-code-2026-12 && git rev-parse <original>^{tree} <rewritten>^{tree}` prints the same tree twice.
Forecasts from 2026-12-21 on record commits on main directly.
