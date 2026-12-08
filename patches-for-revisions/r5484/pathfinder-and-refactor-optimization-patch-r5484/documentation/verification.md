# Packaging verification — 2026-10-25

## Provenance / baseline

- Original bundles untouched. New distribution only; no install/deploy/commit.
- Approved DLL `ceecb0e9767107e95396fa3767dfc4220568d7dd77de4b36914cb8ad482bb64a`; PDB `6786e44568b7932feb1eab396580e7f4dc25304085636192b5f477b8aa0cb772`.
- Approved helper `87532fb5bd0276c342000e505007f0a707a0992f2ecea47eb50d52640e7665ad`; PDB `6d7f33084f4876d116af4339f64cecb0984044a8f8bc75ec2feb0c0a20204b0b`.
- All 225 source/support files match reviewed stage/source manifest. 224 match actual build tree; sole difference: staged original Makefile `/Oy` vs reviewed build Makefile `/Oy-`. Actual build Makefile shipped separately under `build/`; fresh-build script overlays it.
- 213 `.cpp`/`.h`/`.rc` inputs checked against compiled tree; inline/support files also compared. DLL/PDB equal original build output. 107 historical clean objects checked newer than clean log. Helper source/executable/PDB equal approved diagnostics baseline.
- Official r5484 baseline: 222 files; packaged baseline hashes equal original saved `Combined_Solution_r5469_savefix/baseline-sha256.json`. No network re-export required or claimed.
- Cumulative patch: 10 modified files, three added headers. Helper addition separate. Both actual dry-run/apply passed on temporary clean r5484 source. Full result matches distributed source after CRLF→LF only; `patch-validation.txt` records commands.

## Fresh checks

`packaging-tests.txt` records commands/output. Tests run in disposable package copy; outputs removed with copy, no generated binaries shipped.

- Shell syntax: both build scripts pass `bash -n`. Host Python tooling parsed without execution/import side effects.
- `tests/test_symbols.py`: expected baseline red / fixed green, identical successful engine-call/capacity trace.
- `tests/run_inherited_boundaries.py`: nine green cases.
- `tests/run_propagation.py`: 20 recursive/iterative comparisons, 20,000-node chain, invalid count, self-link pass.
- `tests/test_compatibility.py`: supplied-save boundary 210×90, r5469 0×210 rejection, byte roundtrip; 144 guard boundaries pass.
- Optional Python guard accepts original four-file target, rejects modified overlay; patch dry-run/apply gives exact normalized overlay.
- CPython 2.4.4: seven test methods / 426 scenarios pass; eight complete original/overlay files compile.
- Read-only package verifier: complete file inventory/hashes, pinned binaries, both PDB associations, all final source hashes. Final transcript supplied separately.

## Historical evidence, not fresh execution

`historical-tests/` holds selected final logs only. Diagnostic Windows dialog/capture/retry/lifecycle/mutation suites **not rerun**; no child.exe popups. Relocated test constants/includes inspected; diagnostic fixture compiler commands not executed during packaging.

`reviews/diagnostics_review.md` is original finding history, superseded by `diagnostics_rereview.md` (all must-fixes resolved). `vram_mitigation_review.md` supplies final approved symbol-only verdict. Its quotation of earlier “parent review pending” describes historical bundle metadata, not current source approval. Original reviews preserved verbatim; old bundle README/report not shipped as current instructions. This packaging awaits parent review separately.

Paths/line numbers inside preserved reviews and historical logs name original reviewed bundles, not runnable package dependencies. Current commands/paths live in root/build/tests/optional READMEs; old build paths are provenance only. Fresh test transcript names disposable scratch directories already removed.

## Limits

No production DLL/helper rebuild: reused exact reviewed artifacts. Only small extracted-source test harnesses freshly compiled. No live BTS/gameplay/graphics/OOS/GPU/fragmentation validation, no VRAM root-cause fix claim. Machine-local legacy toolchain external. Full release/diagnostic build scripts syntax/path checked only. No arbitrary custom-version Python compatibility claim. Strict pristine-package verifier intentionally rejects generated build/test outputs; use working copy.
