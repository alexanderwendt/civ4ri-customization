from pathlib import Path
import difflib
import hashlib
import json
import struct

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def pe(path):
    b = path.read_bytes()
    u16 = lambda p: struct.unpack_from('<H', b, p)[0]
    u32 = lambda p: struct.unpack_from('<I', b, p)[0]
    h = u32(60)
    assert b[h:h + 4] == b'PE\x00\x00' and u16(h + 4) == 332
    optional = h + 24
    assert u16(optional) == 267 and u16(h + 22) & 8224 == 8224
    sections = []
    for n in range(u16(h + 6)):
        s = optional + u16(h + 20) + 40 * n
        sections.append((u32(s + 12), max(u32(s + 8), u32(s + 16)), u32(s + 20)))

    def raw(rva):
        for va, size, ptr in sections:
            if va <= rva < va + size:
                return ptr + rva - va
        raise AssertionError('unmapped RVA')
    export = raw(u32(optional + 96))
    names, ordinals = (raw(u32(export + 32)), raw(u32(export + 36)))
    exports = []
    for n in range(u32(export + 24)):
        p = raw(u32(names + 4 * n))
        exports.append((b[p:b.index(b'\x00', p)].decode('ascii'), u16(ordinals + 2 * n) + u32(export + 16)))
    cv = None
    debugrva, debugsize = (u32(optional + 96 + 6 * 8), u32(optional + 100 + 6 * 8))
    if debugrva:
        for p in range(raw(debugrva), raw(debugrva) + debugsize, 28):
            if u32(p + 12) == 2:
                q = u32(p + 24)
                assert b[q:q + 4] == b'RSDS'
                cv = (b[q + 4:q + 20], u32(q + 20))
    return (exports, u32(export + 20), cv)

def pdb_identity(path):
    b = path.read_bytes()
    assert b.startswith(b'Microsoft C/C++ MSF 7.00')
    block, _, _, size, _, blockmap = struct.unpack_from('<6I', b, 32)
    count = (size + block - 1) // block
    ids = struct.unpack_from('<%dI' % count, b, blockmap * block)
    directory = b''.join((b[i * block:(i + 1) * block] for i in ids))[:size]
    streams = struct.unpack_from('<I', directory)[0]
    sizes = struct.unpack_from('<%dI' % streams, directory, 4)
    offset = 4 + 4 * streams
    for i, length in enumerate(sizes):
        n = 0 if length == 4294967295 else (length + block - 1) // block
        ids = struct.unpack_from('<%dI' % n, directory, offset)
        offset += 4 * n
        if i == 1:
            info = b''.join((b[j * block:(j + 1) * block] for j in ids))[:length]
            return (info[12:28], struct.unpack_from('<I', info, 8)[0])
    raise AssertionError('missing PDB info stream')
