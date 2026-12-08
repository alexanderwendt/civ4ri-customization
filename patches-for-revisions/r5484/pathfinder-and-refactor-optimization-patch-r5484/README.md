# r5484 refactor / optimization distribution

Reviewed `Combined_Solution_r5484_mitigated`, repackaged only. Official clean r5484 base; cumulative Combined Solution fixes, save compatibility, optimizations, RIDiagnostics, approved symbol-allocation hardening. **Not a proven VRAM/MAF fix.** Rejected domain-row reclamation absent. Previous bundles/root Python untouched.

## Install / rollback

1. Close BTS completely. Back up installed mod's `Assets/CvGameCoreDLL.dll` and any existing `RiCrashCapture.exe` outside the mod.
2. Copy only root `CvGameCoreDLL.dll` and `RiCrashCapture.exe` into that mod's `Assets`. Keep `symbols/` with this package for dump analysis. Do not install tests, source, patches or optional Python by default.
3. Set `LoggingEnabled = 1` in active BTS INI. Start a fresh process. Verify new `status.log` and `helper.log` under `%LOCALAPPDATA%\RI-Diagnostics\<session>`. Missing output/helper is a diagnostic failure, not proof capture works.
4. DLL diagnostic module is pinned until process exit: **restart BTS for any mod/DLL change**; hot reload unsupported.
5. Rollback: close BTS, restore both backups (or remove helper if none existed). Preserve diagnostic evidence.

**Capture can terminate BTS and lose unsaved progress.** Renderer termination requires a fresh qualifying Out-of-VRAM log record, target-owned visible `ERROR` dialog corroboration, successful dump/flush/close, then dialog recheck. Failed capture or missing corroboration leaves process alive. Do not dismiss dialog immediately. Shared log/dialog corroboration is not absolute causality.

Dumps/raw stacks may contain private data. Keep local; inspect before sharing.

## Contents

- Root DLL/helper: exact reviewed runtime bytes; matching PDBs in `symbols/`.
- `source/GameCore/CvGameCoreDLL/`: complete final 225-file source/support tree, byte-identical to reviewed stage.
- `source/Tools/RiCrashCapture/RiCrashCapture.cpp`: exact reviewed helper source.
- `patches/cumulative-r5484.patch`: complete DLL delta against official clean r5484. `patches/helper-addition.patch`: separate helper addition, explicit target below.
- `tests/`: diagnostic runners, actual-function fragment harnesses, minimal reference files and save-boundary fixture. No generated test binaries/work dumps shipped.
- `build/`: read-only verifier, existing PE/PDB parsers, clean build scripts/settings. Toolchain external; no fresh build performed for packaging.
- `documentation/`: final reviews, historical test evidence, fresh packaging evidence and provenance.
- `optional/python/`: isolated four-file overlay, baseline guard, patch and tests. Never mix with older/custom Python without manual merge/review.
- `SHA256.txt`: every distributed file except manifest itself. Verify pristine package before building/testing (generated outputs intentionally fail strict inventory check).

## Optional Python improvements and installation

Python overlay is optional; DLL/crash diagnostics do not require it. It reduces repeated Python work and temporary allocations, not GPU resource usage. Detailed before/after behavior and limitations: [optional/python/README.md](optional/python/README.md).

| File under `Assets/Python/` | Change |
| --- | --- |
| `Components/Contrib/MonkeyTools.py` | Upgrade existence check stops at first valid upgrade instead of building all possible upgrades. Full scan retained if either training callback enabled. |
| `CvEventManager.py` | Build eight-entry cultivation tuple once per turn callback rather than rebuilding list/tuples for every eligible plot. Same traversal, cultivation order, chances and RNG calls. |
| `Components/BarbCiv.py` | Replace growing neighborhood-list membership scan with city-index comparison. Same distance checks; assumes distinct city wrappers from normal PyHelpers behavior. |
| `Components/SlaveryRebellion.py` | If slave class exists and player has zero units of that class, return before constructing full unit snapshot. Other cases retain existing processing. |

### Copy Python files safely

1. Close BTS completely. Identify intended mod folder: destination contains its existing `Assets/Python`. Back up that folder outside the mod.
2. Open terminal in this package's root directory. Run with Python 3, replacing placeholder with actual installed mod path:

   ```bash
   python -B optional/python/validation/provenance.py --target "PATH/TO/MOD/Assets/Python"
   ```

3. **PASS:** copy `optional/python/overlay/Assets` into mod folder containing existing `Assets`. Merge folders; replace only four files listed above. Do not delete existing `Assets` or `Python`, and do not create `Assets/Assets`. Do not copy `validation/` into game.
4. **FAIL:** stop. Installed files differ from matched r5484 baseline; manually merge/review changes instead of overwriting. Guard checks four Python files, not complete DLL/XML/mod compatibility.
5. Start BTS in fresh process. Check Python logs and exercise upgrade UI, turn processing/cultivation, barbarian-city and slavery events when available. Standalone differential tests do not replace in-game validation.
6. Rollback: close BTS; restore four original files from backup to same paths; restart.

Example mapping: `optional/python/overlay/Assets/Python/CvEventManager.py` → `YOUR_MOD/Assets/Python/CvEventManager.py`. Remaining three files follow same mapping, preserving `Components/` subdirectories.

Runtime DLL/helper installation remains separate: copy root `CvGameCoreDLL.dll` and `RiCrashCapture.exe` into mod's `Assets` as described above. Overlay contains neither runtime binary.

Validation evidence: CPython 2.4.4, seven test methods / 426 differential scenarios passed during packaging. Actual in-game speed/memory improvement unmeasured; no proven MAF/VRAM cure.

## Verify

From package root; Python 3, assertions enabled:

```bash
python -B build/verify_package.py
python -B optional/python/validation/provenance.py
```

Verifier read-only: exact file inventory/hashes, approved runtime pins, source provenance, PE32/x86/LARGEADDRESSAWARE and both binary/PDB GUID+age associations. Manifest is integrity evidence, not an authenticity signature.

## Apply patches

Work on a disposable official r5484 export, **not installed game**. Apply root is mod directory containing `GameCore/CvGameCoreDLL`; helper patch creates `Tools/RiCrashCapture/RiCrashCapture.cpp` beside `GameCore`. Never apply to an already patched source tree.

`documentation/baseline-r5484-sha256.json` pins 222 original source/support files from `Combined_Solution_r5469_savefix/baseline` (despite bundle name, this is r5484). Verify original bytes first. Normalize CRLF to LF in disposable baseline before application; patches are CP1252-compatible LF unified diffs. Distributed source retains original encodings/line endings. Equality after patch means byte equality after **only CRLF → LF**, not whitespace stripping.

```bash
# From disposable mod export, using absolute paths to this package:
git apply --check --whitespace=nowarn /path/to/package/patches/cumulative-r5484.patch
git apply --whitespace=nowarn /path/to/package/patches/cumulative-r5484.patch
git apply --check --whitespace=nowarn /path/to/package/patches/helper-addition.patch
git apply --whitespace=nowarn /path/to/package/patches/helper-addition.patch
```

Both patches actually dry-run/applied during packaging; complete result compared to distributed DLL/helper source. Evidence: `documentation/patch-validation.txt`. Helper's historical include preserved; packaged build script stages header under temporary include root instead of altering compiled-source provenance.

## Build / tests / limits

See `build/README.md`, `tests/README.md`, `documentation/diagnostics.md`, `documentation/verification.md`, `optional/python/README.md`.

No rebuild, live BTS reproduction, gameplay checksum/pixel comparison, GPU/FPS/fragmentation measurement or deployment during packaging. Historical clean build/107 objects and reviewed staged/build inputs verified; this is provenance, not a new compile. No RAM-saving claim; normal-session benefit may be zero. Symbol reserve changes failure order; opaque engine reentrancy/internal failures remain unverified.
