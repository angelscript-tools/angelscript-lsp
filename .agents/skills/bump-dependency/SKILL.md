---
name: bump-dependency
description: Update a FetchContent dependency pin or the Tree-Sitter AngelScript grammar pin and verify all pin gates.
---

# Bump Dependency

Run commands from the repository root (`angelscript-lsp/`).

1. **Update the pin in CMake**:
   - Edit the `FetchContent_Declare(...)` call in `server/cmake/Dependencies.cmake`, `server/cmake/TreeSitter.cmake`, or `server/cmake/Oracle.cmake`.
   - Set `GIT_TAG` to an upstream stable release tag (no `rc`, `beta`, `alpha`, `dev`, `pre`, `snapshot`, or branch names such as `master`/`main`/`HEAD`), or a 40-hex commit SHA with a trailing `# <tag>` comment on the `GIT_TAG` line matching a stable remote tag.
   - If a dependency cannot use a stable tag yet, keep its entry in `server/scripts/dependency-pins.json` as `{ "<declare_name>": "<reason>" }`.
   - Update the explanatory comment around the pin to record why the version changed.
2. **Verify all FetchContent pins**:
   - `python server/scripts/check-dependency-pins.py --report`
   - Expect `ok` or documented `skip` for every entry and exit `0`.
3. **If bumping `tree_sitter_angelscript` (`server/cmake/TreeSitter.cmake`)**:
   - Reconfigure and rebuild so FetchContent updates `server/build/_deps/tree_sitter_angelscript-src`:
     `cmake -B server/build -S server -DCMAKE_BUILD_TYPE=Release`
     `cmake --build server/build --config Release`
   - Verify the checkout commit matches the pin:
     `python server/scripts/check-grammar-pin.py --strict`
   - Verify node types and `GrammarNames.h` resolution:
     `python server/scripts/check-grammar-names.py --strict`
     `server/build/Release/angel_lsp_tests --test-case="GrammarNames*"` (a doctest case filter on the built test binary; on single-config generators use `server/build/angel_lsp_tests`). CTest registers only `angel_lsp_tests` and `angel_lsp_stress_memory`, so `ctest -R GrammarNames` runs nothing.

## Rules
- Never run `git submodule update --remote` or leave unpinned branch names in `GIT_TAG`.
- Keep `server/scripts/check-grammar-pin.py` and `check-dependency-pins.py` green before committing.
