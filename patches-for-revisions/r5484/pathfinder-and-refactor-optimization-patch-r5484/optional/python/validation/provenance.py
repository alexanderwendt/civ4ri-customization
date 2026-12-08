"""Python 3 host tooling only. Record once, then verify immutable inputs/output."""
import difflib
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
BASE = (HERE / '../baseline').resolve()
OVERLAY = (HERE / '../overlay/Assets/Python').resolve()
FILES = ['Components/Contrib/MonkeyTools.py', 'CvEventManager.py',
         'Components/BarbCiv.py', 'Components/SlaveryRebellion.py']

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def inventory(root):
    return {p.relative_to(root).as_posix(): sha(p)
            for p in sorted(root.rglob('*')) if p.is_file()}

def patch():
    result = []
    for rel in FILES:
        old = (BASE / rel).read_bytes().decode('ascii').splitlines(True)
        new = (OVERLAY / rel).read_bytes().decode('ascii').splitlines(True)
        result.extend(difflib.unified_diff(
            [line.rstrip('\r\n') + '\n' for line in old],
            [line.rstrip('\r\n') + '\n' for line in new],
            'a/Assets/Python/' + rel, 'b/Assets/Python/' + rel))
    return ''.join(result).encode('ascii')

def main():
    manifest = HERE / 'sha256.json'
    current = {'baseline_tree': inventory(BASE), 'overlay': inventory(OVERLAY)}
    assert sorted(current['overlay']) == sorted(FILES), 'Overlay must contain exactly four files'
    if '--record' in sys.argv:
        assert not manifest.exists(), 'Refusing to replace recorded provenance'
        manifest.write_text(json.dumps(current, indent=2, sort_keys=True) + '\n', encoding='ascii')
        (HERE / 'python-r5484.patch').write_bytes(patch())
    else:
        expected = json.loads(manifest.read_text(encoding='ascii'))
        expected['baseline_tree'] = {name: expected['baseline_tree'][name] for name in FILES}
        assert current == expected, 'Baseline or overlay hash mismatch'
        assert (HERE / 'python-r5484.patch').read_bytes() == patch(), 'Patch mismatch'
        if '--target' in sys.argv:
            target = Path(sys.argv[sys.argv.index('--target') + 1])
            for rel in FILES:
                assert sha(target / rel) == expected['baseline_tree'][rel], 'Target differs from r5484: ' + rel
            print('PASS: target contains exact original r5484 files (read-only check)')
    for rel in FILES:
        old, new = (BASE / rel).read_bytes(), (OVERLAY / rel).read_bytes()
        # Exact preservation of every unchanged line, including legacy line endings.
        a, b = old.splitlines(True), new.splitlines(True)
        matcher = difflib.SequenceMatcher(None, [x.rstrip(b'\r\n') for x in a],
                                          [x.rstrip(b'\r\n') for x in b], autojunk=False)
        for tag, i, j, k, l in matcher.get_opcodes():
            if tag == 'equal':
                assert a[i:j] == b[k:l], 'Unchanged bytes altered: ' + rel
            elif tag in ('insert', 'replace'):
                assert all(x.endswith(b'\r\n') for x in b[k:l]), 'New lines must use CRLF'
        print(rel + '\n  original ' + current['baseline_tree'][rel] +
              '\n  modified ' + current['overlay'][rel])
    print('PASS: %d immutable baseline files; four overlay files; patch and byte/CRLF guards' %
          len(current['baseline_tree']))

if __name__ == '__main__':
    main()
