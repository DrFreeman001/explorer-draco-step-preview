// Refait les miniatures 3D d'un dossier (clic droit « Refaire les miniatures 3D »), sans toucher aux fichiers.
// Usage : refresh_thumbnails.exe <dossier> [/s] [/hd]
//   /s  : sous-dossiers compris (exclut les dossiers techniques NAS et les liens/jonctions)
//   /hd : extrait 96, 256 et 1024 px au lieu de 256 px (par défaut : 1 seule extraction 256 px, 3× plus rapide sur NAS)
#define NOMINMAX
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <shlobj.h>
#include <shobjidl.h>
#include <thumbcache.h>
#include <string>
#include <vector>
#include <cwctype>

static const wchar_t* const EXTENSIONS[] = {L".drc", L".step", L".stp", L".stl", L".obj", L".3mf",
                                            L".ply", L".glb", L".gltf", L".amf"};

static const wchar_t* const EXCLUDED_DIRS[] = {
    L"@eadir", L"#recycle", L"#snapshot", L".@__thumb", L".zfs", L".streams",
    L".ds_store", L".spotlight-v100", L".trashes", L"$recycle.bin", L"node_modules", L".git"
};

// Placeholders Cloud hors-ligne : FILE_ATTRIBUTE_OFFLINE | RECALL_ON_OPEN | RECALL_ON_DATA_ACCESS
static constexpr DWORD CLOUD_PLACEHOLDER_MASK = 0x00441000;

static std::wstring to_lower(std::wstring s) {
    for (wchar_t& c : s) c = static_cast<wchar_t>(std::towlower(c));
    return s;
}

static bool excluded_dir(const std::wstring& name) {
    std::wstring low = to_lower(name);
    for (const wchar_t* trap : EXCLUDED_DIRS)
        if (low == trap) return true;
    return false;
}

static bool supported(const std::wstring& name) {
    size_t dot = name.find_last_of(L'.');
    if (dot == std::wstring::npos) return false;
    std::wstring ext = to_lower(name.substr(dot));
    for (const wchar_t* known : EXTENSIONS)
        if (ext == known) return true;
    return false;
}

static void collect(const std::wstring& folder, bool recursive, std::vector<std::wstring>& files) {
    WIN32_FIND_DATAW data;
    HANDLE find = FindFirstFileW((folder + L"\\*").c_str(), &data);
    if (find == INVALID_HANDLE_VALUE) return;
    do {
        std::wstring name = data.cFileName;
        if (name == L"." || name == L"..") continue;
        if (data.dwFileAttributes & FILE_ATTRIBUTE_REPARSE_POINT) continue;  // pas de jonctions ni de liens
        std::wstring path = folder + L"\\" + name;
        if (data.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) {
            if (recursive && !excluded_dir(name)) collect(path, true, files);
        } else {
            if (data.dwFileAttributes & CLOUD_PLACEHOLDER_MASK) continue;  // ne pas rapatrier les fichiers Cloud
            if (supported(name)) files.push_back(path);
        }
    } while (FindNextFileW(find, &data));
    FindClose(find);
}

int wmain(int argc, wchar_t** argv) {
    if (argc < 2) return 1;
    bool recursive = false;
    bool hd = false;
    for (int i = 2; i < argc; ++i) {
        std::wstring arg = to_lower(argv[i]);
        if (arg == L"/s") recursive = true;
        else if (arg == L"/hd") hd = true;
    }
    if (FAILED(CoInitializeEx(nullptr, COINIT_APARTMENTTHREADED))) return 2;
    std::vector<std::wstring> files;
    collect(argv[1], recursive, files);
    IThumbnailCache* cache = nullptr;
    if (FAILED(CoCreateInstance(CLSID_LocalThumbnailCache, nullptr, CLSCTX_INPROC_SERVER, IID_PPV_ARGS(&cache)))) {
        CoUninitialize();
        return 3;
    }
    std::vector<UINT> sizes = hd ? std::vector<UINT>{96u, 256u, 1024u} : std::vector<UINT>{256u};
    int refreshed = 0;
    for (const std::wstring& file : files) {
        IShellItem* item = nullptr;
        if (FAILED(SHCreateItemFromParsingName(file.c_str(), nullptr, IID_PPV_ARGS(&item)))) continue;
        bool done = false;
        for (UINT size : sizes) {
            for (int attempt = 0; attempt < 80; ++attempt) {
                ISharedBitmap* bitmap = nullptr;
                HRESULT hr = cache->GetThumbnail(item, size, WTS_FORCEEXTRACTION, &bitmap, nullptr, nullptr);
                if (bitmap) bitmap->Release();
                if (hr != HRESULT_FROM_WIN32(ERROR_BUSY)) {
                    done = done || SUCCEEDED(hr);
                    break;
                }
                Sleep(250);
            }
        }
        item->Release();
        if (done) {
            ++refreshed;
            SHChangeNotify(SHCNE_UPDATEITEM, SHCNF_PATHW | SHCNF_FLUSHNOWAIT, file.c_str(), nullptr);
        }
    }
    SHChangeNotify(SHCNE_UPDATEDIR, SHCNF_PATHW | SHCNF_FLUSH, argv[1], nullptr);
    cache->Release();
    CoUninitialize();
    return refreshed == static_cast<int>(files.size()) ? 0 : 4;
}
