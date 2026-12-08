#define _WIN32_WINNT 0x0501
#include <windows.h>
#include <stdio.h>
#include "../source/GameCore/CvGameCoreDLL/RiDiagnosticsImpl.h"
static LONG WINAPI host(EXCEPTION_POINTERS*) { ExitProcess(37); return EXCEPTION_EXECUTE_HANDLER; }
static void handledAV() { __try { *(volatile int*)0 = 1; } __except(EXCEPTION_EXECUTE_HANDLER) {} }
int main(int argc, char** argv)
{
    SetErrorMode(SEM_NOGPFAULTERRORBOX|SEM_FAILCRITICALERRORS);
    SetUnhandledExceptionFilter(host);
    RiDiagnosticsInit(); RiDiagnosticsTick(1, 2, 3, 4);
    if (argc > 1 && (!strcmp(argv[1],"failure-exception") || !strcmp(argv[1],"budget-exception"))) {
        wchar_t base[MAX_PATH],path[MAX_PATH],log[MAX_PATH]; FILETIME t,e,k,u;
        GetEnvironmentVariableW(L"RI_DIAGNOSTICS_DIR",base,MAX_PATH); GetEnvironmentVariableW(L"RI_DIAGNOSTICS_LOG",log,MAX_PATH);
        GetProcessTimes(GetCurrentProcess(),&t,&e,&k,&u);
        CreateWindowExW(0,L"#32770",L"ERROR",WS_VISIBLE|WS_POPUP,0,0,160,80,NULL,NULL,GetModuleHandle(NULL),NULL);
        int attempts=!strcmp(argv[1],"budget-exception")?4:1;
        for(int i=1;i<=attempts;++i) {
            if(i==1) _snwprintf(path,MAX_PATH,L"%s\\%lu-%lu-%lu\\renderer.dmp",base,GetCurrentProcessId(),t.dwHighDateTime,t.dwLowDateTime);
            else _snwprintf(path,MAX_PATH,L"%s\\%lu-%lu-%lu\\renderer-%d.dmp",base,GetCurrentProcessId(),t.dwHighDateTime,t.dwLowDateTime,i);
            if(i<=3) CreateDirectoryW(path,NULL);
            HANDLE f=CreateFileW(log,FILE_APPEND_DATA,FILE_SHARE_READ|FILE_SHARE_WRITE,NULL,OPEN_EXISTING,0,NULL);
            char line[120]; int n=_snprintf(line,sizeof(line),"[%d.000] ERR: Out of VRAM - file:NiDX9VBManager.cpp, line:1019\n",i); DWORD written;
            WriteFile(f,line,n,&written,NULL); CloseHandle(f); Sleep(i<attempts?10500:1000);
        }
        handledAV();
    }
    else if (argc > 1 && !strcmp(argv[1],"telemetry")) {
        for(int i=0;i<4100;++i) { riLastTick=GetTickCount()-10000; RiDiagnosticsPager(10,20,1); RiDiagnosticsTick(1,2,3,4); }
    }
    else if (argc > 1 && !strcmp(argv[1],"cpp")) { for(int i=0;i<50;++i) { try { throw 7; } catch(int) {} } }
    else if(argc > 1 && !strcmp(argv[1],"unhandled")) { *(volatile int*)0 = 1; }
    else handledAV();
    RiDiagnosticsShutdown();
    return 0;
}
