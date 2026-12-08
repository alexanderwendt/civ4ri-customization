// Included once, in CvGlobals.cpp; no ABI, save data or game allocator changes.
#include "RiDiagnostics.h"
#include <psapi.h>
#include <stdio.h>
namespace {
HANDLE riStatus=INVALID_HANDLE_VALUE, riRecords=INVALID_HANDLE_VALUE, riFatal=INVALID_HANDLE_VALUE, riTelemetry=INVALID_HANDLE_VALUE;
HANDLE riRequest=NULL, riDone=NULL, riStop=NULL, riReady=NULL, riHelper=NULL;
PVOID riHandler=NULL;
volatile LONG riBusy=0, riClosing=0;
volatile LONG riInitAttempted=0;
LONG riCount=0, riCaptured=0;
RiExceptionRecord riRecord;
DWORD riLastTick=0, riSample=0;
int riPaged=0, riCapacity=0;
DWORD riEvictions=0;
typedef PVOID (WINAPI *RiAddHandler)(ULONG, PVECTORED_EXCEPTION_HANDLER);
typedef ULONG (WINAPI *RiRemoveHandler)(PVOID);
typedef BOOL (WINAPI *RiMemoryInfo)(HANDLE, PPROCESS_MEMORY_COUNTERS, DWORD);
RiRemoveHandler riRemove=NULL; RiMemoryInfo riMemory=NULL;
HMODULE riPsapi=NULL;
void riStatusLine(const char* text)
{
    DWORD count; if(riStatus!=INVALID_HANDLE_VALUE) { WriteFile(riStatus,text,(DWORD)strlen(text),&count,NULL); WriteFile(riStatus,"\r\n",2,&count,NULL); }
    OutputDebugStringA(text);
}
void riError(const char* text)
{
    char line[256]; _snprintf(line,sizeof(line),"%s error=%lu",text,GetLastError()); line[255]=0; riStatusLine(line);
}
LONG CALLBACK riException(EXCEPTION_POINTERS* info)
{
    DWORD savedError=GetLastError();
    if(InterlockedCompareExchange(&riBusy,1,0)) return EXCEPTION_CONTINUE_SEARCH;
    if(InterlockedCompareExchange(&riClosing,0,0))
    {
        InterlockedExchange(&riBusy,0);
        SetLastError(savedError);
        return EXCEPTION_CONTINUE_SEARCH;
    }
    DWORD code=info->ExceptionRecord->ExceptionCode;
    bool capture=!riCaptured && (code==EXCEPTION_ACCESS_VIOLATION || code==EXCEPTION_ILLEGAL_INSTRUCTION || code==EXCEPTION_IN_PAGE_ERROR);
    if(riCount<32 || capture)
    {
        ZeroMemory(&riRecord,sizeof(riRecord));
        riRecord.magic=RI_EXCEPTION_MAGIC; riRecord.thread=GetCurrentThreadId(); riRecord.tick=GetTickCount();
        riRecord.exception=*info->ExceptionRecord; riRecord.exception.ExceptionRecord=NULL;
        riRecord.context=*info->ContextRecord;
        MEMORY_BASIC_INFORMATION region;
        if(VirtualQuery(info->ExceptionRecord->ExceptionAddress,&region,sizeof(region))) riRecord.moduleBase=(DWORD)region.AllocationBase;
        SIZE_T bytes=0;
        ReadProcessMemory(GetCurrentProcess(),(void*)info->ContextRecord->Esp,riRecord.stack,sizeof(riRecord.stack),&bytes);
        riRecord.stackBytes=(DWORD)bytes;
        DWORD written=0;
        if(riCount<32) { WriteFile(riRecords,&riRecord,sizeof(riRecord),&written,NULL); ++riCount; }
        if(capture)
        {
            riCaptured=1;
            if(WriteFile(riFatal,&riRecord,sizeof(riRecord),&written,NULL) && written==sizeof(riRecord) && riRequest && riDone && riHelper && WaitForSingleObject(riHelper,0)==WAIT_TIMEOUT)
            {
                SetEvent(riRequest);
                // One bounded pre-unwind pause. A handled AV must still reach the host's handler.
                HANDLE waits[2]={riDone,riHelper}; WaitForMultipleObjects(2,waits,FALSE,5000);
            }
        }
    }
    InterlockedExchange(&riBusy,0);
    SetLastError(savedError);
    return EXCEPTION_CONTINUE_SEARCH;
}
bool riFolder(int folder,wchar_t* path)
{
    wchar_t system[MAX_PATH]; if(!GetSystemDirectoryW(system,MAX_PATH) || wcslen(system)>MAX_PATH-14) return false;
    wcscat(system,L"\\shell32.dll"); HMODULE shell=LoadLibraryW(system);
    typedef HRESULT (WINAPI *FolderFn)(HWND,int,HANDLE,DWORD,LPWSTR);
    FolderFn get=shell?(FolderFn)GetProcAddress(shell,"SHGetFolderPathW"):NULL;
    bool ok=get && SUCCEEDED(get(NULL,folder,NULL,0,path)); if(shell) FreeLibrary(shell); return ok;
}
HANDLE riFile(const wchar_t* dir,const wchar_t* name)
{
    wchar_t path[MAX_PATH]; _snwprintf(path,MAX_PATH,L"%s\\%s",dir,name);
    return CreateFileW(path,GENERIC_WRITE,FILE_SHARE_READ,NULL,CREATE_NEW,FILE_ATTRIBUTE_NORMAL,NULL);
}
}

void RiDiagnosticsInit()
{
    // Diagnostics is one session per process; closing never reopens admission.
    if(InterlockedCompareExchange(&riInitAttempted,1,0)) return;
    wchar_t base[MAX_PATH], directory[MAX_PATH], log[MAX_PATH], helper[MAX_PATH], name[128];
    DWORD n=GetEnvironmentVariableW(L"RI_DIAGNOSTICS_DIR",base,MAX_PATH);
    bool fallback=false;
    if(!n)
    {
        if(!riFolder(0x001c,base)) { if(!GetTempPathW(MAX_PATH,base)) { riError("diagnostics disabled: no output directory"); return; } fallback=true; }
        if(wcslen(base)>MAX_PATH-80) { riStatusLine("diagnostics disabled: output path too long"); return; }
        wcscat(base,L"\\RI-Diagnostics");
        if(!CreateDirectoryW(base,NULL) && GetLastError()!=ERROR_ALREADY_EXISTS)
        {
            if(!GetTempPathW(MAX_PATH,base) || wcslen(base)>MAX_PATH-80) { riError("diagnostics disabled: output creation failed"); return; }
            wcscat(base,L"RI-Diagnostics"); CreateDirectoryW(base,NULL); fallback=true;
        }
    }
    else if(n>=MAX_PATH || wcslen(base)>MAX_PATH-80) { riStatusLine("diagnostics disabled: explicit output path too long"); return; }
    FILETIME created,exited,kernel,user; DWORD pid=GetCurrentProcessId();
    if(!GetProcessTimes(GetCurrentProcess(),&created,&exited,&kernel,&user)) { riError("diagnostics disabled: process identity"); return; }
    _snwprintf(directory,MAX_PATH,L"%s\\%lu-%lu-%lu",base,pid,created.dwHighDateTime,created.dwLowDateTime);
    if(!CreateDirectoryW(directory,NULL)) { riError("diagnostics disabled: session creation failed (existing sessions never overwritten)"); return; }
    riStatus=riFile(directory,L"status.log");
    if(riStatus==INVALID_HANDLE_VALUE) { riError("diagnostics disabled: status file creation failed"); return; }
    riStatusLine(fallback?"output fallback: TEMP\\RI-Diagnostics":"output: explicit directory or LocalAppData\\RI-Diagnostics");
    OutputDebugStringW(directory);
    riRecords=riFile(directory,L"exceptions.bin"); riFatal=riFile(directory,L"fatal.bin"); riTelemetry=riFile(directory,L"telemetry.log");
    if(riRecords==INVALID_HANDLE_VALUE || riFatal==INVALID_HANDLE_VALUE || riTelemetry==INVALID_HANDLE_VALUE) riError("diagnostic file creation failed; partial coverage");
    wchar_t system[MAX_PATH];
    if(GetSystemDirectoryW(system,MAX_PATH) && wcslen(system)<MAX_PATH-12) { wcscat(system,L"\\psapi.dll"); riPsapi=LoadLibraryW(system); }
    if(riPsapi) riMemory=(RiMemoryInfo)GetProcAddress(riPsapi,"GetProcessMemoryInfo");
    HMODULE core=GetModuleHandleA("kernel32.dll");
    RiAddHandler add=(RiAddHandler)GetProcAddress(core,"AddVectoredExceptionHandler"); riRemove=(RiRemoveHandler)GetProcAddress(core,"RemoveVectoredExceptionHandler");
    typedef BOOL (WINAPI *PinModule)(DWORD,LPCSTR,HMODULE*);
    PinModule pin=(PinModule)GetProcAddress(core,"GetModuleHandleExA"); HMODULE pinned=NULL;
    // Unregistration cannot rendezvous with callbacks paused before admission. Keep their code mapped until exit.
    if(add && riRemove && pin && pin(0x1|0x4,(LPCSTR)&riException,&pinned))
    {
        riStatusLine("diagnostic module pinned until process exit; restart BTS to switch/reload DLL");
        riHandler=add(1,riException);
    }
    else riError("VEH disabled: process-lifetime module pin unavailable");
    riStatusLine(riHandler?"VEH active: first 32 records; first AV/in-page/illegal-instruction dump; always CONTINUE_SEARCH":"VEH unavailable");
    MEMORY_BASIC_INFORMATION module;
    VirtualQuery((void*)&RiDiagnosticsInit,&module,sizeof(module));
    if(!GetModuleFileNameW((HMODULE)module.AllocationBase,helper,MAX_PATH) || wcslen(helper)>=MAX_PATH-1) { riError("helper disabled: module path"); return; }
    char identity[1024]; char modulePath[MAX_PATH*3];
    WideCharToMultiByte(CP_UTF8,0,helper,-1,modulePath,sizeof(modulePath),NULL,NULL);
    _snprintf(identity,sizeof(identity),"pid=%lu creation=%lu:%lu moduleBase=%p module=%s",pid,created.dwHighDateTime,created.dwLowDateTime,module.AllocationBase,modulePath); identity[1023]=0; riStatusLine(identity);
    wchar_t* slash=wcsrchr(helper,L'\\'); if(!slash || (slash-helper)>MAX_PATH-24) { riStatusLine("helper disabled: module path length"); return; }
    wcscpy(slash+1,L"RiCrashCapture.exe");
    n=GetEnvironmentVariableW(L"RI_DIAGNOSTICS_LOG",log,MAX_PATH);
    if(!n)
    {
        if(!riFolder(0x0005,log) || wcslen(log)>MAX_PATH-60) { riStatusLine("helper disabled: Documents discovery failed; set RI_DIAGNOSTICS_LOG"); return; }
        wcscat(log,L"\\My Games\\beyond the sword\\Logs\\app.log");
        riStatusLine("log discovery: standard Documents BTS path (custom profiles require RI_DIAGNOSTICS_LOG)");
    }
    else if(n>=MAX_PATH || log[0]!=L'\\' && !(log[1]==L':' && (log[2]==L'\\' || log[2]==L'/'))) { riStatusLine("helper disabled: explicit log path must be absolute and shorter than MAX_PATH"); return; }
    else riStatusLine("log discovery: explicit RI_DIAGNOSTICS_LOG");
    _snwprintf(name,128,L"Local\\RI-Diagnostics-%lu-%lu-%lu-request",pid,created.dwHighDateTime,created.dwLowDateTime); riRequest=CreateEventW(NULL,TRUE,FALSE,name);
    _snwprintf(name,128,L"Local\\RI-Diagnostics-%lu-%lu-%lu-done",pid,created.dwHighDateTime,created.dwLowDateTime); riDone=CreateEventW(NULL,TRUE,FALSE,name);
    _snwprintf(name,128,L"Local\\RI-Diagnostics-%lu-%lu-%lu-stop",pid,created.dwHighDateTime,created.dwLowDateTime); riStop=CreateEventW(NULL,TRUE,FALSE,name);
    _snwprintf(name,128,L"Local\\RI-Diagnostics-%lu-%lu-%lu-ready",pid,created.dwHighDateTime,created.dwLowDateTime); riReady=CreateEventW(NULL,TRUE,FALSE,name);
    wchar_t command[MAX_PATH*4];
    _snwprintf(command,MAX_PATH*4,L"\"%s\" %lu %lu %lu \"%s\" \"%s\"",helper,pid,created.dwHighDateTime,created.dwLowDateTime,log,directory);
    STARTUPINFOW startup; PROCESS_INFORMATION process; ZeroMemory(&startup,sizeof(startup)); startup.cb=sizeof(startup);
    if(CreateProcessW(helper,command,NULL,NULL,FALSE,CREATE_NO_WINDOW,NULL,NULL,&startup,&process))
    {
        riHelper=process.hProcess; CloseHandle(process.hThread);
        if(riReady && WaitForSingleObject(riReady,3000)==WAIT_OBJECT_0) riStatusLine("helper ready; inspect helper.log for log availability");
        else riStatusLine("helper readiness not confirmed; inspect helper.log");
    }
    else riError("helper launch failed; renderer capture unavailable");
}

void RiDiagnosticsPager(int paged,int capacity,int evicted)
{
    riPaged=paged; riCapacity=capacity; riEvictions+=evicted;
}
void RiDiagnosticsTick(int enabled,int x,int y,int range)
{
    if(riTelemetry==INVALID_HANDLE_VALUE || riClosing) return;
    DWORD now=GetTickCount(); if(riSample && now-riLastTick<10000) return; riLastTick=now;
    // EX layout without changing the game's older _WIN32_WINNT precompiled header.
    struct MemoryCounters { PROCESS_MEMORY_COUNTERS counters; SIZE_T privateUsage; } memory;
    ZeroMemory(&memory,sizeof(memory)); memory.counters.cb=sizeof(memory);
    BOOL memoryOK=riMemory && riMemory(GetCurrentProcess(),(PPROCESS_MEMORY_COUNTERS)&memory,sizeof(memory));
    SIZE_T largest=0; unsigned __int64 total=0; DWORD regions=0; BYTE* address=0; MEMORY_BASIC_INFORMATION region;
    while(regions<8192 && VirtualQuery(address,&region,sizeof(region)))
    {
        ++regions; if(region.State==MEM_FREE) { total+=region.RegionSize; if(region.RegionSize>largest) largest=region.RegionSize; }
        BYTE* next=(BYTE*)region.BaseAddress+region.RegionSize; if(next<=address) break; address=next;
    }
    char row[256]; memset(row,' ',sizeof(row));
    int length=_snprintf(row,254,"tick=%lu sample=%lu memOK=%d private=%lu ws=%lu freeVA=%I64u largest=%lu regions=%lu capped=%d paging=%d xy=%d,%d range=%d paged=%d capacity=%d evictions=%lu",now,riSample,memoryOK,(DWORD)memory.privateUsage,(DWORD)memory.counters.WorkingSetSize,total,(DWORD)largest,regions,regions==8192,enabled,x,y,range,riPaged,riCapacity,riEvictions);
    if(length>=0 && length<254) row[length]=' '; row[254]='\r'; row[255]='\n';
    SetFilePointer(riTelemetry,(riSample%4096)*256,NULL,FILE_BEGIN); DWORD written; WriteFile(riTelemetry,row,sizeof(row),&written,NULL); ++riSample;
}
void RiDiagnosticsShutdown()
{
    InterlockedExchange(&riClosing,1);
    if(riHandler && riRemove) { riRemove(riHandler); riHandler=NULL; }
    while(InterlockedCompareExchange(&riBusy,0,0)) Sleep(1);
    if(riStop) SetEvent(riStop);
    HANDLE handles[]={riStatus,riRecords,riFatal,riTelemetry,riRequest,riDone,riStop,riReady,riHelper};
    for(int i=0;i<9;++i) if(handles[i] && handles[i]!=INVALID_HANDLE_VALUE) CloseHandle(handles[i]);
    riStatus=riRecords=riFatal=riTelemetry=INVALID_HANDLE_VALUE;
    riRequest=riDone=riStop=riReady=riHelper=NULL;
    if(riPsapi) FreeLibrary(riPsapi); riPsapi=NULL; riMemory=NULL;
}
