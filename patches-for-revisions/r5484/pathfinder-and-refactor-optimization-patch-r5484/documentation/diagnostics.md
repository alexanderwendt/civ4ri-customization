# RIDiagnostics runtime reference

Unchanged approved diagnostic behavior. Build/tests: `../build/README.md`, `../tests/README.md`.

## Output and logfile discovery

- Output: `%LOCALAPPDATA%\RI-Diagnostics\<PID>-<creation-high>-<creation-low>\`, resolved with Windows shell API. Root creation failure → `%TEMP%\RI-Diagnostics` fallback, identified in status. Existing session directory never overwritten.
- Startup output failures also call `OutputDebugString`; use DebugView/debugger if no status file exists. No game dialog hooks, no popup fallback, no elevated rights.
- Default input: Windows Documents shell folder + `My Games\beyond the sword\Logs\app.log`. Handles redirected Documents. Known operator path: `C:\Users\Alexander\Documents\My Games\beyond the sword\Logs\app.log`. Development/tests did **not** access it.
- Custom profile/log location: set `RI_DIAGNOSTICS_LOG` to absolute `app.log` path in game's launch environment. Optional `RI_DIAGNOSTICS_DIR` names an existing writable output parent. Paths shorter than `MAX_PATH` required. No directory/process-wide search.
- `helper.log` records actual input path, initial baseline, unavailable log, rotation/rewrite rebase, capture/failure/termination. `status.log` records initialization, module path/base, PID/creation time, helper readiness and exception-handler availability. Read both: readiness alone does not mean logfile exists.
- Missing log: helper waits. When it first appears, existing bytes skipped; only subsequent records watched. Log rotation/truncation/rewrite likewise skips current contents. This deliberately trades earliest new-file coverage for avoiding stale replay.

## Captured evidence / limits

| Artifact | Coverage / bound |
|---|---|
| `telemetry.log` | 256-byte text rows, 4096-slot circular file (1 MiB). At most once/10 seconds during graphical-pager update. Private bytes, working set, free VA, largest free region, scan-region count/cap flag, prior paging state/look coordinates/range, most recent pager occupancy/capacity and cumulative evictions. No GPU budget measurement. Samples stop while game update is blocked in modal UI. |
| `exceptions.bin` | First 32 serialized x86 records, 1328 bytes each. Original exception record/context, thread/tick, allocation/module base and up to 512 raw stack bytes. Concurrent/reentrant exceptions skipped. Raw stack is **not** unwound stack trace. |
| `fatal.bin` | First AV/in-page/illegal-instruction context, separately preserved even after 32-record limit. Filename denotes candidate, not proof exception is unhandled. |
| `exception.dmp` | One external first-chance candidate dump. Failing thread waits at most 5 seconds; handler always continues exception search. Other threads continue running. Handled AV remains handled; first-chance C++ exceptions get bounded records but no dump/termination. |
| `renderer.dmp`, `renderer-2.dmp`, `renderer-3.dmp` | At most three target-corroborated renderer dump attempts. Fresh `[numeric timestamp] ERR: Out of VRAM - file:` record required; later attempts require different complete line and at least 10 seconds since prior attempt started. Current stacks/modules/VA map, **not** original failed renderer call's exception context (none exists for logged HRESULT failure). Dialog rechecked after dump before termination. |
| `helper.log` | At most 256 status lines. Ambiguous records do not spend target capture budget. Failed renderer attempts do not exit helper; exception servicing continues independently, even after renderer budget exhausted. |

Dumps use dynamically loaded **system-directory** DbgHelp, flags `0x1860`: indirect referenced memory, unloaded modules, full-memory region metadata and thread information, plus normal minidump streams. Not full heap/VRAM dumps; file size depends on target state. At most four dump attempts/session (three renderer + one exception); leave free disk space. Dump API success, flush, nontrivial length and successful file close required before any termination. Failed output removed when possible; process left intact. Duplicate/cooldown records skipped, not queued for automatic retries; retry needs distinct later record after cooldown. One pending candidate only; simultaneous records coalesced. A successful dump whose dialog disappears remains evidence without terminating target or disabling monitoring.

First-chance records use fixed static storage + Win32 calls; no STL, Python, engine logging, symbol resolution, game-heap allocation or DbgHelp inside exception handler. Handler preserves original context/search and last-error value. No `SetUnhandledExceptionFilter` replacement: native unhandled AV covered by first-chance candidate capture; host filter still executes. Unhandled C++/other exception codes, later AVs after first candidate, stack exhaustion, fail-fast, forced termination and exceptions before initialization may have no dump. Handler teardown occurs in `CvGlobals::uninit`, outside loader lock. Callback acquires nonwaiting busy slot, then atomically checks closing before resource access. Shutdown closes admission permanently, unregisters callback, waits for admitted callback and closes resources.

**Diagnostic DLL stays pinned until process exit.** `GetModuleHandleEx(FROM_ADDRESS | PIN)` protects callback code/static state even when dispatch paused before busy-slot admission. Unregistration/idle alone cannot prove every callback returned. Pin failure disables VEH. This intentionally prevents DLL hot unload/replacement: **restart BTS to switch mods/reload DLL; in-process reinitialization does not restart diagnostics.** Controlled real DLL test pauses callback before admission, shuts down, calls `FreeLibrary`, resumes callback and checks no post-shutdown I/O plus preserved last error/search. Not a guarantee that arbitrary Civ4 mod switching is supported; use fresh process.

Helper opens one PID, compares exact process creation time, retains that process handle through capture/termination and exits on target exit or DLL shutdown. No PID reuse/reopen, no broad process enumeration/termination, no inherited host handles. System module names/offsets available in dump; matching DLL PDB resolves mod symbols. Closed-source EXE/Gamebryo functions need unavailable vendor symbols.

Shared app.log cannot prove writer identity. Matching visible `ERROR` dialog owned by target PID is corroboration, not absolute causality; unrelated simultaneous ERROR dialogs remain ambiguous. Another process's ERROR window does not authorize termination. Without corroboration within two seconds, helper records ambiguity and continues monitoring without dump/termination. Localized/custom-drawn error dialogs therefore need manual closure. Unlogged dialogs cannot safely trigger capture.

Tail safety: existing bytes skipped, complete lines only, 2048-byte line bound, file identity checked, shrink detected, previous 64 bytes checked to detect truncate/regrow rewrites. Polling cannot detect every rewrite preserving identity/length/anchor, nor records written then removed between polls. No claim otherwise.

**Privacy:** dumps, raw stacks and paths may contain save/player data or other process secrets. Keep local; review before sharing.

