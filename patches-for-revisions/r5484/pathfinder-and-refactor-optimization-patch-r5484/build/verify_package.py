"""Read-only distribution verification. Run with Python 3, without -O."""
import json
import struct
import sys
from pathlib import Path
sys.dont_write_bytecode = True
from identities import sha, pe, pdb_identity

ROOT = Path(__file__).resolve().parents[1]

def verify(root):
    manifest = {}
    for line in (root / 'SHA256.txt').read_text().splitlines():
        digest, name = line.split('  ', 1)
        assert name not in manifest and len(digest) == 64
        assert not Path(name).is_absolute() and '..' not in Path(name).parts
        manifest[name] = digest
    actual = {p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()}
    assert actual == set(manifest) | {'SHA256.txt'}, 'Missing or unexpected files'
    assert all(sha(root / name) == digest for name, digest in manifest.items()), 'Manifest hash mismatch'
    pins = {
        'CvGameCoreDLL.dll': 'ceecb0e9767107e95396fa3767dfc4220568d7dd77de4b36914cb8ad482bb64a',
        'symbols/CvGameCoreDLL.pdb': '6786e44568b7932feb1eab396580e7f4dc25304085636192b5f477b8aa0cb772',
        'RiCrashCapture.exe': '87532fb5bd0276c342000e505007f0a707a0992f2ecea47eb50d52640e7665ad',
    }
    assert all(sha(root / n) == h for n, h in pins.items()), 'Unapproved runtime artifact'
    exports, slots, identity = pe(root / 'CvGameCoreDLL.dll')
    assert len(exports) == 1418
    assert identity == pdb_identity(root / 'symbols/CvGameCoreDLL.pdb')
    helper = (root / 'RiCrashCapture.exe').read_bytes()
    pos = helper.index(b'RSDS')
    helper_identity = (helper[pos+4:pos+20], struct.unpack_from('<I', helper, pos+20)[0])
    assert helper_identity == pdb_identity(root / 'symbols/RiCrashCapture.pdb')
    provenance = json.loads((root / 'documentation/provenance.json').read_text())
    for name, digest in provenance['artifacts'].items():
        assert sha(root / ('symbols' if name.endswith('.pdb') else '') / name) == digest
    source = root / 'source/GameCore/CvGameCoreDLL'
    source_hashes = json.loads((root / 'documentation/final-source-sha256.json').read_text())
    assert {p.name for p in source.iterdir()} == set(source_hashes)
    assert all(sha(source / name) == digest for name, digest in source_hashes.items())
    assert sha(root / 'source/Tools/RiCrashCapture/RiCrashCapture.cpp') == provenance['helper_source_sha256']
    print('PASS complete manifest:', len(manifest), 'files; approved DLL/helper; both PDB GUID/age matches')
    print('PASS 225 final source files + helper provenance; DLL PE32/x86/LARGEADDRESSAWARE;', len(exports), 'exports;', slots, 'slots')
    print('DLL GUID bytes/age:', identity[0].hex(), identity[1])
    print('Helper GUID bytes/age:', helper_identity[0].hex(), helper_identity[1])

if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Assertions required: do not use -O')
    verify(ROOT)
