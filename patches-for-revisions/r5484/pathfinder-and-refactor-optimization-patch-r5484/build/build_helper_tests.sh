#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export MSYS2_ARG_CONV_EXCL='*'
deps='D:/110m_Programme_Special_AN517-41/civ4coredll-deps'
tool="$deps/Microsoft Visual C++ Toolkit 2003"
sdk="$deps/Microsoft Platform SDK"
export INCLUDE="$tool/include;$sdk/Include"
export LIB="$tool/lib;$sdk/Lib"
mkdir -p build/include/stage/realism/bts/trunk/mod/GameCore/CvGameCoreDLL build/helper logs
# Preserve reviewed helper source bytes, including its historical quoted include.
cp source/GameCore/CvGameCoreDLL/RiDiagnostics.h build/include/stage/realism/bts/trunk/mod/GameCore/CvGameCoreDLL/
"$tool/bin/cl.exe" /nologo /W3 /O2 /MT /Zi /EHsc /Ibuild/include source/Tools/RiCrashCapture/RiCrashCapture.cpp /Febuild/helper/RiCrashCapture.exe /Fobuild/helper/RiCrashCapture.obj /Fdbuild/helper/compile.pdb /link /DEBUG /INCREMENTAL:NO /PDB:build/helper/RiCrashCapture.pdb kernel32.lib user32.lib
"$tool/bin/cl.exe" /nologo /W3 /O2 /MT tests/child.cpp /Fetests/child.exe /Fotests/child.obj /link kernel32.lib user32.lib
"$tool/bin/cl.exe" /nologo /W3 /O2 /MT /Zi /EHsc tests/diagnostics.cpp /FeRiDiagnosticsTest.exe /Fotests/diagnostics.obj /Fdtests/diagnostics-compile.pdb /link /DEBUG /PDB:tests/diagnostics.pdb kernel32.lib user32.lib
"$tool/bin/cl.exe" /nologo /W3 /O2 /MT /EHsc /LD tests/lifecycle.cpp /FeRiLifecycleTest.dll /Fotests/lifecycle.obj /link kernel32.lib user32.lib
"$tool/bin/cl.exe" /nologo /W3 /O2 /MT tests/lifecycle_host.cpp /FeRiLifecycleHost.exe /Fotests/lifecycle_host.obj /link kernel32.lib
echo 'Compiler-only preparation. No dialog suites executed; pinned root helper untouched.'
