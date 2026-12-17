# Renovate migration prerequisites — 17 December 2026

This bounded maintenance increment implements the Riopa portion of
[repository-standards #2](https://github.com/edithatogo/repository-standards/issues/2).
Its source base is `94341ffb505d78151026ba8ae6c693d294d14971`.
The security track remains `validating` at M2; its separate release, signing,
repeated-operation and recovery gates remain open.

## Provider and dependency observations

The bot-authored [dashboard #751](https://github.com/edithatogo/riopa-infrastructure/issues/751)
was inspected on 17 December 2026 (Australia/Brisbane). Its provider timestamp
was `2026-12-16T21:42:04Z`. There were no reported configuration or lookup errors.
It detects four managers: `cargo`, `git-submodules`, `github-actions` and `pep621`.
The 16 listed manifest paths include all 12 live workflows, the Cargo manifest,
the root Python manifest and submodules, plus a historical workflow snapshot.
File inclusion alone does not prove that every dependency within it is updated.

Actual Renovate updates preceded this increment: Rust updates
[#783](https://github.com/edithatogo/riopa-infrastructure/pull/783) and
[#811](https://github.com/edithatogo/riopa-infrastructure/pull/811), Python lock
updates [#792](https://github.com/edithatogo/riopa-infrastructure/pull/792),
[#793](https://github.com/edithatogo/riopa-infrastructure/pull/793),
[#794](https://github.com/edithatogo/riopa-infrastructure/pull/794) and
[#810](https://github.com/edithatogo/riopa-infrastructure/pull/810), and submodule
update [#804](https://github.com/edithatogo/riopa-infrastructure/pull/804).
The inherited preset remains `github>edithatogo/renovate-config`.

Dependabot [#813](https://github.com/edithatogo/riopa-infrastructure/pull/813)
was independently reviewed and merged at the recorded base after all six native
checks passed on `f83b473c1671bae26d665b49b01896832cfdb06d`. Its only changes
upgrade the two CodeQL action references to the immutable 4.39.6 commit.
The subsequent provider dashboard already observes those references.

## Repairs before retirement

Pending Renovate [#770](https://github.com/edithatogo/riopa-infrastructure/pull/770)
proposes Python 3.15 despite this repository's Python 3.14 contract and modifies
a digest-bound historical release snapshot. Neither change is suitable for
automatic receipt. The runtime package rule constrains `requires-python` to `>=3.14,<3.15`.
A single negative `includePaths` pattern excludes
`conductor/release-evidence/artifacts/` before extraction while preserving the
preset's inherited ignore paths and leaving live workflow updates enabled.
A normal disabled package rule is insufficient: forced vulnerability updates
can override it. The extraction boundary applies before that security-update
processing; security alerts remain enabled for the live dependency surface. The dashboard object introduced by native config
migration [#802](https://github.com/edithatogo/riopa-infrastructure/pull/802)
is retained.

Routine lockfile maintenance is enabled with automatic merging disabled.
The existing security updates demonstrate real Python lockfile operation;
the new routine maintenance lane still needs its own successful hosted receipt.
Any resulting dependency change must pass the unchanged native quality and test
gates before receipt.

The bare-SHA privacy composite action is intentionally outside automatic
Renovate version tracking. The qualified source pin is
`985503bc8eae58e7d6ef36a6e5427d0077e0193c`. The
[central maintenance policy](https://github.com/edithatogo/repository-standards/blob/f5ddb9438ee5fcd2583fb256549cc3a477a1d3af/docs/privacy-secrets-standard.md)
requires behavioral tests, hash-lock review, a canary and an explicit consumer-pin
update. No moving branch or fabricated version comment is added to that action.
This is a centrally owned qualification boundary, not proof of complete
automatic dependency coverage.

## Acceptance and remaining work

- [ ] Validate the current configuration and its path/runtime behavior.
- [ ] Pass the repository's required native checks at the exact candidate.
- [ ] Receive the prerequisite rules and observe a subsequent hosted run.
- [ ] Verify the old Dependabot manager surfaces and explicit managed-pin boundary.
- [ ] Remove Dependabot only after replacement coverage is qualified.
- [ ] Verify default-branch configuration and dispose any remaining bot PRs individually.

Dependabot remains configured while those retirement gates are unresolved.
The account's actual free entitlement and Renovate installation scope stay with
repository-standards #2. This record does not establish those account settings or
promote the security track. A reviewed revert of this increment restores its
configuration; historical evidence and previously received dependency updates
remain intact.

## Routine Python lock qualification follow-up

The new manual routine-lock lane produced [PR #816](https://github.com/edithatogo/riopa-infrastructure/pull/816).
Its initial candidate `6e456d389ce8bb1852f3282e7783a2c5daaab3d5` resolved newer
versions within the existing manifest ranges. Hosted Python 3.14 qualification
reported 2,014 passes, one skip and 90.70% branch-aware coverage, but the job
failed its subsequent WP-007 byte-reproducibility check. Quality qualification
also failed when Ruff 0.17.7 required different formatting of the Python example
in `docs/tasman-verified-query-examples-20260831.md`.

The preserved WP-007 Parquet footer identifies `parquet-cpp-arrow version 23.0.1`.
The candidate lock selected PyArrow 26.0.1. The spatial dependencies now pin the
already qualified writer at 23.0.1 and CRS serializer at pyproj 3.7.2 so routine
lock refresh cannot silently replace the byte-producing implementation. A
focused replay with the newer spatial dependencies and only PyArrow retained
still failed: the data rows were equal, but pyproj 3.8.0 added `remarks` and
`type` to the embedded base-CRS metadata. That altered both GeoParquet metadata
and its file hash. Renovate can still propose direct pin updates; they require
separate qualification of the new evidence profile before reception. The
immutable evidence, expected hashes and existing reproducibility gate are
retained.

The documentation example is formatted by the exact newly resolved Ruff 0.17.7;
its Python syntax tree is identical before and after. All 776 current files pass
the same formatter check, Ruff lint passes and the tracked-secret scan passes.
The dependency lock retains the exact qualified PyArrow 23.0.1 and pyproj 3.7.2
package entries from received source, including their artifact hashes; other
non-project package records are unchanged. The workflow's uv 0.11.16 checks
the complete 127-package lock offline, retaining Python 3.14. The initial
unrestricted online resolver attempt exited 137 and is not recorded as a
completed regeneration. A focused runtime replay with DuckDB 2.0.1, NumPy
2.5.5 and Shapely 2.2.0 plus the retained PyArrow 23.0.1 and pyproj 3.7.2 passes
the unchanged WP-007 byte/semantic verifier. All 13 existing spatial and WCC
evidence tests pass in that focused runtime. Other packages in this local
focused environment retain the prior qualified versions; full lock qualification
remains with the fresh hosted jobs.
This is a repair candidate until fresh exact-head native quality,
reproducibility, coverage, privacy and dependency checks pass. No updater
retirement or security-track promotion is implied.

## Locked typing qualification follow-up

The preserved-history refresh `26f68aaca9e1efc839826d04f30138aaec500805`
passed its hosted Python 3.14 tests and deterministic reproduction steps, but
[native quality](https://github.com/edithatogo/riopa-infrastructure/actions/runs/49940333659/job/153926411663)
failed two typing checks. MyPy 2.5.0 with types-PyYAML 6.0.12.20261216 no longer
needs the resolver-registration suppression. DuckDB 2.0.1 also annotates the
Arrow reader as optional, so iterating it without checking for `None` fails
strict typing. A fresh Python 3.14.11 environment installed from the complete
frozen lock reproduced exactly those two errors and passed the 30 existing LINZ
and YAML tests before source edits.

The repair removes only the obsolete suppression and raises `LinzStateError`
when a query returns no Arrow reader. It preserves the query, row ordering,
canonical encoding, digest calculation and normal connection cleanup. The new
failure-injection test exercises the public digest function against a synthetic
database, requires the controlled error and verifies that the connection closes.
It first failed with the original `NoneType` iteration error; after the repair,
all 31 LINZ/YAML tests and strict MyPy across 62 source files pass. Focused Ruff
lint and formatting also pass with the locked Ruff 0.17.7.

There is no accepted data, schema or serialization-format change and no data
migration. The PyArrow 23.0.1 and pyproj 3.7.2 pins, dependency lock, immutable
evidence, expected hashes and all CI thresholds remain unchanged. These focused
receipts do not substitute for whole-candidate quality, branch-aware coverage,
reproducibility and the fresh native gates recorded on PR #816. Dependabot and
the security track's remaining R.19 and programme gates are retained.

## Ordered retirement follow-up

PR #816 was received at `02743d84d9a0db39541cc43d86f3e5ab45c6765d` after all
six native contexts passed on `8c3fa898e6e11ffe3301effa7b5d84aafa7e0a76`.
Its 2,015 Python tests, 90.70% branch-aware coverage, unchanged WP-007 byte and
semantic reproduction, six Rust tests and packaging/SBOM checks establish real
operation of the routine Python lock lane. The receiving tree is identical to
the reviewed candidate. The [receiving receipt](https://api.github.com/repos/edithatogo/repository-standards/git/blobs/0633b161ecf64931286a790ae7acbe2193e9c8a5)
retains the earlier failed local run and the later exact-head native successes.

The subsequent hosted dashboard #751, updated `2026-12-17T01:45:52Z`, reports no
configuration or lookup warning blocks. It detects all 25 current Python
requirement occurrences plus the Python 3.14 range, including the retained
PyArrow 23.0.1 and pyproj 3.7.2 pins. It also detects all 50 automatic immutable
action references across the 12 live workflows. The centrally managed privacy
action described above remains the explicit manual qualification exception.
Cargo and submodule detection provide additional coverage. The frozen historical
release-evidence exclusion and all current update-review controls are unchanged.

The fresh complete open-PR inventory contains no Dependabot PR. The earlier
captured inventory also has none after the individually qualified receipt of
PR #813 at `94341ffb505d78151026ba8ae6c693d294d14971`. No PR is bulk-closed or
discarded by this change. Open Renovate proposals #770, #778 and #812 retain
their independent dependency/native qualification requirements, including the
existing serializer and reproducibility boundaries.

This follow-up removes only the old weekly GitHub Actions and pip updater
configuration, after replacement coverage and actual lock operation are proved.
Fresh native acceptance and receiving-tree verification still apply to this
retirement candidate. It does not change security-alert settings, the privacy
action, dependency pins, scientific evidence or any programme/release gate.
The account-wide issue and the security track remain separate from this bounded
updater retirement.
