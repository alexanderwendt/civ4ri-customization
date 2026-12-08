"""Portable runner for the baseline's existing propagation regression template."""
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
BUNDLE = HERE.parent
BASE = HERE / 'references/savefix'
STAGE = BUNDLE / 'source/GameCore/CvGameCoreDLL'
template = (BASE / 'validation/test_propagation.template.ps1').read_text()
prefix = template.split("$prefix=@'\n", 1)[1].split("\n'@", 1)[0]
suffix = template.split("$suffix=@'\n", 1)[1].split("\n'@", 1)[0]
old = (BASE / 'baseline/KmodPathFinder.cpp').read_text()
old = old[old.index('void KmodPathFinder::ForwardPropagate('):].replace('ForwardPropagate', 'Original')
new = (STAGE / 'KmodPathFinder.cpp').read_text()
start = new.index('bool KmodPathFinder::ForwardPropagate(')
new = new[start:new.index('// RI FIX 9 END', start)]
cpp = HERE / 'propagation.cpp'
cpp.write_text(prefix + '\n' + old + '\n' + new + '\n' + suffix)
deps = Path('D:/110m_Programme_Special_AN517-41/civ4coredll-deps')
tk = deps / 'Microsoft Visual C++ Toolkit 2003'
exe = HERE / 'propagation.exe'
command = [str(tk / 'bin/cl.exe'), '/nologo', '/MD', '/EHsc', '/O2', '/I' + str(tk / 'include'),
           '/I' + str(STAGE), str(cpp), '/Fe' + str(exe), '/Fo' + str(HERE / 'propagation.obj'),
           '/link', '/LIBPATH:' + str(tk / 'lib'), '/LIBPATH:' + str(deps / 'Microsoft Platform SDK/Lib')]
logpath = BUNDLE / 'logs/propagation.log'
with logpath.open('w') as log:
    log.write(subprocess.list2cmdline(command) + '\n'); log.flush()
    subprocess.run(command, cwd=HERE, stdout=log, stderr=subprocess.STDOUT, check=True)
    subprocess.run([str(exe)], cwd=HERE, stdout=log, stderr=subprocess.STDOUT, check=True)
print(logpath.read_text())
