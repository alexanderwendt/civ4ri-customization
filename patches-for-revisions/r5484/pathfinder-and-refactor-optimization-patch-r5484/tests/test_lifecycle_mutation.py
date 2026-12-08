"""Re-run controlled race with exactly the reviewed admission/unpinned behavior."""
import os, pathlib, shutil, subprocess
root=pathlib.Path(__file__).resolve().parents[1]
stage=root/'source/GameCore/CvGameCoreDLL'
out=root/'tests/lifecycle-old'; out.mkdir(exist_ok=True)
source=(stage/'RiDiagnosticsImpl.h').read_text()
start=source.index('    if(InterlockedCompareExchange(&riBusy,1,0))')
end=source.index('    DWORD code=',start)
source=source[:start]+'    if(riClosing || InterlockedCompareExchange(&riBusy,1,0)) return EXCEPTION_CONTINUE_SEARCH;\n'+source[end:]
source=source.replace('pin(0x1|0x4,(LPCSTR)&riException,&pinned)','TRUE')
(out/'RiDiagnosticsImpl.h').write_text(source)
shutil.copy2(stage/'RiDiagnostics.h',out/'RiDiagnostics.h')
fixture=(root/'tests/lifecycle.cpp').read_text().replace('../source/GameCore/CvGameCoreDLL/RiDiagnosticsImpl.h','RiDiagnosticsImpl.h')
(out/'lifecycle.cpp').write_text(fixture)
deps=pathlib.Path('D:/110m_Programme_Special_AN517-41/civ4coredll-deps')
tool=deps/'Microsoft Visual C++ Toolkit 2003'; sdk=deps/'Microsoft Platform SDK'
env=dict(os.environ,INCLUDE=str(tool/'include')+';'+str(sdk/'Include'),LIB=str(tool/'lib')+';'+str(sdk/'Lib'))
with (root/'logs/lifecycle-mutation-build.log').open('w') as log:
    subprocess.run([str(tool/'bin/cl.exe'),'/nologo','/O2','/MT','/EHsc','/LD','lifecycle.cpp','/FeRiLifecycleTest.dll','/link','kernel32.lib','user32.lib'],cwd=out,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
shutil.copy2(root/'RiLifecycleHost.exe',out/'RiLifecycleHost.exe')
env['RI_LIFECYCLE_HOST']=str(out/'RiLifecycleHost.exe')
with (root/'logs/lifecycle-red-confirmed.log').open('w') as log:
    result=subprocess.run(['python','tests/test_lifecycle.py'],cwd=root,env=env,stdout=log,stderr=subprocess.STDOUT)
text=(root/'logs/lifecycle-red-confirmed.log').read_text()
assert result.returncode!=0 and 'admission exit 6' in text and 'unload exit 4' in text,text
print('PASS: corrected lifecycle fixture rejects old admission and unpinned code lifetime')
