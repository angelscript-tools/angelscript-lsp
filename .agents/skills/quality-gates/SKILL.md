---
name: quality-gates
description: Run the AngelLSP static quality, formatting, AST, ledger, and pin gates in order before committing.
---

# Quality Gates

Run all commands from the repository root (`angelscript-lsp/`).

The closing sequence of `AGENTS.md` §12.3 runs in this order: Release build and suite (the `build-and-test` skill), format, rebuild, quality gate, closing audits, differential corpus, ledger entry, and a final read of `git diff`.

0. **Release build and full suite** with zero warnings (steps 1–2 of the `build-and-test` skill).
1. **Format C++ code** (when C++ sources or headers changed):
   - `python server/scripts/format-code.py`
   - Verify with `python server/scripts/format-code.py --check` (expects exit `0`).
   - Rebuild in Release afterwards (`cmake --build server/build --config Release`): formatting must not break the build (§9.5).
2. **Run the unified quality gate**:
   - `python server/scripts/check-quality.py`
   - Runs in order:
     - `check-layer-includes.py` (§1 layer matrix and protocol isolation)
     - `check-clean-signatures.py` (§3 and PROHIBITION 9)
     - `verify_pass2_invariants.py --strict-string-view` (Rule 4.10)
     - `check-diagnostic-codes.py` (diagnostic code registry)
     - `check-client-l10n.py` (§10 English/Spanish bundle parity)
     - `sync-readme-settings.py --check` (manifest vs `docs/CONFIGURATION*.md`)
     - `check-grammar-names.py` (Rule 4.8)
     - `check-grammar-pin.py` (grammar checkout vs `TreeSitter.cmake`)
     - `check-dependency-pins.py` (§11 `FetchContent_Declare` tag pins)
     - `check-ast-traversal.py` (Rules 1.2, 4.1–4.2, 4.7–4.10; PROHIBITIONS 6, 7, 12–15)
     - `check-refactor-ledger.py` (§9.6 ledger integrity)
     - `check-raw-literal-compare.py` (PROHIBITION 16 ratchet)
     - `jscpd` (`<= 3%` duplication), `ast-grep` (`server/rules/sgconfig.yml`), `cppcheck`, and `format-code.py --check` when available on `PATH`.
3. **Run closing §9.6 / §12.3 audits**:
   - `python server/scripts/verify_pass2_invariants.py --strict-string-view`
   - `python server/scripts/check-refactor-ledger.py --check-diff develop` (compares `develop..HEAD`, so it sees committed work only; it falls back to `origin/develop` when `develop` is absent)
   - `python server/scripts/audit-codebase-redundancy.py`
   - Run the differential corpus (`build-and-test` skill, step 4), add the ledger entry for the job (§9.9), then read the pending `git diff` for misplaced `parser/ASTUtils.h`, `->Root()`, avoidable string allocations, and duplication.
4. **Check the VS Code client** (when `client/` changed): from `client/`, run `npm run pretest` (it runs `compile`, `bundle`, `eslint src`, `node scripts/check-settings-wired.mjs`). Use a separate command for the directory change in Windows PowerShell 5.1.

## Rules
- Inspect and fix root causes on any failure; never suppress a gate to pass.
- Only lower counts in `server/rules/raw-literal-baseline.json` via `--update` (§9.8).
- Record structural refactorings in `docs/REFACTOR_LEDGER.json` (§9.9).
