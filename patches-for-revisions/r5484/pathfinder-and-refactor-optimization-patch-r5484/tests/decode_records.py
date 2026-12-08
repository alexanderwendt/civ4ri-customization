"""Decode fixed x86 VC7.1 records, without loading game code or resolving symbols."""
import pathlib, struct, sys
data=pathlib.Path(sys.argv[1]).read_bytes()
assert len(data)%1328==0, 'partial record: keep original evidence'
for offset in range(0,len(data),1328):
    magic,thread,tick,module,size=struct.unpack_from('<5I',data,offset)
    assert magic==0x52494431 and size<=512
    code=struct.unpack_from('<I',data,offset+20)[0]
    address=struct.unpack_from('<I',data,offset+32)[0]
    eip=struct.unpack_from('<I',data,offset+284)[0]; esp=struct.unpack_from('<I',data,offset+296)[0]
    print('record=%d tick=%d thread=%d code=%08x address=%08x moduleBase=%08x EIP=%08x ESP=%08x stackBytes=%d' % (offset//1328,tick,thread,code,address,module,eip,esp,size))
    print('raw stack (not an unwind):',' '.join('%08x'%n for n in struct.unpack_from('<%dI'%(size//4),data,offset+816)))
