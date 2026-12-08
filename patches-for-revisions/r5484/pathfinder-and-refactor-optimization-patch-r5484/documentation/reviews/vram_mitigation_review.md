# Independent final mitigation review

## Verdict

**Spec: APPROVE. Quality: APPROVE. No blockers found within requested symbol-only scope.** Approval covers source/package hardening; not live-game equivalence certification or proven VRAM-root-cause repair.

Reviewed `temp/Combined_Solution_r5484_mitigated` against final diagnostics baseline, mitigation plan/investigation, README, report, patch, staged source/callers, installed VC++2003 STL, tests, logs and manifests. Read-only except this report; no subagents/source edits/deployment.

## Source / exception contract

- Only production delta: staged `CvPlot.cpp:9471-9486`, `addSymbol()` preallocation. Independent byte comparison excludes that function only: every remaining source byte matches baseline. Headers, serializers, member layout, diagnostics and callers unchanged; staged/build source matches.
- `CvPlot.h:733`: default `std::vector<CvSymbol*>`, no custom allocator. Installed STL `vector:578-584,807-823` confirms push_back growth policy: 50%, minimum size+1, max-size fallback. Patch mirrors actual single-value insertion policy.
- Bounds valid for x86 pointer allocator: `xmemory:155-158` gives max_size = 0x3fffffff. `size()+1` remains representable even at maximum; subtraction/growth guard prevents overflow. At maximum, reserve rejects oversized request before engine call (`vector:427-453`). No wraparound-to-zero hole. Extreme bound established by source reasoning, not huge allocation test.
- After successful reserve, pointer copy/default allocator construction cannot throw a C++ exception; no-growth push_back allocates nothing. Requires no reentrant/concurrent mutation of this plot's vector during opaque `createSymbol()`. Existing source usage supports assumption, engine internals cannot prove it. Documented limitation, not newly claimed protection.
- Reserve failure propagates before create; existing entries/size/capacity retained. Engine throw after reserve can retain larger capacity. If both operations would fail, allocation now wins. Documentation/tests acknowledge changed failure ordering; no claim of identical exceptional behavior.
- Sole add caller remains `updateSymbols():1031`. Actual create/yield/init/display/visibility-dispatch sequence unchanged on success. Plot update/setup/paging callers, map loop, city reveal and map-update game callers unchanged. Existing cleanup at update/uninit/graphics teardown retains ownership; unused erase-only deleteSymbol untouched.

## Verification evidence

Fresh read-only checks performed:

- Executed package verifier's assertion-only prefix, stopping before output-writing statements: 1,178 baseline files intact; only addSymbol differs; matching build inputs; 107 clean Release objects; PE32/x86/LARGEADDRESSAWARE; 1,418 exports unchanged; DLL/PDB RSDS match (age 106).
- Approved crash helper executable, PDB, source and build script byte-identical; helper PDB identity matched. No capture-suite rerun.
- Exact final artifact manifest file-set/hash verification: **1,243 files**, including current docs; only manifest itself excluded.
- Reconstructed expected generated symbol harness from actual baseline/final add/get/delete/update function bodies; exact equality with archived generated C++. Tests execute extracted functions, not mirrored implementations.
- Reran existing baseline/fixed symbol executables without writing artifacts: expected red exit 1 / green exit 0; output exactly matches recorded logs. Baseline orphan reproduced empty/full; fixed allocation failure precedes engine call. Growth/no-growth engine exceptions, retry, no-growth allocation-free insertion, existing contents, repeated cleanup and dual-failure order covered. Successful trace includes exact events/capacity sequence and 100 pointer-order checks. Display/visibility implementations are stubs: dispatch equivalence, not rendered-pixel proof.

Reviewed existing clean/precompile/build evidence: full compile/link, no warning/error lines in final build. Reviewed nine inherited boundary/domain/pager cases, propagation comparisons and real-save boundary roundtrip/144 dimension checks. These inherited suites were not rerun during review.

Pinned final identities verified:

```text
CvGameCoreDLL.dll ceecb0e9767107e95396fa3767dfc4220568d7dd77de4b36914cb8ad482bb64a
CvGameCoreDLL.pdb 6786e44568b7932feb1eab396580e7f4dc25304085636192b5f477b8aa0cb772
```

## Rejected experiment / documentation

`setCombatUnitDomainCount():9921-9952` byte-exact diagnostic baseline: absent-zero guard and retained rows preserved. Archived experiment log confirms 20,000 backtracks: 4 → 40,000 allocations, plus new revisit bad_alloc sites. Reclamation correctly rejected. Root README/report/patch describe symbol-only shipping scope; archived candidate binaries/docs clearly marked historical, not deployment artifacts. No shipped RAM-saving claim.

Plan checkboxes and bundle's “parent review pending” text remain pre-review workflow status. This external report supplies independent verdict; any later bundle doc edit requires manifest reseal.

## Runtime gaps / limits

No live BTS same-save reproduction, screenshot/gameplay checksum comparison, GPU budget/resource traces, FPS or fragmentation measurement. No fresh rebuild; reviewed pinned clean-build evidence and identities. Opaque engine reentrancy/internal creation failures remain unverified. Successful DLL-side graphics calls/save representation preserved; live visual/functionality proof remains outstanding.

No established fix for `NiDX9VBManager.cpp:1019`; normal-session savings may be zero. Approved helper still may terminate game after qualifying successful capture, losing unsaved progress; diagnostic DLL pinning still requires process restart. Unchanged approved capture suite deliberately not rerun.
