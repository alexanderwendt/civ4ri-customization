import os, pathlib, subprocess, time
root=pathlib.Path(__file__).resolve().parents[1]
host=pathlib.Path(os.environ.get('RI_LIFECYCLE_HOST',str(root/'RiLifecycleHost.exe')))
failed=[]
for case in ['admission','unload']:
    work=root/'tests/work'/('lifecycle-'+case+'-'+str(time.time_ns())); work.mkdir(parents=True)
    log=work/'app.log'; log.write_bytes(b'initial\n')
    env=dict(os.environ,RI_DIAGNOSTICS_DIR=str(work),RI_DIAGNOSTICS_LOG=str(log))
    p=subprocess.run([str(host)]+(['no-unload'] if case=='admission' else []),cwd=host.parent,env=env,timeout=20,capture_output=True,text=True)
    print(case,'exit',p.returncode,p.stdout.strip(),flush=True)
    if p.returncode: failed.append(case)
assert not failed, 'lifecycle regression: '+', '.join(failed)
