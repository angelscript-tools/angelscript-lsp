---
name: build-and-test
description: Configure, build in Release with strict warnings, and run unit, parity, differential corpus, and client tests.
---

# Build and Test

Run commands from the repository root unless noted. `server/CMakeLists.txt` enforces `/W4 /WX /we4100` on MSVC and `-Wall -Wextra` on GCC/Clang, plus the pre-build `angel_lsp_anti_slop_gate`.

1. **Configure and build the server (Release)**:
   - `cmake -B server/build -S server -DCMAKE_BUILD_TYPE=Release`
   - `cmake --build server/build --config Release`
   - Expect zero errors and zero warnings.
2. **Run the CTest suite**:
   - `ctest --test-dir server/build -C Release --output-on-failure`
   - Runs `angel_lsp_tests` and `angel_lsp_stress_memory` (expects all tests passing).
3. **Run the AngelScript parity oracle** (`docs/PARITY.md`, `.github/workflows/ci.yml`):
   - `cmake -B server/build -S server -DCMAKE_BUILD_TYPE=Release -DANGELLSP_BUILD_ORACLE=ON`
   - `cmake --build server/build --config Release --target angelscript_oracle angel_lsp_tests`
   - From `server/`, with the multi-config layout of `docs/PARITY.md` (on Ninja the binaries sit directly in `build/`, as in CI):
     `ASHARNESS_EXE=build/Release/angelscript_oracle PARITY_PREDEFINED=tests/fixtures/sdk-addons.as.predefined PARITY_SCRIPT_DIR=tests/parity build/Release/angel_lsp_tests --no-skip --test-case="*Parity*"`
   - On Windows PowerShell set the three variables with `$env:NAME = "value"` first, and use `.exe` names.
   - Expect `UNEXPLAINED FALSE POSITIVES` = `0`.
4. **Run the differential corpus**:
   - `python server/scripts/differential-validate.py --lsp server/build/Release/angel_lsp.exe --oracle server/build/Release/angelscript_oracle.exe`
   - Adjust binary paths on Linux/macOS/Ninja (e.g. `server/build/angel_lsp`, `server/build/angelscript_oracle`). Expect exit `0` (`discrepancies=0`).
5. **Build and test the VS Code client**:
   - From `client/` (run the commands one at a time in Windows PowerShell 5.1, which has no `&&`): `npm ci`, then `npm run pretest`, then `npm test`.

## Rules
- Never silence warnings globally; keep third-party targets isolated (`/W0` / `-w`).
- Use CMake test `TIMEOUT` properties, never in-test `sleep_for` or polling (§7.1).
