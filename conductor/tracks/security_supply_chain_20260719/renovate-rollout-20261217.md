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
