#include <windows.h>
#include <stdio.h>
int main(int argc, char**)
{
    HMODULE module=LoadLibraryA("RiLifecycleTest.dll"); if(!module) return 2;
    typedef HANDLE (__cdecl *Start)(); typedef void (__cdecl *Resume)();
    Start start=(Start)GetProcAddress(module,"TestStart"); Resume resume=(Resume)GetProcAddress(module,"TestResume");
    if(!start || !resume) return 3;
    HANDLE thread=start();
    if(argc==1) FreeLibrary(module);
    // Do not resume into unmapped old code in the red regression.
    if(!GetModuleHandleA("RiLifecycleTest.dll")) { puts("FAIL: callback code unloaded while admitted callback paused"); return 4; }
    resume(); if(WaitForSingleObject(thread,5000)!=WAIT_OBJECT_0) return 5;
    DWORD code; GetExitCodeThread(thread,&code); CloseHandle(thread);
    if(code) { puts("FAIL: callback accessed resources after shutdown or changed host state"); return 6; }
    puts("PASS: paused callback survives FreeLibrary; no post-shutdown record I/O; last error/search preserved"); return 0;
}
