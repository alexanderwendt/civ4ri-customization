$ErrorActionPreference='Stop'
$dir=Join-Path $PSScriptRoot '_validation/propagation'
[IO.Directory]::CreateDirectory($dir) | Out-Null
$source=Join-Path $PSScriptRoot '../realism/bts/trunk/mod/GameCore/CvGameCoreDLL'
Copy-Item (Join-Path $source 'FAStarNode.h') $dir
$old=[IO.File]::ReadAllText((Join-Path $source 'KmodPathFinder.cpp'))
$old=$old.Substring($old.IndexOf('void KmodPathFinder::ForwardPropagate(')).Replace('ForwardPropagate','Original')
$new=[IO.File]::ReadAllText((Join-Path $PSScriptRoot '9_Pathfinder_bounds_and_iterative_traversal/KmodPathFinder.cpp'))
$a=$new.IndexOf('bool KmodPathFinder::ForwardPropagate(')
$b=$new.IndexOf('// RI FIX 9 END',$a)
$new=$new.Substring($a,$b-$a)
$prefix=@'
#include <stdio.h>
#include <assert.h>
#include <limits.h>
#include <stddef.h>
#include "FAStarNode.h"
#define FAssert assert
#define MAX_INT INT_MAX
struct KmodPathFinder {
    int map_width, map_height, settings;
    bool ForwardPropagate(FAStarNode*, int);
    void Original(FAStarNode*, int);
};
void pathAdd(FAStarNode* parent, FAStarNode* child, int, int*, int) {
    child->m_iData1 = (parent->m_iData1 + 1) % 3;
    child->m_iData2 = parent->m_iData2 + (child->m_iData1 == 0);
}
int pathCost(FAStarNode*, FAStarNode* child, int, int*, int) {
    return 10 + child->m_iX % 3 + child->m_iData1;
}
void initialize(FAStarNode* nodes, int count, bool chain) {
    for (int i=0; i<count; ++i) {
        nodes[i]=FAStarNode();
        nodes[i].m_iX=i;
        nodes[i].m_iKnownCost=1000000;
        nodes[i].m_iHeuristicCost=7;
        nodes[i].m_iTotalCost=1000007;
        if (i) {
            int p=chain ? i-1 : (i-1)/2;
            nodes[i].m_pParent=&nodes[p];
            nodes[p].m_apChildren[nodes[p].m_iNumChildren++]=&nodes[i];
        }
    }
    nodes[0].m_iKnownCost=10;
    nodes[0].m_iTotalCost=17;
}
'@
$suffix=@'
int main() {
    static FAStarNode left[255], right[255], deep[20000];
    KmodPathFinder f; f.map_width=255; f.map_height=1;
    initialize(left,255,false); initialize(right,255,false);
    for (int pass=0; pass<20; ++pass) {
        // Includes unchanged-state pruning and changed parent movement/cost.
        left[0].m_iData1=right[0].m_iData1=pass%3;
        left[0].m_iKnownCost=right[0].m_iKnownCost=10+pass/2;
        f.Original(left,0);
        assert(f.ForwardPropagate(right,0));
        for(int i=0;i<255;++i) {
            assert(left[i].m_iKnownCost==right[i].m_iKnownCost);
            assert(left[i].m_iTotalCost==right[i].m_iTotalCost);
            assert(left[i].m_iData1==right[i].m_iData1);
            assert(left[i].m_iData2==right[i].m_iData2);
        }
    }
    f.map_width=20000;
    initialize(deep,20000,true);
    assert(f.ForwardPropagate(deep,0));
    assert(deep[19999].m_iKnownCost>deep[19998].m_iKnownCost);
    deep[0].m_iNumChildren=9;
    assert(!f.ForwardPropagate(deep,0));
    deep[0].m_iNumChildren=1; deep[0].m_apChildren[0]=deep;
    assert(!f.ForwardPropagate(deep,0));
    puts("PASS: 20 recursive/iterative comparisons, 20000-node chain, invalid count, self-link.");
    return 0;
}
'@
[IO.File]::WriteAllText((Join-Path $dir 'test.cpp'),$prefix+"`n"+$old+"`n"+$new+"`n"+$suffix,[Text.Encoding]::ASCII)
$deps='D:/110m_Programme_Special_AN517-41/civ4coredll-deps'
& "$deps/Microsoft Visual C++ Toolkit 2003/bin/cl.exe" /nologo /MD /EHsc "/I$deps/Microsoft Visual C++ Toolkit 2003/include" "/Fe$dir/test.exe" "/Fo$dir/test.obj" "$dir/test.cpp" /link "/LIBPATH:$deps/Microsoft Visual C++ Toolkit 2003/lib" "/LIBPATH:$deps/Microsoft Platform SDK/Lib"
if($LASTEXITCODE -ne 0){throw 'Harness build failed'}
& "$dir/test.exe"
if($LASTEXITCODE -ne 0){throw 'Propagation checks failed'}
