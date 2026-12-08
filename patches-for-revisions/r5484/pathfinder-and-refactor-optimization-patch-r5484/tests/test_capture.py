"""Real Windows process tests; all output stays in this bundle's tests/work."""
import ctypes, os, pathlib, subprocess, sys, time
from ctypes import wintypes as W
ROOT = pathlib.Path(__file__).resolve().parents[1]
K = ctypes.WinDLL('kernel32', use_last_error=True)
K.OpenProcess.restype = W.HANDLE
K.GetProcessTimes.argtypes = [W.HANDLE] + [ctypes.POINTER(W.FILETIME)] * 4
K.CloseHandle.argtypes = [W.HANDLE]
ERROR = b'[431820.813] ERR: Out of VRAM - file:\\main\\Civilization4\\SDKs\\Gamebryo2_0\\CoreLibs\\NiDX9Renderer\\NiDX9VBManager.cpp, line:1019\n'
def wait_for(fn, timeout=12):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if fn(): return
        time.sleep(.05)
    assert fn(), 'timed out waiting for expected behavior'
def run(case):
    work = ROOT / 'tests' / 'work' / (case + '-' + str(time.time_ns()))
    work.mkdir(parents=True)
    log = work / 'app.log'
    log.write_bytes(ERROR if case == 'stale' else b'old session\n')
    if case == 'missing': log.unlink()
    if case == 'partial-baseline': log.write_bytes(b'old session without newline')
    child = subprocess.Popen([str(ROOT/'tests'/'child.exe')] + (['no-dialog'] if case == 'ambiguous' else []))
    other = subprocess.Popen([str(ROOT/'tests'/'child.exe')]) if case == 'ambiguous' else None
    h = K.OpenProcess(0x1000, False, child.pid)
    times = [W.FILETIME() for _ in range(4)]
    assert K.GetProcessTimes(h, *[ctypes.byref(t) for t in times])
    K.CloseHandle(h)
    stamp = times[0]
    out = work / 'output'; out.mkdir()
    if case == 'failure': (out / 'renderer.dmp').mkdir()
    helper = subprocess.Popen([os.environ.get('RI_TEST_HELPER', str(ROOT/'RiCrashCapture.exe')), str(child.pid), str(stamp.dwHighDateTime), str(stamp.dwLowDateTime + (1 if case == 'identity' else 0)), str(log), str(out)])
    status = out/'helper.log'
    def text(): return status.read_text(errors='replace') if status.exists() else ''
    try:
        if case == 'identity':
            helper.wait(10); assert helper.returncode != 0; assert child.poll() is None
            assert 'identity' in text(); return
        if case == 'missing':
            wait_for(lambda: 'log unavailable' in text()); log.write_bytes(b'new session\n')
        wait_for(lambda: 'watching' in text())
        if case == 'partial-baseline':
            with log.open('ab') as f: f.write(ERROR)
            time.sleep(.6); assert child.poll() is None; assert not (out/'renderer.dmp').exists()
        if case in ('stale', 'nonmatching'):
            with log.open('ab') as f: f.write(b'prefix ERR: Out of VRAM\n[1] ERR: Out of VRAMish\n')
            time.sleep(.7); assert child.poll() is None; assert not (out/'renderer.dmp').exists()
        elif case in ('rotation', 'truncate', 'rewrite'):
            if case == 'rotation': log.rename(work/'old.log')
            log.write_bytes((ERROR+b'padding\n'*20) if case in ('rotation','rewrite') else b'x\n')
            wait_for(lambda: 'rebased' in text())
            time.sleep(.6); assert child.poll() is None; assert not (out/'renderer.dmp').exists()
        elif case == 'exit':
            child.terminate(); child.wait(); helper.wait(10); assert 'target exited' in text(); return
        with log.open('ab') as f: f.write(ERROR[:30]); f.flush()
        time.sleep(.3); assert child.poll() is None
        with log.open('ab') as f: f.write(ERROR[30:])
        if case == 'failure':
            wait_for(lambda: 'dump failed' in text())
            assert child.poll() is None and helper.poll() is None
        elif case == 'ambiguous':
            wait_for(lambda: 'log ownership ambiguous' in text())
            assert child.poll() is None and helper.poll() is None
            assert not (out/'renderer.dmp').exists()
        else:
            helper.wait(20)
            child.wait(10); assert (out/'renderer.dmp').read_bytes()[:4] == b'MDMP'
            assert 'dump complete' in text() and 'terminated' in text()
    finally:
        if child.poll() is None: child.terminate(); child.wait()
        if helper.poll() is None: helper.terminate(); helper.wait()
        if other and other.poll() is None: other.terminate(); other.wait()
assert (ROOT/'RiCrashCapture.exe').exists(), 'renderer capture helper not implemented'
for case in ['success', 'stale', 'nonmatching', 'truncate', 'rotation', 'rewrite', 'failure', 'exit', 'identity', 'ambiguous', 'missing', 'partial-baseline']:
    run(case); print('PASS', case, flush=True)
