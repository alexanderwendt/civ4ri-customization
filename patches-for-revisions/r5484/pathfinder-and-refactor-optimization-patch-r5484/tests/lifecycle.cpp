#define _WIN32_WINNT 0x0501
#include <windows.h>
#include <stdio.h>
static HANDLE paused, resumeEntry;
static volatile LONG* busyAddress;
static LONG initialCount;
static LONG WINAPI testCompare(volatile LONG* value,LONG exchange,LONG compare);
// Test-only scheduling shim: pause after old closing check, before busy admission.
#define InterlockedCompareExchange testCompare
#include "../source/GameCore/CvGameCoreDLL/RiDiagnosticsImpl.h"
#undef InterlockedCompareExchange
static LONG WINAPI testCompare(volatile LONG* value,LONG exchange,LONG compare)
{
    if(value==busyAddress && exchange==1) { SetEvent(paused); WaitForSingleObject(resumeEntry,10000); }
    return InterlockedCompareExchange(value,exchange,compare);
}
static DWORD WINAPI worker(void*)
{
    SetLastError(12345);
    EXCEPTION_RECORD record; CONTEXT context; EXCEPTION_POINTERS info;
    ZeroMemory(&record,sizeof(record)); ZeroMemory(&context,sizeof(context));
    record.ExceptionCode=0xE0001234; info.ExceptionRecord=&record; info.ContextRecord=&context;
    LONG result=riException(&info);
    return result==EXCEPTION_CONTINUE_SEARCH && GetLastError()==12345 && riCount==initialCount ? 0 : 9;
}
extern "C" __declspec(dllexport) HANDLE __cdecl TestStart()
{
    RiDiagnosticsInit(); busyAddress=&riBusy; initialCount=riCount;
    paused=CreateEvent(NULL,TRUE,FALSE,NULL); resumeEntry=CreateEvent(NULL,TRUE,FALSE,NULL);
    HANDLE thread=CreateThread(NULL,0,worker,NULL,0,NULL);
    if(WaitForSingleObject(paused,5000)!=WAIT_OBJECT_0) ExitProcess(8);
    RiDiagnosticsShutdown();
    return thread;
}
extern "C" __declspec(dllexport) void __cdecl TestResume() { SetEvent(resumeEntry); }
