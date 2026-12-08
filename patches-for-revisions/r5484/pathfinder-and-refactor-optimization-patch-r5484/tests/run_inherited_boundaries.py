"""Compile exact staged function fragments with VC++ 2003; no game installation needed."""
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
BUNDLE = HERE.parent
BASE = HERE / 'references/savefix'
STAGE = BUNDLE / 'source/GameCore/CvGameCoreDLL'
SOURCE = BASE if '--baseline' in sys.argv else STAGE
TAG = 'red' if SOURCE == BASE else 'green'

def method(text, signature):
    start = text.index(signature)
    return text[start:text.index('\n}', start) + 2]

plot = (SOURCE / 'CvPlot.cpp').read_text()
oldplot = (BASE / 'CvPlot.cpp').read_text()
pager = plot[plot.index('typedef struct\n{\n\tCvPlot*'):plot.index('// RI FIX 8 BEGIN')]
pager += plot[plot.index('static bool bFoundEvictable'):plot.index('bool CvPlot::shouldHaveFullGraphics')]
domain = '\n'.join(method(plot, s) for s in [
    'unsigned short CvPlot::getCombatUnitDomainCount', 'void CvPlot::setCombatUnitDomainCount'])
legacy = '\n'.join(method(oldplot, s) for s in [
    'unsigned short CvPlot::getCombatUnitDomainCount', 'void CvPlot::setCombatUnitDomainCount']).replace('CvPlot::', 'LegacyPlot::')
route = method((SOURCE / 'CvCityAI.cpp').read_text(), 'void CvCityAI::AI_updateRouteToCity')
oldroute = method((BASE / 'CvCityAI.cpp').read_text(), 'void CvCityAI::AI_updateRouteToCity').replace('AI_updateRouteToCity()', 'oldUpdate()')
template = (HERE / 'fragments_test.cpp.in').read_text()
template = template.replace('/*PAGER*/', 'void RiDiagnosticsPager(int,int,unsigned long) {}\n/*PAGER*/')
serial = []
for action in ['read', 'write']:
    body = method(plot, 'void CvPlot::' + action + '(')
    start = body.rindex('// MOD - START - Congestion')
    body = body[start:body.index('// MOD - END - Congestion', start)]
    serial.append('void CvPlot::' + action + 'Domain(Stream* pStream) {\nbyte iSmallCount, iSmallCount2;\n' + body + '\n}')
template = template.replace('/*SERIAL*/', '\n'.join(serial))
for key, value in [('PAGER', pager), ('DOMAIN', domain), ('LEGACY', legacy), ('ROUTE', route), ('OLDROUTE', oldroute)]:
    template = template.replace('/*' + key + '*/', value)
cpp = HERE / ('fragments_' + TAG + '.cpp')
cpp.write_text(template)
deps = Path('D:/110m_Programme_Special_AN517-41/civ4coredll-deps')
tk = deps / 'Microsoft Visual C++ Toolkit 2003'
exe = HERE / ('fragments_' + TAG + '.exe')
cmd = [str(tk / 'bin/cl.exe'), '/nologo', '/EHsc', '/MD', '/O2', '/I' + str(tk / 'include'),
       str(cpp), '/Fe' + str(exe), '/Fo' + str(HERE / ('fragments_' + TAG + '.obj')), '/link',
       '/LIBPATH:' + str(tk / 'lib'), '/LIBPATH:' + str(deps / 'Microsoft Platform SDK/Lib')]
cases = ['initialize', 'boundary', 'sparse', 'retry', 'failure', 'limit', 'domain', 'route', 'stress']
expected_red = {'initialize', 'boundary', 'sparse', 'retry', 'failure', 'limit', 'domain', 'route'}
logpath = BUNDLE / 'logs' / ('fragments-' + TAG + '.log')
with logpath.open('w') as log:
    log.write(subprocess.list2cmdline(cmd) + '\n'); log.flush()
    subprocess.run(cmd, cwd=HERE, stdout=log, stderr=subprocess.STDOUT, check=True)
    failures = []
    for case in cases:
        if TAG == 'red' and case == 'stress':
            continue  # Broken baseline initialization makes stress unsafe, not informative.
        result = subprocess.run([str(exe), case], cwd=HERE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        line = '%s exit=%s %s' % (case, result.returncode, result.stdout.decode(errors='replace'))
        log.write(line); log.flush(); print(line, end='')
        expected = result.returncode != 0 if TAG == 'red' and case in expected_red else result.returncode == 0
        if not expected:
            failures.append(case)
    if failures:
        raise SystemExit('Unexpected results: ' + ', '.join(failures))
print('Expected ' + TAG + ' results confirmed; ' + str(logpath))
