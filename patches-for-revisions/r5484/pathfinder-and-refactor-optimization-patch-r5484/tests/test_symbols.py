"""Actual CvPlot fragments + VC++2003 STL; allocation/engine fault injection."""
from pathlib import Path
import subprocess
import sys
HERE=Path(__file__).resolve().parents[1]
BASE=HERE/'tests/references/diagnostics'
REL=Path('source/GameCore/CvGameCoreDLL/CvPlot.cpp')
TK=Path('D:/110m_Programme_Special_AN517-41/civ4coredll-deps')

def run(name, source):
    text=source.read_text(encoding='cp1252'); parts=[]
    for sig in ['CvSymbol* CvPlot::addSymbol()', 'void CvPlot::deleteAllSymbols()', 'int CvPlot::getNumSymbols() const', 'CvSymbol* CvPlot::getSymbol(int iID) const', 'void CvPlot::updateSymbols()']:
        start=text.index(sig); parts.append(text[start:text.index('\n}',start)+2])
    work=HERE/'tests/symbols'; work.mkdir(exist_ok=True)
    (work/(name+'.cpp')).write_text((HERE/'tests/symbols_test.cpp.in').read_text().replace('// ACTUAL_SOURCE','\n'.join(parts)))
    command=[str(TK/'Microsoft Visual C++ Toolkit 2003/bin/cl.exe'),'/nologo','/EHsc','/MD','/O2','/I'+str(TK/'Microsoft Visual C++ Toolkit 2003/include'),name+'.cpp','/Fe'+name+'.exe','/link','/LIBPATH:'+str(TK/'Microsoft Visual C++ Toolkit 2003/lib'),'/LIBPATH:'+str(TK/'Microsoft Platform SDK/Lib')]
    build=subprocess.run(command,cwd=work,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
    (HERE/'logs'/('symbols-'+name+'-compile.log')).write_text(build.stdout)
    assert build.returncode==0,build.stdout
    test=subprocess.run([str(work/(name+'.exe'))],cwd=work,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
    (HERE/'logs'/('symbols-'+name+'.log')).write_text(test.stdout)
    print(name+':\n'+test.stdout)
    return test

baseline=run('baseline',BASE/'CvPlot.cpp')
assert baseline.returncode==1 and 'FAIL orphan=1' in baseline.stdout,baseline.stdout
if '--red-only' not in sys.argv:
    fixed=run('fixed',HERE/REL)
    assert fixed.returncode==0,fixed.stdout
    assert baseline.stdout.split('SUCCESS_TRACE ')[1].splitlines()[0]==fixed.stdout.split('SUCCESS_TRACE ')[1].splitlines()[0]
    print('PASS baseline red / fixed green; successful engine trace + capacity sequence equal')
