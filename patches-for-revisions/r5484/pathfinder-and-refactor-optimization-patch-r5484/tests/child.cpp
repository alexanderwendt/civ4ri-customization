#include <windows.h>
int main(int argc, char**) {
    wchar_t name[80]; wsprintfW(name,L"Local\\RiTest-%lu-dialog",GetCurrentProcessId());
    HANDLE show=CreateEventW(NULL,TRUE,FALSE,name); bool shown=argc==1;
    if (argc == 1) CreateWindowExW(0,L"#32770",L"ERROR",WS_VISIBLE|WS_POPUP,0,0,160,80,NULL,NULL,GetModuleHandle(NULL),NULL);
    DWORD start=GetTickCount(); MSG message;
    while (GetTickCount()-start < 60000) {
        if(!shown && WaitForSingleObject(show,0)==WAIT_OBJECT_0) {
            CreateWindowExW(0,L"#32770",L"ERROR",WS_VISIBLE|WS_POPUP,0,0,160,80,NULL,NULL,GetModuleHandle(NULL),NULL); shown=true;
        }
        while(PeekMessage(&message,NULL,0,0,PM_REMOVE)) { TranslateMessage(&message); DispatchMessage(&message); }
        Sleep(10);
    }
    return 0;
}
