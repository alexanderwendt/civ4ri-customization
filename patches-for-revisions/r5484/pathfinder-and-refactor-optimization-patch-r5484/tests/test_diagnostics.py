import os, pathlib, subprocess, time, struct
root = pathlib.Path(__file__).resolve().parents[1]
assert (root/'RiDiagnosticsTest.exe').exists(), 'diagnostic recorder not implemented'
for case in ['cpp', 'handled', 'unhandled', 'telemetry', 'failure-exception', 'budget-exception']:
    work = root/'tests'/'work'/('exception-'+case+'-'+str(time.time_ns())); work.mkdir(parents=True)
    log=work/'app.log'; log.write_bytes(b'initial\n')
    env = dict(os.environ, RI_DIAGNOSTICS_DIR=str(work), RI_DIAGNOSTICS_LOG=str(log))
    p = subprocess.run([str(root/'RiDiagnosticsTest.exe'),case],env=env,timeout=60)
    assert p.returncode == (37 if case=='unhandled' else 0), (case,p.returncode)
    session = next(p for p in work.iterdir() if p.is_dir())
    if case=='telemetry':
        rows=(session/'telemetry.log').read_bytes()
        assert len(rows)==4096*256 and b'sample=4100 ' in rows and b'evictions=4100 ' in rows
        assert b'memOK=1' in rows and b'paged=10 capacity=20' in rows
        print('PASS telemetry: 4101 actual VA/memory samples, 1 MiB ring bound',flush=True)
        continue
    assert (session/'telemetry.log').stat().st_size == 256
    records=(session/'exceptions.bin').read_bytes(); assert struct.unpack_from('<I',records)[0]==0x52494431
    if case=='cpp':
        assert not (session/'exception.dmp').exists(), 'handled C++ exception must not trigger dump or termination'
        assert len(records) == 32 * 1328, len(records)
    else:
        dump=(session/'exception.dmp').read_bytes(); assert dump[:4]==b'MDMP'
        streams, offset=struct.unpack_from('<II',dump,8)
        entries=[struct.unpack_from('<III',dump,offset+i*12) for i in range(streams)]
        exception=next(x for x in entries if x[0]==6)
        assert struct.unpack_from('<I',dump,exception[2]+8)[0]==0xC0000005
        context_size, context_rva=struct.unpack_from('<II',dump,exception[2]+160)
        fatal=(session/'fatal.bin').read_bytes()
        assert context_size>=204
        assert struct.unpack_from('<I',dump,context_rva+184)==struct.unpack_from('<I',fatal,284), 'dump EIP must be original pre-unwind EIP'
        assert struct.unpack_from('<I',dump,exception[2])==struct.unpack_from('<I',fatal,4), 'original failing thread preserved'
        if case.endswith('-exception'):
            status=(session/'helper.log').read_text()
            assert status.count('dump failed: create output')==(3 if case=='budget-exception' else 1),status
            assert not (session/'renderer-4.dmp').exists(), 'renderer attempt budget exceeded'
    print('PASS',case,'host behavior preserved, context and bounds verified',flush=True)
