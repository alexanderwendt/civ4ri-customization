"""Prove renderer acceptance test fails if production matcher is disabled."""
import os, pathlib, subprocess
root=pathlib.Path(__file__).resolve().parents[1]
source=(root/'source/Tools/RiCrashCapture/RiCrashCapture.cpp').read_text()
needle='return digit && strncmp'
assert source.count(needle)==1
(root/'tests'/'mutant.cpp').write_text(source.replace(needle,'return false && digit && strncmp'))
deps=pathlib.Path('D:/110m_Programme_Special_AN517-41/civ4coredll-deps')
tool=deps/'Microsoft Visual C++ Toolkit 2003'; sdk=deps/'Microsoft Platform SDK'
env=dict(os.environ, INCLUDE=str(tool/'include')+';'+str(sdk/'Include'), LIB=str(tool/'lib')+';'+str(sdk/'Lib'))
with (root/'logs'/'mutation-build.log').open('w') as log:
    subprocess.run([str(tool/'bin'/'cl.exe'),'/nologo','/O2','/MT','/EHsc','/Ibuild/include', 'tests/mutant.cpp','/Fetests/mutant.exe','/Fotests/mutant.obj','/link','kernel32.lib','user32.lib'],cwd=root,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
env['RI_TEST_HELPER']=str(root/'tests'/'mutant.exe')
with (root/'logs'/'mutation-red.log').open('w') as log:
    result=subprocess.run(['python','tests/test_capture.py'],cwd=root,env=env,stdout=log,stderr=subprocess.STDOUT)
assert result.returncode!=0, 'disabled renderer matcher escaped regression test'
assert 'TimeoutExpired' in (root/'logs'/'mutation-red.log').read_text()
print('PASS: actual child-process capture test rejects disabled renderer matcher')
