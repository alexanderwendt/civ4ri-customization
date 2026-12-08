# OPTIONAL — matched r5484 Python only

Not required for DLL/diagnostics. Four exact reviewed overlay files from `Combined_Solution_r5484_optimized/python-overlay`; no root Python replaced.

- Upgrade predicate: early exit only when both training callbacks disabled; either callback enabled retains full scan.
- Cultivation: ordered tuples once per callback.
- BarbCiv: redundant neighborhood membership scan replaced by index comparison.
- Slavery: valid slave class with zero count skips unit snapshot.

## Changes in detail

### Upgrade checks — `Components/Contrib/MonkeyTools.py`

Before: `checkAnyUpgrade()` called `getPossibleUpgrades()`, scanned all unit types and built result list just to check whether nonempty.

After: when both `USE_CAN_TRAIN_CALLBACK` and `USE_CANNOT_TRAIN_CALLBACK` disabled, scan unit types in same order and return `True` at first successful `pUnit.canUpgrade(i, true)`. Return `False` if none qualify. Avoid result-list construction and remaining native checks after first match; no-match case still scans all types.

Either callback enabled → original full-list path retained. Callbacks can consume RNG or change state, so skipping later calls would risk behavior changes. Functions requesting actual upgrade list remain unchanged.

### Cultivation — `CvEventManager.py`

Before: each owned plot with improvement constructed fresh list containing eight cultivation/resource/chance tuples.

After: construct ordered tuple once before map traversal and reuse for all plots in that turn callback. Entries cover wheat, corn, rice, potato, French grapes, Dravidian spices, Ethiopian coffee and Carthaginian dye. Mapping, order, chance values, plot traversal and matching RNG calls retained.

Benefit grows with eligible plot count; full map scan remains. No persistent cache. Callback with no eligible plots still constructs tuple and reads constants once, so not every invocation is cheaper.

### Barbarian city neighborhoods — `Components/BarbCiv.py`

Before: for each candidate city, search growing `closeCityList` to decide whether already included.

After: use `j != i` to exclude current city by index; retain distance calculation and neighborhood inclusion rules for other candidates. Each candidate visited once, making repeated membership scans unnecessary when city list contains distinct wrappers as normal PyHelpers provides.

Removes membership-scan overhead, not outer city-pair traversal. Custom lists containing duplicate/equivalent wrappers need separate review. Tests do not exercise complete downstream civilization spawning.

### Slavery — `Components/SlaveryRebellion.py`

Before: construct player's full unit snapshot before looking up slave class, even when player has no slaves.

After: resolve `UNITCLASS_SLAVE`; if class valid and `getUnitClassCount()` returns zero, return before snapshot construction and following slave processing. If class missing/invalid or count nonzero, continue existing path. Existing earlier gates remain in place.

Avoids unit-list allocation/processing for zero-slave players. Does not remove units, change rebellion odds or introduce unit caching.

## Guard / install

Close BTS; back up all four target files. From package root:

```bash
python -B optional/python/validation/provenance.py --target '/path/to/mod/Assets/Python'
```

Read-only Python 3 guard compares exact original bytes before overwrite, overlay bytes, patch and unchanged-line/CRLF rules. Only four necessary baseline files shipped; `validation/sha256.json` preserves original 255-file export inventory as provenance, verifier explicitly selects four-file subset. Does not claim full mod compatibility.

**PASS:** in file manager, copy this package's `optional/python/overlay/Assets` into intended mod folder containing existing `Assets`. Merge folders and replace only these four files:

| Source relative to package root | Destination relative to mod root |
| --- | --- |
| `optional/python/overlay/Assets/Python/Components/Contrib/MonkeyTools.py` | `Assets/Python/Components/Contrib/MonkeyTools.py` |
| `optional/python/overlay/Assets/Python/CvEventManager.py` | `Assets/Python/CvEventManager.py` |
| `optional/python/overlay/Assets/Python/Components/BarbCiv.py` | `Assets/Python/Components/BarbCiv.py` |
| `optional/python/overlay/Assets/Python/Components/SlaveryRebellion.py` | `Assets/Python/Components/SlaveryRebellion.py` |

Do not delete existing folders, create `Assets/Assets`, or install `validation/`. Root DLL/helper must be installed separately per main README. Start fresh BTS process; check Python logs and relevant gameplay paths.

**Mismatch:** do not overwrite. Manually merge/review/test `validation/python-r5484.patch`. Patch apply root: mod directory containing `Assets`; LF-normalize disposable originals first. Existing older/custom root Python untouched by this package.

**Rollback:** close BTS, restore four backed-up originals to same destination paths, restart. Keep backup outside mod tree.

## Tests / evidence

```bash
# Requires external CPython 2.4.4; not host Python 3:
'/c/Users/Alexander/AppData/Local/Temp/opencode/python244/python.exe' optional/python/validation/test_differential.py
```

Machine-local interpreter dependency; install/extract compatible Python separately if absent. Historical `validation/test-results.txt`: 7 methods / 426 differential scenarios plus full-file compilation. `guard-results.txt` historical original-layout evidence. Current guard paths relocated to packaged baseline/overlay; runtime overlay untouched.

No embedded Civ4/save/OOS verification, proven FPS/memory gain or MAF cure. Engine fakes do not establish native integration. BarbCiv assumes distinct city wrappers per normal PyHelpers behavior; downstream civ spawning not exercised. Empty cultivation callback adds 16 constant reads. Matching four files alone does not prove DLL/XML compatibility.
