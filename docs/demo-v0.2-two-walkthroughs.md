# AVA v0.2 | Two consecutive private rehearsals

24 December 2026 ET. Linux, headless Chromium 143.0.7499.0, PostgreSQL 17.12 and Python 3.12.16. Synthetic requests only. Cost C$0.

**Run 1 passed 5/5. Run 2 passed 5/5.** Each started with an empty lab and reset between cases. All 12 action checkpoints per run returned normal mode and customer confirmed=false. Provider denial left the human approval intact. Only the designated fictional proof step reached internal simulation. The normal API was back before that checkpoint. Each walkthrough ended with cancellation and a clean shutdown.

[Unchanged launcher and order](../demo/README.md) at `b36139894496e6002738be29d88ddfe3127cb991`. Matched all 11 demo files against the private commit. Used the pinned [84 source files](../integration/sources.sha256) and [five Voice inputs](../demo/voice.sha256) from verified exports. No graphical display or required local Git commit objects were available. Headed mode and direct Git loading remain untested. No regression suite, standalone adapter suite, Windows, phone, live integration or deployment was run.

## Sanitized checkpoint output

```text
Walkthrough 1
PASS provider-block pending_approval / approved / approved confirmed=false
PASS correction pending_approval / approved / pending_approval confirmed=false
PASS manual-review-conflict revision_conflict confirmed=false
PASS callback-only pending_review confirmed=false
PASS clean-fixture pending_approval / approved / simulation_only / cancelled confirmed=false
PASS five fresh contexts in walkthrough order, normal API after every step
PASS shutdown exit 0, controller and demo directories absent, ports 56434/8000/8784 released
Walkthrough 2
PASS provider-block pending_approval / approved / approved confirmed=false
PASS correction pending_approval / approved / pending_approval confirmed=false
PASS manual-review-conflict revision_conflict confirmed=false
PASS callback-only pending_review confirmed=false
PASS clean-fixture pending_approval / approved / simulation_only / cancelled confirmed=false
PASS five fresh contexts in walkthrough order, normal API after every step
PASS shutdown exit 0, controller and demo directories absent, ports 56434/8000/8784 released
```

## Repeat both runs

From the pinned repository root, use the [prepared environment](../demo/verification.md) with CHROMIUM_PATH, AVA_PINNED_EXPORT and AVA_DEMO_FIXTURES set. Use a dedicated Linux lab with no other demo running. The following block contains the driver used for each pass. It launches once per pass, checks all returned steps and rereads each final state. The cleanup probe binds only to loopback and releases each socket immediately.

```bash
set -eo pipefail
for run in 1 2; do
  echo "Walkthrough $run"
  python -B - <<'PY'
import subprocess, json, sys
from pathlib import Path
cli=[sys.executable,'-B','demo/ava.py']
def cmd(*args):
    out=json.loads(subprocess.check_output(cli+list(args),timeout=100))
    if out['state']=='ready':
        assert out['confirmed'] is False and out['mode']=='normal'
    return out
p=subprocess.Popen([*cli,'launch'],stdout=subprocess.PIPE,text=True)
try:
    greeting=json.loads(p.stdout.readline())
    runs=set()
    for case,n in [('provider-block',2),('correction',2),('manual-review-conflict',0),('callback-only',0),('clean-fixture',3)]:
        empty=cmd('reset') if runs else cmd('status')
        assert empty['run'] not in runs and not any(empty['counts'].values())
        runs.add(empty['run'])
        data=cmd('run',case,*(['--step'] if n else []))
        status=[]
        for i in range(n+1):
            if i:data=cmd('next')
            r=data['last_result']
            assert r['complete']==(i==n) and r['confirmed'] is False
            status.append(r['status'])
        assert cmd('status')==data
        print('PASS',case,' / '.join(status),'confirmed=false',flush=True)
    assert cmd('shutdown')['state']=='stopped' and p.wait(timeout=15)==0
    print('PASS five fresh contexts in walkthrough order, normal API after every step')
finally:
    if p.poll() is None:
        p.terminate()
        p.wait(40)
PY
  python -B - <<'PY'
import os,socket
from pathlib import Path
assert not Path('/tmp/ava-v02-control-'+str(os.getuid())).exists()
assert not list(Path('/tmp').glob('ava-demo-*'))
for port in [56434,8000,8784]:
    with socket.socket() as s:
        s.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
        s.bind(('127.0.0.1',port))
        s.listen(1)
print('PASS shutdown exit 0, controller and demo directories absent, ports 56434/8000/8784 released')
PY
done
```
