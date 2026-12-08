#define _WIN32_WINNT 0x0501
#include <windows.h>
#include <dbghelp.h>
#include <stdio.h>
#include <stdlib.h>
#include "stage/realism/bts/trunk/mod/GameCore/CvGameCoreDLL/RiDiagnostics.h"

static HANDLE statusFile = INVALID_HANDLE_VALUE;
static void status(const char* text, DWORD error = 0)
{
    static unsigned lines = 0;
    if (lines++ >= 256) return;
    if (lines == 256) text = "status limit reached; further status lines suppressed";
    char buffer[512]; DWORD written;
    int n = _snprintf(buffer, sizeof(buffer), "%lu %s error=%lu\r\n", GetTickCount(), text, error);
    if (n > 0) WriteFile(statusFile, buffer, n, &written, NULL);
    FlushFileBuffers(statusFile);
}
typedef BOOL (WINAPI *DumpFn)(HANDLE,DWORD,HANDLE,MINIDUMP_TYPE,PMINIDUMP_EXCEPTION_INFORMATION,PMINIDUMP_USER_STREAM_INFORMATION,PMINIDUMP_CALLBACK_INFORMATION);
static bool dump(HANDLE process, DWORD pid, const wchar_t* directory, bool renderer, unsigned attempt = 1)
{
    wchar_t path[MAX_PATH];
    if (!GetSystemDirectoryW(path, MAX_PATH) || wcslen(path) > MAX_PATH-14) return false;
    wcscat(path, L"\\dbghelp.dll");
    HMODULE library = LoadLibraryW(path);
    DumpFn writeDump = library ? (DumpFn)GetProcAddress(library, "MiniDumpWriteDump") : NULL;
    if (!writeDump) { status("dump failed: system DbgHelp unavailable", GetLastError()); if(library) FreeLibrary(library); return false; }
    _snwprintf(path, MAX_PATH, L"%s\\%s.dmp", directory, renderer ? L"renderer" : L"exception");
    if (renderer && attempt > 1) _snwprintf(path, MAX_PATH, L"%s\\renderer-%u.dmp", directory, attempt);
    HANDLE file = CreateFileW(path, GENERIC_READ|GENERIC_WRITE, 0, NULL, CREATE_NEW, FILE_ATTRIBUTE_NORMAL, NULL);
    bool ok = false;
    if (file != INVALID_HANDLE_VALUE)
    {
        RiExceptionRecord record; EXCEPTION_POINTERS pointers;
        MINIDUMP_EXCEPTION_INFORMATION info; PMINIDUMP_EXCEPTION_INFORMATION exception = NULL;
        if (!renderer)
        {
            wchar_t recordPath[MAX_PATH]; DWORD bytes = 0;
            _snwprintf(recordPath, MAX_PATH, L"%s\\fatal.bin", directory);
            HANDLE input = CreateFileW(recordPath, GENERIC_READ, FILE_SHARE_READ|FILE_SHARE_WRITE, NULL, OPEN_EXISTING, 0, NULL);
            if (input != INVALID_HANDLE_VALUE)
            {
                if (ReadFile(input, &record, sizeof(record), &bytes, NULL) && bytes == sizeof(record) && record.magic == RI_EXCEPTION_MAGIC)
                {
                    record.exception.ExceptionRecord = NULL;
                    pointers.ExceptionRecord = &record.exception; pointers.ContextRecord = &record.context;
                    info.ThreadId = record.thread; info.ExceptionPointers = &pointers; info.ClientPointers = FALSE; exception = &info;
                }
                CloseHandle(input);
            }
            if (!exception) { status("dump failed: missing exception context"); CloseHandle(file); DeleteFileW(path); FreeLibrary(library); return false; }
        }
        // Stacks, modules, indirect references and VA map; deliberately not a full heap dump.
        ok = writeDump(process, pid, file, (MINIDUMP_TYPE)(0x40|0x20|0x800|0x1000), exception, NULL, NULL) != FALSE;
        DWORD error = GetLastError();
        if (ok) ok = FlushFileBuffers(file) != FALSE;
        LARGE_INTEGER size; if (ok) ok = GetFileSizeEx(file, &size) && size.QuadPart > 32;
        if (!CloseHandle(file)) ok = false;
        if (!ok) { status("dump failed", error); DeleteFileW(path); }
    }
    else status("dump failed: create output", GetLastError());
    FreeLibrary(library);
    if (ok) status("dump complete");
    return ok;
}

static bool rendererLine(const char* line)
{
    if (*line++ != '[') return false;
    bool digit = false;
    while ((*line >= '0' && *line <= '9') || *line == '.') { if (*line != '.') digit = true; ++line; }
    return digit && strncmp(line, "] ERR: Out of VRAM - file:", 25) == 0;
}

struct ModalSearch { DWORD pid; bool found; };
static BOOL CALLBACK findModal(HWND window, LPARAM data)
{
    ModalSearch* search = (ModalSearch*)data; DWORD pid = 0;
    GetWindowThreadProcessId(window, &pid);
    if (pid == search->pid && IsWindowVisible(window))
    {
        wchar_t title[32], type[32];
        GetWindowTextW(window,title,32); GetClassNameW(window,type,32);
        if (!wcscmp(title,L"ERROR") && !wcscmp(type,L"#32770")) search->found = true;
    }
    return TRUE;
}
static bool targetErrorDialog(DWORD pid)
{
    ModalSearch search; search.pid = pid; search.found = false;
    EnumWindows(findModal,(LPARAM)&search); return search.found;
}

int wmain(int argc, wchar_t** argv)
{
    if (argc != 6 || wcslen(argv[4]) >= MAX_PATH || wcslen(argv[5]) > MAX_PATH-32) return 2;
    wchar_t path[MAX_PATH]; _snwprintf(path, MAX_PATH, L"%s\\helper.log", argv[5]);
    statusFile = CreateFileW(path, GENERIC_WRITE, FILE_SHARE_READ, NULL, CREATE_NEW, 0, NULL);
    if (statusFile == INVALID_HANDLE_VALUE) return 3;
    DWORD pid = wcstoul(argv[1], NULL, 10);
    FILETIME expected; expected.dwHighDateTime = wcstoul(argv[2], NULL, 10); expected.dwLowDateTime = wcstoul(argv[3], NULL, 10);
    HANDLE process = OpenProcess(PROCESS_QUERY_INFORMATION|PROCESS_VM_READ|PROCESS_DUP_HANDLE|PROCESS_TERMINATE|SYNCHRONIZE, FALSE, pid);
    FILETIME created, exited, kernel, user;
    if (!process || !GetProcessTimes(process, &created, &exited, &kernel, &user) || CompareFileTime(&created, &expected) || WaitForSingleObject(process, 0) != WAIT_TIMEOUT)
    { status("identity mismatch or target unavailable", GetLastError()); if(process) CloseHandle(process); CloseHandle(statusFile); return 4; }
    wchar_t eventName[128];
    _snwprintf(eventName, 128, L"Local\\RI-Diagnostics-%lu-%lu-%lu-request", pid, expected.dwHighDateTime, expected.dwLowDateTime);
    HANDLE request = OpenEventW(SYNCHRONIZE, FALSE, eventName);
    _snwprintf(eventName, 128, L"Local\\RI-Diagnostics-%lu-%lu-%lu-done", pid, expected.dwHighDateTime, expected.dwLowDateTime);
    HANDLE done = OpenEventW(EVENT_MODIFY_STATE, FALSE, eventName);
    _snwprintf(eventName, 128, L"Local\\RI-Diagnostics-%lu-%lu-%lu-stop", pid, expected.dwHighDateTime, expected.dwLowDateTime);
    HANDLE stop = OpenEventW(SYNCHRONIZE, FALSE, eventName);
    _snwprintf(eventName, 128, L"Local\\RI-Diagnostics-%lu-%lu-%lu-ready", pid, expected.dwHighDateTime, expected.dwLowDateTime);
    HANDLE ready = OpenEventW(EVENT_MODIFY_STATE, FALSE, eventName);
    HANDLE log = INVALID_HANDLE_VALUE;
    BY_HANDLE_FILE_INFORMATION identity; ZeroMemory(&identity, sizeof(identity));
    LARGE_INTEGER offset; offset.QuadPart = 0;
    char line[2048]; unsigned used = 0; bool discard = false, first = true, exceptionCaptured = false;
    char anchor[64]; DWORD anchorSize = 0;
    bool pending = false; DWORD pendingTick = 0, lastAttemptTick = 0;
    unsigned rendererAttempts = 0;
    char pendingLine[2048] = "", attemptedLines[3][2048] = {"", "", ""};
    status("starting; log path follows");
    char logPath[MAX_PATH*3]; WideCharToMultiByte(CP_UTF8,0,argv[4],-1,logPath,sizeof(logPath),NULL,NULL); status(logPath);
    int result = 0;
    while (WaitForSingleObject(process, 100) == WAIT_TIMEOUT)
    {
        if (stop && WaitForSingleObject(stop,0)==WAIT_OBJECT_0) { status("DLL shutdown; stopping helper"); break; }
        if (!exceptionCaptured && request && WaitForSingleObject(request, 0) == WAIT_OBJECT_0)
        {
            exceptionCaptured = true; dump(process, pid, argv[5], false);
            if (done) SetEvent(done);
            status("first-chance capture finished; host exception handling preserved");
        }
        if (pending)
        {
            if (GetTickCount()-pendingTick < 2000 && targetErrorDialog(pid))
            {
                pending = false;
                if (rendererAttempts < 3 && (!rendererAttempts || GetTickCount()-lastAttemptTick >= 10000))
                {
                    strcpy(attemptedLines[rendererAttempts],pendingLine);
                    ++rendererAttempts; lastAttemptTick = GetTickCount();
                    if (dump(process,pid,argv[5],true,rendererAttempts))
                    {
                        if (!targetErrorDialog(pid)) status("capture only: dialog disappeared; monitoring continues");
                        else if (WaitForSingleObject(process,0)==WAIT_TIMEOUT)
                        {
                            if (TerminateProcess(process,0xE0000001)) { status("terminated after successful dump"); goto finished; }
                            status("termination failed; monitoring continues",GetLastError());
                        }
                    }
                    else status("renderer attempt failed; monitoring continues");
                }
                else status("renderer event skipped: budget, cooldown or duplicate; exception capture remains active");
            }
            else if (GetTickCount()-pendingTick >= 2000)
            {
                pending = false;
                status("log ownership ambiguous; no dump/termination; monitoring continues");
            }
        }
        HANDLE candidate = CreateFileW(argv[4], GENERIC_READ, FILE_SHARE_READ|FILE_SHARE_WRITE|FILE_SHARE_DELETE, NULL, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, NULL);
        if (candidate == INVALID_HANDLE_VALUE)
        {
            if (first) { status("log unavailable; waiting", GetLastError()); first = false; if(ready) SetEvent(ready); }
            continue;
        }
        BY_HANDLE_FILE_INFORMATION current; LARGE_INTEGER size;
        if (!GetFileInformationByHandle(candidate, &current) || !GetFileSizeEx(candidate, &size)) { CloseHandle(candidate); continue; }
        bool changed = log == INVALID_HANDLE_VALUE || current.nFileIndexHigh != identity.nFileIndexHigh || current.nFileIndexLow != identity.nFileIndexLow || current.dwVolumeSerialNumber != identity.dwVolumeSerialNumber;
        bool rebased = changed || size.QuadPart < offset.QuadPart;
        if (!rebased && anchorSize)
        {
            LARGE_INTEGER at; at.QuadPart = offset.QuadPart-anchorSize; SetFilePointerEx(candidate, at, NULL, FILE_BEGIN);
            char check[64]; DWORD count = 0;
            if (!ReadFile(candidate, check, anchorSize, &count, NULL) || count != anchorSize || memcmp(check, anchor, count)) rebased = true;
        }
        if (rebased)
        {
            if (log != INVALID_HANDLE_VALUE) CloseHandle(log);
            log = candidate; candidate = INVALID_HANDLE_VALUE; identity = current;
            // Skip existing bytes on replacement/truncation; never replay old failures.
            offset = size; used = 0; discard = false; anchorSize = 0;
            if (offset.QuadPart)
            {
                LARGE_INTEGER at; at.QuadPart = offset.QuadPart-1; SetFilePointerEx(log, at, NULL, FILE_BEGIN);
                char last; DWORD count; if (ReadFile(log,&last,1,&count,NULL) && count == 1) discard = last != '\n';
            }
            status(first ? "watching; initial EOF baseline" : "rebased; watching from EOF"); first = false;
            if(ready) SetEvent(ready);
        }
        if (candidate != INVALID_HANDLE_VALUE) CloseHandle(candidate);
        SetFilePointerEx(log, offset, NULL, FILE_BEGIN);
        char buffer[4096]; DWORD count = 0;
        if (!ReadFile(log, buffer, sizeof(buffer), &count, NULL)) { status("log read failed",GetLastError()); continue; }
        offset.QuadPart += count;
        for (DWORD i=0; i<count; ++i)
        {
            char ch = buffer[i];
            if (ch == '\n')
            {
                line[used] = 0;
                if (!discard && rendererLine(line))
                {
                    // Keep one short-lived candidate, without blocking exception servicing or spending target budget.
                    bool duplicate = false;
                    for (unsigned attempt=0; attempt<rendererAttempts; ++attempt)
                        if (!strcmp(line,attemptedLines[attempt])) duplicate = true;
                    if (!pending && !duplicate && rendererAttempts < 3 && (!rendererAttempts || GetTickCount()-lastAttemptTick >= 10000))
                    {
                        status("new exact renderer failure; awaiting target corroboration");
                        pending = true; pendingTick = GetTickCount(); strcpy(pendingLine,line);
                    }
                }
                used = 0; discard = false;
            }
            else if (!discard) { if (used < sizeof(line)-1) line[used++] = ch; else discard = true; }
        }
        anchorSize = offset.QuadPart < 64 ? (DWORD)offset.QuadPart : 64;
        LARGE_INTEGER at; at.QuadPart = offset.QuadPart-anchorSize; SetFilePointerEx(log,at,NULL,FILE_BEGIN);
        DWORD got; if (!ReadFile(log,anchor,anchorSize,&got,NULL) || got != anchorSize) anchorSize = 0;
    }
    status("target exited");
finished:
    if (log != INVALID_HANDLE_VALUE) CloseHandle(log);
    if (request) CloseHandle(request); if (done) CloseHandle(done);
    if (stop) CloseHandle(stop); if (ready) CloseHandle(ready);
    CloseHandle(process); CloseHandle(statusFile); return result;
}
