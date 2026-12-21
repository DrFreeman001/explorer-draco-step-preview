#include "../admission.h"
#include <cassert>
int wmain(int argc, wchar_t **argv) {
    if (argc > 1) {
        Slot owner;
        assert(owner.take(argv[1]));
        ExitProcess(0); // pas de destructeur
    }
    auto key = L"Local\\DracoTest-" + std::to_wstring(GetCurrentProcessId());
    Slot pool[4];
    for (int n=0; n<3; ++n) assert(pool[n].acquire(key, 3));
    assert(!pool[3].acquire(key, 3));
    pool[1].reset();
    assert(pool[3].acquire(key, 3));
    wchar_t exe[MAX_PATH];
    GetModuleFileNameW(nullptr, exe, MAX_PATH);
    auto cmd = std::wstring(L"probe ") + key;
    STARTUPINFOW si{}; si.cb = sizeof(si);
    PROCESS_INFORMATION pi{};
    assert(CreateProcessW(exe,cmd.data(),nullptr,nullptr,FALSE,0,nullptr,nullptr,&si,&pi));
    assert(WaitForSingleObject(pi.hProcess,5000)==WAIT_OBJECT_0);
    DWORD code; assert(GetExitCodeProcess(pi.hProcess,&code) && !code);
    CloseHandle(pi.hThread); CloseHandle(pi.hProcess);
    assert(pool[1].take(key));
    assert(!hasBudget(1ull<<30, 8ull<<30, 2));
    assert(hasBudget(8ull<<30, 8ull<<30, 2));
    assert(hasBudget(60ull<<30, 14ull<<30, 12));
    assert(!hasBudget(60ull<<30, 4ull<<30, 12));
}
