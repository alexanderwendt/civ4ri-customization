"""Regression: a shared-log event or transient failure must not kill monitoring."""
import ctypes, pathlib, subprocess, time
from ctypes import wintypes as W
ROOT=pathlib.Path(__file__).resolve().parents[1]
K=ctypes.WinDLL('kernel32',use_last_error=True)
K.OpenProcess.restype=W.HANDLE; K.OpenEventW.restype=W.HANDLE
K.OpenEventW.argtypes=[W.DWORD,W.BOOL,W.LPCWSTR]
K.GetProcessTimes.argtypes=[W.HANDLE]+[ctypes.POINTER(W.FILETIME)]*4
K.SetEvent.argtypes=[W.HANDLE]; K.CloseHandle.argtypes=[W.HANDLE]
def wait(fn,seconds=15):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        if fn(): return
        time.sleep(.05)
    assert fn(),'expected condition timed out'
def line(number): return ('[%d.000] ERR: Out of VRAM - file:NiDX9VBManager.cpp, line:1019\n'%number).encode()
for case in ['ambiguous-then-target','failure-then-retry']:
    work=ROOT/'tests/work'/('%s-%d'%(case,time.time_ns())); work.mkdir(parents=True)
    log=work/'app.log'; log.write_bytes(b'initial\n'); out=work/'output'; out.mkdir()
    target=subprocess.Popen([str(ROOT/'tests/child.exe')]+(['hidden'] if case.startswith('ambiguous') else []))
    other=subprocess.Popen([str(ROOT/'tests/child.exe')])
    h=K.OpenProcess(0x1000,False,target.pid); stamp=[W.FILETIME() for _ in range(4)]
    assert K.GetProcessTimes(h,*map(ctypes.byref,stamp)); K.CloseHandle(h)
    t=stamp[0]
    if case.startswith('failure'): (out/'renderer.dmp').mkdir()
    helper=subprocess.Popen([str(ROOT/'RiCrashCapture.exe'),str(target.pid),str(t.dwHighDateTime),str(t.dwLowDateTime),str(log),str(out)])
    def text(): return (out/'helper.log').read_text() if (out/'helper.log').exists() else ''
    def append(n):
        with log.open('ab') as f: f.write(line(n))
    try:
        wait(lambda:'watching' in text()); append(1)
        wait(lambda:('log ownership ambiguous' if case.startswith('ambiguous') else 'dump failed') in text())
        time.sleep(.2)
        assert helper.poll() is None,'monitor lost after unrelated event/output failure'
        assert target.poll() is None and other.poll() is None
        if case.startswith('ambiguous'):
            event=K.OpenEventW(2,False,'Local\\RiTest-%d-dialog'%target.pid); assert event
            assert K.SetEvent(event); K.CloseHandle(event); time.sleep(.2)
            expected=out/'renderer.dmp'
        else:
            for i in range(100): append(1)
            time.sleep(.5); assert text().count('dump failed')==1,'retry storm'
            (out/'renderer.dmp').rmdir(); time.sleep(10.1)
            expected=out/'renderer-2.dmp'
        append(2); target.wait(15)
        assert expected.read_bytes()[:4]==b'MDMP' and other.poll() is None
        helper.wait(10); print('PASS',case,flush=True)
    finally:
        for p in [target,other,helper]:
            if p.poll() is None: p.terminate(); p.wait()
