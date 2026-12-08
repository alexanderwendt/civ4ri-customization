# Independent diagnostics review

What this change does: Adds bounded DLL memory/pager telemetry and original exception-context records. External helper dumps selected first-chance exceptions or fresh renderer log errors; renderer termination requires successful dump plus target-owned ERROR dialog.

## Verdict

**Spec: substantially met; pragmatic completeness blocked by finding 1. Quality: fix 1 before general diagnostic deployment; address lifecycle finding 2 before claiming safe concurrent unload.** Suitable evidence for one-shot, single-process reproduction exists; not universal crash capture.

Reviewed optimized stage baseline, plan, actual staged implementation, helper, patch, manifests, test sources and retained evidence. Expected use: long-running BTS reproduction, possibly shared app.log; normal host exception handling must survive diagnostics.

## Must fix

### 1. Unrelated log event permanently disables remaining capture

- HIGH | `temp/Combined_Solution_r5484_diagnostics/RiCrashCapture.cpp:187` | Unconditional exit after first renderer attempt drops monitoring even when target remains healthy or dump fails.
- **What this is:** Helper owns both renderer monitoring and external exception dumping. `goto finished` runs after successful capture-only, failed capture and successful termination alike.
- **Exact failure:** Game A runs normally; game B appends matching error to shared app.log. A has no ERROR dialog. A's helper captures A, logs ambiguity, exits. Hours later A hits actual VRAM failure: no helper remains to capture/exit. Later first AV also cannot obtain external dump (`RiDiagnosticsImpl.h:51` detects exited helper). Same loss follows transient output failure. Existing ambiguity/failure tests explicitly wait for helper exit, so green suite does not disprove gap.
- **Smallest fix:** Keep helper alive after ambiguous evidence; avoid consuming target renderer capture budget on uncorroborated records. Keep exception servicing alive even if renderer attempts exhausted. Allow bounded retry for distinct subsequent target-corroborated event after failed output; deduplicate/cool down instead of exiting entire monitor. Test unrelated record followed by genuine target error, and renderer failure followed by exception request.
- **If skipped:** Long reproduction can finish with original blank dialog and no useful crash dump despite successful startup. README documents one-shot behavior, but shared-log scenario explicitly belongs to requested scope; documentation does not make monitoring complete.

## Should fix

### 2. Shutdown admission check races handler entry

- MEDIUM | `temp/Combined_Solution_r5484_diagnostics/stage/realism/bts/trunk/mod/GameCore/CvGameCoreDLL/RiDiagnosticsImpl.h:32` | Closing flag check and busy-slot acquisition are separate; shutdown can observe idle before already-entered callback acquires slot.
- **What this is:** Shutdown sets `riClosing`, unregisters handler, waits for `riBusy==0`, then closes handles (`:170-180`). Callback checks closing before acquiring busy slot, without checking again afterward.
- **Exact failure interleaving:** Callback reads `riClosing==0`, pauses before compare/exchange. Shutdown marks closing and observes idle. Callback subsequently acquires busy slot and proceeds into record I/O while teardown closes handles. Unregistration alone is not an explicit application-level rendezvous with already-entered callbacks; code has no admission handshake covering this interval. Reused handle values can redirect I/O; unload also needs callback-code lifetime protection.
- **Smallest fix:** Acquire busy slot first, then recheck closing before accessing diagnostic resources; release slot and preserve last error on early return. Separately establish/document callback quiescence before DLL code unload rather than treating handle-idle as proof no callback can resume. Add controlled concurrent-entry/shutdown test. Keep waits/locks out of exception path.
- **If skipped:** Concurrent exception/teardown safety remains unsupported. This is source-level interleaving finding, not a reproduced BTS unload crash; retained tests are single-threaded and cannot establish safety.

### 3. Final artifact inventory does not match current README

- LOW | `temp/Combined_Solution_r5484_diagnostics/artifact-sha256.json:31` | README hash stale at review time.
- **What this is:** Artifact manifest records documentation identity alongside binaries/build evidence.
- **Exact failure:** Read-only SHA-256 comparison of all 43 listed artifacts reports only `README.md` mismatch. DLL/helper and six-entry result manifest match. README appears actively edited during review; no binary-integrity failure inferred.
- **Smallest fix:** Refresh artifact manifest after final documentation edits; verify once after edits settle.
- **If skipped:** Recipient cannot validate complete bundle against supplied inventory.

## Critical-boundary assessment

- **Process identity — pass.** PID plus exact creation FILETIME checked before watching. Single retained process handle used through dump and termination; never reopen by PID. Process signal ends loop. Another process's dialog rejected by PID check. Invalid identity test retained.
- **Shared log / dialog — qualified pass.** Visible target-owned `#32770` titled exactly `ERROR` required at termination, not merely any process's window. Fresh renderer line plus target-owned dialog meets plan's corroboration requirement. Still not proof of causality: unrelated target ERROR concurrent with another instance's renderer failure can authorize termination. README explicitly states residual ambiguity. No claim this solves arbitrary multi-instance attribution.
- **Successful-dump-only termination — pass.** MiniDumpWriteDump success, flush, size >32 bytes, close success all required. Failed capture leaves target alive. Actual output-creation failure exercised. No other termination path found.
- **Stale/truncation/rewrite — qualified pass.** Initial EOF, file identity, shrink, previous 64-byte anchor, partial-baseline discard and newline gating present. Tests cover rotation/shrink/regrow and split lines. Rebase intentionally skips existing replacement contents; same-identity rewrite preserving anchor cannot be detected. Limits accurately disclosed; no blanket stale-replay guarantee warranted.
- **Exception host handling — pass within stated coverage.** Always CONTINUE_SEARCH, original context copied rather than modified, no host unhandled-filter replacement. Tests verify handled AV returns and unhandled AV reaches host filter exit 37; dump EIP/thread checked against original record. First-chance C++ throws do not force termination.
- **Failure-path allocations/locks — pass with lifecycle caveat.** Fixed static record, bounded raw-stack read, Win32 I/O, no STL/engine/Python logging, dynamic symbol resolution or game-heap allocation in callback. Busy guard nonwaiting; external capture wait capped at five seconds. Synchronous WriteFile itself has no hard latency bound (especially custom network output). No evidence supporting hard real-time crash-path guarantee.
- **Lifecycle — partial.** Init/uninit hooks outside DllMain; stop event on uninit; no new loader-lock work. Finding 2 applies. Re-init in same PID/creation session deterministically finds existing output directory and disables diagnostics rather than overwriting it. Counters also not reset. Reload support not established; README discloses absence of stress test.
- **IPC — no shared memory.** Record transferred through CREATE_NEW fatal.bin and events named by PID+creation time. Normal different-process sessions cannot inherit stale event names through PID reuse. Same-session external precreation is not rejected (`ERROR_ALREADY_EXISTS` unchecked); same-user hostile event spoofing not part of demonstrated trust model. No claim authenticated IPC. Normal retry/reinit currently stops earlier at existing session directory.
- **Paths/launch — qualified pass.** Explicit application path passed to CreateProcessW; no shell, no handle inheritance, ordinary spaced paths quoted. System DLLs loaded from system directory. Length checks cover normal generated paths. Environment log path accepts quote/root-relative edge cases without full Windows argument escaping; malformed overrides can disable helper or select wrong log, not arbitrary shell execution. Require ordinary absolute filename as documented. Default real-user path discovery not runtime-tested here.
- **Overhead — bounded policy, not measured frame cost.** 1 MiB telemetry ring, 32 ordinary records, one selected exception record, 8192-region scan cap, 10-second sampling, 100-ms helper polling, bounded status lines. DbgHelp output/runtime and filesystem latency not strictly bounded. Two dump attempts maximum comes at reliability cost in finding 1.
- **Gameplay — pass.** Only diagnostics calls/counters added; no graphics allocation policy, RNG, save-layout or gameplay decision changed.

## Coverage and test claims

- Retained tests substantiate 12 real Windows-child cases, four exception/telemetry cases, matcher mutation rejection and save-boundary fixture. Original suite not rerun: requested evidence-first review; findings above follow explicit control flow.
- First-chance exception path captures first AV/in-page/illegal-instruction only, whether handled or not. A recoverable AV consumes that budget; later actual fatal AV gets no new dump. Bounded policy explicitly documented, not undisclosed universal crash coverage.
- Unhandled C++/other exception codes may receive only one of first 32 records; after ordinary exception budget exhaustion may leave no new record. Fail-fast, stack exhaustion, forced exit, errors before init and unlogged dialogs not reliably captured. No safe title-only classification exists. These are honest coverage limits, not evidence that every blank ERROR is handled.
- No actual Gamebryo/BTS reproduction. Synthetic dialog exists before triggering line in fixture; suite does not prove real dialog title/class, late appearance, dump duration under exhausted resources or concurrent unload. Exact reported `NiDX9VBManager.cpp, line:1019` text matches matcher prefix; vendor renderer internals remain unavailable.

## Package / ABI / reproducibility evidence

Performed read-only hash checks and verifier prefix through package assertions; omitted manifest-writing suffix. No build/test/source mutation.

- DLL SHA-256: `a1008d381804d006c87099b3953cc4d203d4488d76317615709798b69ab5c5db`.
- Helper SHA-256: `b35b7dad9fc9172a6c9c72c3955a92b8d0144aa31fd750a59393e1f2378ba328`.
- Baseline full 628-file inventory unchanged, including file set.
- Only existing changed stage files: `CvGame.cpp`, `CvGlobals.cpp`, `CvPlot.cpp`; only added stage files: two private diagnostic headers. Existing headers byte-identical. Staged source/header/resource inputs match build copies.
- Existing game/plot serializers unchanged; all other sources including map serializers unchanged. Existing class-layout declarations unchanged. Same 1418 export names/ordinals, PE32 x86 LARGEADDRESSAWARE.
- DLL/PDB RSDS GUID+age match; helper/PDB match. Packaged DLL/PDB match build outputs. 107 Release objects present. Retained Release build log contains no warning/error matches.
- Build scripts provide original VC++2003/SDK commands and clean DLL build; dependency paths machine-local. Clean linked-build evidence present. No fresh rebuild or bit-for-bit reproducibility claim: timestamps/PDB identities and helper incremental link can change across builds. Fixture PE/PDB association does not prove actual BTS behavior.

**Verdict: fix 1 first; resolve 2 before concurrent-unload safety claim; refresh 3 after parent edits settle.**

Not checked: live BTS/GPU exhaustion, actual mod reload, timing under memory pressure, fresh toolchain rebuild. Source unchanged; report only.
