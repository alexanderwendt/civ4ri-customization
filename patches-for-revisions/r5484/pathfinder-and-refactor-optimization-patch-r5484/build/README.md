# Build instructions

Run in a **working copy** after verifying pristine distribution. Windows + Git Bash + Python 3; original VC++ Toolkit 2003, Microsoft Platform SDK, Civ4 Boost/Python headers/libs and fastdep required. Not redistributed.

Machine-local dependency root: `D:/110m_Programme_Special_AN517-41/civ4coredll-deps`. Set local paths in `build/Makefile.settings.mk`, both shell scripts, and `deps`/`TK` constants in test runners if relocating. `ASSETS_DIR` stays empty; command-line override also prevents installed-DLL copy. Do not use legacy IDE project deploy targets.

From package root:

```bash
bash build/build_release.sh
# Optional compiler preparation only; does NOT execute popup/capture tests:
bash build/build_helper_tests.sh > logs/helper-build.log 2>&1
```

DLL build copies complete packaged source to `build/work`, overlays reviewed `build/Makefile` and settings, runs clean/precompile/build. Reviewed Makefile uses `/Oy-` (frame pointers); untouched source-tree Makefile has `/Oy`. This one build-only difference is intentional, not gameplay code. Output: `build/work/Release/CvGameCoreDLL.dll`, `build/work/Obj/Win32/Release/CvGameCoreDLL.pdb`; logs under `logs/`. Root pinned DLL remains unchanged.

Helper build output: `build/helper/RiCrashCapture.exe` + matching PDB. Root approved helper unchanged. Header copied under `build/include/stage/realism/bts/trunk/mod/GameCore/CvGameCoreDLL` solely to satisfy unchanged helper source's original include. Test fixtures generated in root/tests as historical runners require; **never installation files**.

Scripts syntax-checked during packaging, not executed as fresh builds. Original reviewed clean compile/link and helper evidence historical. Rebuilding can change hashes/PDB identity; do not expect bit-reproducibility or use old PDB with new binary. Do not reseal original release manifest over rebuilt output.
