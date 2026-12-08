#ifndef RI_DIAGNOSTICS_H
#define RI_DIAGNOSTICS_H
#include <windows.h>
#define RI_EXCEPTION_MAGIC 0x52494431
struct RiExceptionRecord
{
    DWORD magic, thread, tick, moduleBase, stackBytes;
    EXCEPTION_RECORD exception;
    CONTEXT context;
    BYTE stack[512];
};
void RiDiagnosticsInit();
void RiDiagnosticsShutdown();
void RiDiagnosticsPager(int paged, int capacity, int evicted);
void RiDiagnosticsTick(int pagingEnabled, int lookX, int lookY, int pageRange);
#endif
