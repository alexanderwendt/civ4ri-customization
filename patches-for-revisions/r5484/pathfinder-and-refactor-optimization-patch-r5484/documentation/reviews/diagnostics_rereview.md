# Scoped diagnostics re-review

What this change does: Keeps helper monitoring after ambiguous/failed renderer events, bounds renderer retries independently of exception capture, and closes callback teardown race with admission recheck plus process-lifetime module pin.

**Verdict: Ship diagnostic bundle within documented limits. All three original findings addressed. Remaining must-fixes: none.** No new blocking regression identified within fixes reviewed.

## Finding disposition

### 1. Monitor exits after unrelated event/failure — CLOSED

- `temp/Combined_Solution_r5484_diagnostics/RiCrashCapture.cpp:126-162,204-214`: helper loop persists after ambiguity, output failure, disappearing dialog and termination failure. Only successful termination takes renderer-path exit.
- Ambiguous candidate expires after two seconds without dump or renderer-budget consumption. Target corroboration required before attempt; successful-dump and post-dump dialog checks remain before termination.
- Three attempted complete lines retained for deduplication; ten-second cooldown; numbered CREATE_NEW outputs avoid overwriting evidence. Renderer exhaustion does not gate exception-request servicing at lines 129-134.
- `tests/test_retry.py`: unrelated shared-log event followed by target dialog/error captures target; failed output followed by distinct later record succeeds; 100 duplicate lines produce no retry storm; other process survives.
- `tests/test_diagnostics.py` and native fixture: renderer failure then handled AV; three failed attempts, fourth skipped, then handled AV. Checks actual exception stream, original EIP/thread and preserved host return. Updated original capture tests require helper alive after failure/ambiguity.
- Evidence inspected: `logs/retry-red.log`, `logs/retry-green.log`, `logs/diagnostics-green.log`. Red reproduces original monitor loss; amended scenarios pass.
- Accepted bound: cooldown records dropped rather than queued; retry requires distinct record after cooldown. One pending candidate coalesces simultaneous records. README lines 33-36 states this explicitly. Exception service independent of renderer budget, not a separate worker: synchronous DbgHelp call can still delay servicing; existing bounded host wait remains.

### 2. Callback admission / teardown race — CLOSED

- `temp/Combined_Solution_r5484_diagnostics/stage/realism/bts/trunk/mod/GameCore/CvGameCoreDLL/RiDiagnosticsImpl.h:30-39,85-88,119-127,185-195`: busy slot acquired before atomic closing check; closing never reopened. Callback arriving after teardown observes closed admission and returns without resource access. Already-admitted callback holds busy until resource work finishes; shutdown waits before closing handles.
- Pin acquired with FROM_ADDRESS | PIN before VEH registration. If unavailable, VEH disabled. Pin protects callback code/static state when dispatch pauses before admission, including after FreeLibrary. No added callback allocation or waiting lock; host search and last error retained.
- `tests/lifecycle.cpp`: scheduling shim pauses callback before busy acquisition; shutdown then resume verifies unchanged record count and preserved host state. Startup count snapshot avoids false failures from preexisting initialization exceptions.
- `tests/lifecycle_host.cpp`: separate admission and FreeLibrary cases; verifies module remains mapped before resuming callback. Direct callback scheduling validates disputed application-level interleaving, not arbitrary OS dispatcher stress.
- `tests/test_lifecycle_mutation.py` regenerates reviewed old admission/unpinned behavior. `logs/lifecycle-red-confirmed.log`: admission exit 6, unload exit 4. `logs/lifecycle-green.log`: both exit 0.
- Accepted operational change: DLL pinned until process exit; restart BTS for mod/DLL switch or reload. No in-process diagnostic restart. README line 40 explicitly documents requirement. This resolves callback lifetime by retaining module, not by claiming hot-unload support.

### 3. Stale artifact manifest — CLOSED

- Read-only SHA-256 validation: **71/71 artifact entries match**, including README; **6/6 result entries match**. No bundle docs edited during validation.
- DLL: `008e6cf16951edec3d5b6a1eb3543304c1f139fde6c438e59bc2b160b4e32fe0`.
- Helper: `87532fb5bd0276c342000e505007f0a707a0992f2ecea47eb50d52640e7665ad`.
- Amended staged handler byte-identical to build copy. Current manifest authenticates reviewed helper, docs and retained evidence.
- Current package log reports matching DLL/helper PDBs, unchanged 1418 exports/serializers, preserved 628-file baseline and 107 Release objects. Reviewed evidence; unchanged package/build suites not rerun.

## Evidence scope / remaining limits

- Inspected fix annotations, amended code, retry/lifecycle/exception tests, updated capture assertions, README/report, relevant red/green logs and manifest identities. Retained report counts 22 Windows scenarios; fix-specific evidence supports claimed closures. Renderer mutation and 144 compatibility-boundary results read, not rerun.
- User reports synthetic child.exe ERROR dialog visually matched original Civ4 dialog. Useful visual corroboration only; does not establish actual game's window class, owner PID, log timing or capture success.
- No new source edits, subagents, rebuild or repeated test execution. Only this re-review report written. No concrete unresolved fix regression justified rerunning passed suites.
- Actual BTS/Gamebryo failure capture remains unvalidated. Prior documented first-candidate exception limits, shared-log causality limits and resource-pressure timing limits remain; not reopened in this scoped review.

**Final: original findings 1, 2 and 3 closed; no remaining must-fixes within scope.**

Not checked: live BTS capture, GPU exhaustion, arbitrary mod switching or broad new audit. Restart BTS required for DLL/mod reload.
