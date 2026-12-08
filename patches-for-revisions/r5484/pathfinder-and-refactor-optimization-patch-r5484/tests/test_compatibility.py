"""Test actual serialized tails/map prefix against the supplied save using VC++ 2003."""
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / 'source/GameCore/CvGameCoreDLL'
OLD = HERE / 'reference-r5469'

def method(path, cls, action):
    text = path.read_text()
    start = text.index('void ' + cls + '::' + action + '(')
    end = text.index('\n}', start)
    return text[start:end]

def game_tail(path, action):
    body = method(path, 'CvGame', action)
    marker = 'pStream->Read(&m_iNuclearWinterLevel);' if action == 'read' else 'pStream->Write(m_iNuclearWinterLevel);'
    return body[body.index(marker):]

def map_prefix(action):
    body = method(SOURCE / 'CvMap.cpp', 'CvMap', action)
    return body[body.index('uint uiFlag=0;'):body.index('FAssertMsg')]

prefix = r'''
#include <stdio.h>
#include <assert.h>
#include <string.h>
#include <stdexcept>
typedef unsigned int uint;
#define MAX_INT 0x7fffffff
struct CvPlot { char bytes[236]; };
void RIInvalidSave(const char*) { throw std::runtime_error("invalid map"); }
struct Stream {
    unsigned char bytes[128]; unsigned int pos;
    Stream():pos(0) { memset(bytes,0,sizeof(bytes)); }
    void Read(int* v) { assert(pos+4<=sizeof(bytes)); memcpy(v,bytes+pos,4); pos+=4; }
    void Read(uint* v) { assert(pos+4<=sizeof(bytes)); memcpy(v,bytes+pos,4); pos+=4; }
    void Read(bool* v) { assert(pos<sizeof(bytes)); *v=bytes[pos++]!=0; }
    void Write(int v) { assert(pos+4<=sizeof(bytes)); memcpy(bytes+pos,&v,4); pos+=4; }
    void Write(uint v) { assert(pos+4<=sizeof(bytes)); memcpy(bytes+pos,&v,4); pos+=4; }
    void Write(bool v) { assert(pos<sizeof(bytes)); bytes[pos++]=v; }
};
struct State {
    int m_iNuclearWinterLevel, m_iSeparatismEra, m_iPad;
    int m_iGridWidth, m_iGridHeight, m_iLandPlots, m_iOwnedPlots;
    int m_iTopLatitude, m_iBottomLatitude, m_iNextRiverID;
    bool m_bWrapX, m_bWrapY;
    State() { memset(this,0,sizeof(*this)); }
'''
parts = [prefix]
for name, fragment in [('readGame', game_tail(SOURCE/'CvGame.cpp', 'read')),
                       ('readOldGame', game_tail(OLD/'CvGame.cpp', 'read')),
                       ('writeGame', game_tail(SOURCE/'CvGame.cpp', 'write')),
                       ('readMap', map_prefix('read')), ('writeMap', map_prefix('write'))]:
    parts.append('void '+name+'(Stream* pStream) {\n'+fragment+'\n}\n')
for action in ['read', 'write']:
    body = method(SOURCE/'CvGameAI.cpp', 'CvGameAI', action)
    parts.append('void '+action+'AI(Stream* pStream) {\n'+body[body.index('uint uiFlag=0;'):]+'\n}\n')
parts.append(r'''
};
int main() {
    assert(sizeof(int)==4 && sizeof(size_t)==4 && sizeof(CvPlot)==236);
    Stream input; FILE* f=fopen("map-boundary.bin","rb"); assert(f);
    assert(fread(input.bytes,1,50,f)==50); fclose(f);
    State fixed; fixed.readGame(&input); fixed.readAI(&input); fixed.readMap(&input);
    assert(input.pos==50 && fixed.m_iSeparatismEra==5);
    assert(fixed.m_iGridWidth==210 && fixed.m_iGridHeight==90);
    assert(fixed.m_iLandPlots==7176 && fixed.m_iOwnedPlots==9810);
    assert(fixed.m_iTopLatitude==90 && fixed.m_iBottomLatitude==-90);
    assert(fixed.m_bWrapX && !fixed.m_bWrapY);
    Stream output; fixed.writeGame(&output); fixed.writeAI(&output); fixed.writeMap(&output);
    assert(output.pos==50 && !memcmp(input.bytes,output.bytes,50));
    input.pos=0; State old; old.readOldGame(&input); old.readAI(&input);
    bool rejected=false;
    try { old.readMap(&input); } catch(const std::runtime_error&) { rejected=true; }
    assert(rejected && old.m_iGridWidth==0 && old.m_iGridHeight==210);
    const int values[]={-2147483647,-1,0,1,2,90,210,65535,65536,18199013,18199014,2147483647};
    int tested=0;
    for(int i=0;i<12;++i) for(int j=0;j<12;++j) {
        Stream b; b.Write(0u); b.Write(values[i]); b.Write(values[j]); b.pos=0;
        State map; bool valid=true;
        try { map.readMap(&b); } catch(const std::runtime_error&) { valid=false; }
        __int64 count=(__int64)values[i]*values[j];
        bool expected=values[i]>0 && values[j]>0 && count<=2147483647 && count*236<=4294967295ui64;
        assert(valid==expected); ++tested;
    }
    puts("PASS: real save boundary -> 210x90; r5469 reproduces 0x210 rejection; r5484 read/write byte roundtrip.");
    printf("PASS: %d guard boundaries against 64-bit oracle; no weakened dimension check.\n",tested);
    return 0;
}
''')
(HERE/'compatibility_test.cpp').write_text(''.join(parts))
deps=Path('D:/110m_Programme_Special_AN517-41/civ4coredll-deps')
tk=deps/'Microsoft Visual C++ Toolkit 2003'
command=[str(tk/'bin/cl.exe'),'/nologo','/EHsc','/MD','/O2','/I'+str(tk/'include'),
         'compatibility_test.cpp','/Fecompatibility_test.exe','/link',
         '/LIBPATH:'+str(tk/'lib'),'/LIBPATH:'+str(deps/'Microsoft Platform SDK/Lib')]
with (HERE/'compatibility-test.log').open('w') as log:
    subprocess.run(command,cwd=HERE,stdout=log,stderr=subprocess.STDOUT,check=True)
    subprocess.run([str(HERE/'compatibility_test.exe')],cwd=HERE,stdout=log,stderr=subprocess.STDOUT,check=True)
print((HERE/'compatibility-test.log').read_text())
