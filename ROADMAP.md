# Roadmap — artoo-mermaid

## Outcome 1 — Lock the reference-library contract

- Add package-level checks for the asset, notice, version, entry point, and
  recorded hash.
- Exercise install, `artoo lib add`, drift detection, and offline rendering in
  one integration test with Artoo.

*Graduation:* a clean environment can vendor the package into an artifact and
verify it offline. *Kill:* if Artoo's library interface cannot support this
without special cases, fix the interface before expanding this package.

## Outcome 2 — Make upstream refreshes routine and auditable

- Document and automate the upstream download, checksum, license review, build,
  and trusted-publishing sequence.
- Test a version bump against representative existing artifacts before release.

*Graduation:* a Mermaid release can be packaged and verified from a clean
checkout with a reviewable provenance diff. *Kill:* never publish a refresh
whose upstream bytes or license cannot be independently verified.

## Outcome 3 — Stay deliberately small

- Feed only reusable library-contract lessons back into Artoo documentation.
- Resist features that are not required to carry Mermaid safely offline.

*Graduation:* maintenance remains a bounded upstream-refresh task. *Kill:* if
the package starts accumulating rendering policy, move that policy to an Artoo
generator or a separate integration.

## Keeping this file honest

Remove completed release work after it is recorded in package history. Revisit
the roadmap only when the Artoo library contract or Mermaid packaging changes.
