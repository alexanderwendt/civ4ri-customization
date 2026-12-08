# Tests / logging support

All commands from package root in a working copy. Python 3 + machine-local VC++2003/SDK paths from `build/README.md`. Assertions required; no `-O`.

Non-dialog actual-source fragment tests (compile temporary harnesses, no DLL rebuild):

```bash
python -B tests/test_symbols.py
python -B tests/run_inherited_boundaries.py
python -B tests/run_propagation.py
python -B tests/test_compatibility.py
```

References are test-only: savefix `CvPlot.cpp`/`CvCityAI.cpp` provide original function comparison; official r5484 `KmodPathFinder.cpp` + existing PowerShell template supply propagation oracle; diagnostics `CvPlot.cpp` supplies pre-hardening symbol red case; r5469 `CvGame.cpp` reproduces old save-tail failure. Full reference files retained to preserve extraction boundaries; no sibling bundle dependency. `map-boundary.bin` is minimal serialized boundary fixture, not full save. No oracle copied as shipping source.

Diagnostic suites below **open synthetic Windows dialogs, spawn child processes, capture dumps, and intentionally terminate only synthetic targets**. Not rerun during packaging. Compile fixtures first with `bash build/build_helper_tests.sh`. Root helper remains approved release; test rebuilt helper only by explicit `RI_TEST_HELPER` override where supported.

```bash
python -B tests/test_capture.py
python -B tests/test_diagnostics.py
python -B tests/test_retry.py
python -B tests/test_lifecycle.py
python -B tests/test_mutation.py
python -B tests/test_lifecycle_mutation.py
```

Mutation tests intentionally break extracted matcher/admission behavior and require rejection. Work/results generated under `tests/`, root and `logs/`; none shipped. Preserve root helper adjacent to diagnostic fixture binaries; lifecycle DLL/host remain together in root.

`tests/decode_records.py` reads recorded exception/fatal binary records; invoke with path argument (see script). Run only on evidence you trust. Historical successful executions in `documentation/historical-tests/`; no claim these changed-layout diagnostic suites were freshly run. Test source path constants/includes adapted only, production unchanged. Fragment rerun results recorded separately in `documentation/verification.md`.
