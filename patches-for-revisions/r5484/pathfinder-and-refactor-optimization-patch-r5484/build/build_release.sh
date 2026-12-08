#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
# Work only in this bundle; never copy a DLL into installed Assets.
mkdir -p build/work/Obj/Win32/Release build/work/Release logs
cp source/GameCore/CvGameCoreDLL/* build/work/
cp build/Makefile build/work/
cp build/Makefile.settings.mk build/work/
cd build/work
export MSYS2_ARG_CONV_EXCL='*'
toolkit='D:/110m_Programme_Special_AN517-41/civ4coredll-deps/Microsoft Visual C++ Toolkit 2003/bin/nmake.exe'
"$toolkit" /NOLOGO /f Makefile TARGET=Release ASSETS_DIR= clean > ../../logs/clean.log 2>&1
"$toolkit" /NOLOGO /f Makefile TARGET=Release ASSETS_DIR= precompile > ../../logs/precompile.log 2>&1
"$toolkit" /NOLOGO /f Makefile TARGET=Release ASSETS_DIR= build > ../../logs/build.log 2>&1
echo 'Built build/work/Release/CvGameCoreDLL.dll; pinned root DLL untouched.'
