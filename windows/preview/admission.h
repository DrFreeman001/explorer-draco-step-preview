#pragma once
#include <windows.h>
#include <sddl.h>
#include <string>

// L'existence de l'événement fait foi : pas de récursion sur un même thread COM,
// pas de compteur à réparer après un crash. Même étiquette Low que resources.py.
class Slot {
    HANDLE handle = nullptr;
public:
    Slot() = default;
    Slot(const Slot&) = delete;
    Slot& operator=(const Slot&) = delete;
    ~Slot() { reset(); }
    void reset() {
        if (handle) CloseHandle(handle);
        handle = nullptr;
    }
    bool take(const std::wstring &name) {
        if (handle) return false;
        PSECURITY_DESCRIPTOR sd = nullptr;
        if (!ConvertStringSecurityDescriptorToSecurityDescriptorW(L"S:(ML;;NW;;;LW)", SDDL_REVISION_1, &sd, nullptr))
            return false;
        SECURITY_ATTRIBUTES sa{sizeof(sa), sd, FALSE};
        SetLastError(0);
        handle = CreateEventW(&sa, TRUE, FALSE, name.c_str());
        DWORD status = GetLastError();
        LocalFree(sd);
        if (status == ERROR_ALREADY_EXISTS) reset();
        return handle != nullptr;
    }
    bool acquire(const std::wstring &prefix, unsigned count) {
        for (unsigned n=0; n<count; ++n)
            if (take(prefix + std::to_wstring(n))) return true;
        return false;
    }
};
inline bool hasBudget(ULONGLONG ram, ULONGLONG commit, ULONGLONG reserveGiB) {
    // Engagement : un auxiliaire plafonné à 3 Gio, plus 2 Gio de marge. Même règle que resources.py.
    return ram >= reserveGiB << 30 && commit >= 5ull << 30;
}
inline bool available(const wchar_t *config) {
    MEMORYSTATUSEX mem{}; mem.dwLength = sizeof(mem);
    if (!GlobalMemoryStatusEx(&mem)) return false;
    UINT reserve = GetPrivateProfileIntW(L"limits", L"reserveGiB", 0, config);
    if (!reserve || reserve > 1024) reserve = static_cast<UINT>(max(2ull, mem.ullTotalPhys / (10ull << 30)));
    return hasBudget(mem.ullAvailPhys, mem.ullAvailPageFile, reserve);
}
