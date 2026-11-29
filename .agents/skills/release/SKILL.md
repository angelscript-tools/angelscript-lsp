---
name: release
description: Prepare a release changelog, synchronize client/CHANGELOG.md, verify release notes extraction, and follow tag-driven CI publishing.
---

# Release

Run commands from the repository root (`angelscript-lsp/`).

1. **Update version and changelog**:
   - Add a `## [<version>] - YYYY-MM-DD` section to `CHANGELOG.md` following Keep a Changelog, including a `**Full Changelog**` comparison link.
   - Update `"version"` in `client/package.json` (`server/CMakeLists.txt` reads the version from a `v*` tag on `HEAD`, falls back to any exact tag on `HEAD`, and then to `client/package.json`).
2. **Synchronize `client/CHANGELOG.md`**:
   - `python server/scripts/sync-changelogs.py`
   - Expect `client/CHANGELOG.md successfully synchronized with CHANGELOG.md`.
3. **Verify release notes extraction**:
   - `python server/scripts/extract-release-notes.py --tag v<version>`
   - Confirm it prints the exact section for `v<version>` with its `**Full Changelog**` link (matching `.github/workflows/ci.yml` `publish-release`).
4. **Run pre-release checks**:
   - `python server/scripts/check-quality.py`
   - Run the Release build, CTest suite, and client `npm run pretest`.
5. **Tag and publish**:
   - Only the user commits, creates the `v<version>` tag, and pushes; CI builds the binaries, packages `angelscript.vsix`, generates `SHA256SUMS`, and publishes the GitHub Release, and publishes to Open VSX only when the `OVSX_PAT` secret is set (otherwise that step is skipped).
   - To backfill historical GitHub release bodies from `CHANGELOG.md`, preview first with `python server/scripts/sync-github-releases.py --dry-run`.

## Rules
- Never publish blank release notes or commit personal emails, usernames, or machine paths (§11.2–11.3).
- Keep temporary artifacts out of the repository root (§11.4).
