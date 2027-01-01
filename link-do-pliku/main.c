// Link do pliku: wklejasz link, program zapisuje na pulpicie plik .html,
// który po otwarciu przenosi na tę stronę.
#include <windows.h>
#include <wininet.h>
#include <shlobj.h>
#include <stdio.h>
#include <wchar.h>

#define MAX_LINK 2048
enum { ID_LINK = 100, ID_STATUS };

static HWND hLink, hStatus;
static HFONT font, fontTitle;
static int dpi = 96;
static BOOL isError;

static int px(int v) { return MulDiv(v, dpi, 96); }

static void setStatus(BOOL error, const wchar_t *text) {
    isError = error;
    SetWindowTextW(hStatus, text);
    InvalidateRect(hStatus, NULL, TRUE);
}

// Uzupełnia https://, sprawdza link i wyciąga nazwę strony oraz ścieżkę.
static BOOL parseLink(const wchar_t *in, wchar_t *url, wchar_t *host, wchar_t *path) {
    while (iswspace(*in)) in++;
    size_t n = wcslen(in);
    while (n && iswspace(in[n - 1])) n--;
    if (!n || n > MAX_LINK) return FALSE;
    for (size_t i = 0; i < n; i++)
        if (in[i] <= L' ') return FALSE;

    wchar_t *out = url;
    wchar_t text[MAX_LINK + 1];
    wmemcpy(text, in, n);
    text[n] = 0;
    if (!wcsstr(text, L"://") || wcscspn(text, L"/?#") < (size_t)(wcsstr(text, L"://") - text)) {
        wcscpy(out, L"https://");
        out += 8;
    }
    wcscpy(out, text);

    URL_COMPONENTSW c = { .dwStructSize = sizeof c };
    c.lpszHostName = host;  c.dwHostNameLength = 256;
    c.lpszUrlPath = path;   c.dwUrlPathLength = MAX_LINK + 16;
    if (!InternetCrackUrlW(url, 0, 0, &c)) return FALSE;
    if (c.nScheme != INTERNET_SCHEME_HTTP && c.nScheme != INTERNET_SCHEME_HTTPS) return FALSE;
    const wchar_t *dot = wcschr(host, L'.');
    return (dot && dot != host) || !_wcsicmp(host, L"localhost");
}

// anydesk.com + /pl -> anydesk.com-pl
static void makeName(const wchar_t *host, const wchar_t *path, wchar_t *name) {
    int n = 0;
    if (!_wcsnicmp(host, L"www.", 4)) host += 4;
    for (int part = 0; part < 2; part++)
        for (const wchar_t *s = part ? path : host; *s && *s != L'?' && *s != L'#' && n < 80; s++) {
            if (IsCharAlphaNumericW(*s) || *s == L'.') name[n++] = *s;
            else if (n && name[n - 1] != L'-') name[n++] = L'-';
        }
    while (n && (name[n - 1] == L'-' || name[n - 1] == L'.')) n--;
    name[n] = 0;
}

static void escapeHtml(const wchar_t *s, wchar_t *out) {
    for (; *s; s++) {
        if (wcschr(L"&<>\"'", *s)) out += swprintf(out, 8, L"&#%d;", *s);
        else *out++ = *s;
    }
    *out = 0;
}

static BOOL writeFile(HANDLE f, const wchar_t *url) {
    static wchar_t href[(MAX_LINK + 16) * 6], html[(MAX_LINK + 16) * 20];
    static char utf8[sizeof html * 2];
    escapeHtml(url, href);
    swprintf(html, ARRAYSIZE(html),
        L"<!DOCTYPE html>\r\n<html lang=\"pl\">\r\n<head>\r\n<meta charset=\"utf-8\">\r\n"
        L"<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\r\n"
        L"<meta http-equiv=\"refresh\" content=\"0; url=%ls\">\r\n<title>Otwieram stronę</title>\r\n</head>\r\n"
        L"<body>\r\n<p>Otwieram stronę: <a href=\"%ls\">%ls</a></p>\r\n</body>\r\n</html>\r\n", href, href, href);
    int len = WideCharToMultiByte(CP_UTF8, 0, html, -1, utf8, sizeof utf8, NULL, NULL) - 1;
    DWORD written;
    return len > 0 && WriteFile(f, utf8, len, &written, NULL) && written == (DWORD)len;
}

static void makeFile(void) {
    wchar_t text[MAX_LINK + 2], url[MAX_LINK + 16], host[256], path[MAX_LINK + 16];
    wchar_t name[128], desktop[MAX_PATH], file[MAX_PATH + 160], msg[300];
    GetWindowTextW(hLink, text, ARRAYSIZE(text));
    if (!parseLink(text, url, host, path)) {
        setStatus(TRUE, text[0] ? L"To nie wygląda na link do strony.\nPrzykład: https://anydesk.com/pl"
                                : L"Najpierw wklej link.");
        SetFocus(hLink);
        return;
    }
    makeName(host, path, name);
    HANDLE f = INVALID_HANDLE_VALUE;
    if (SHGetFolderPathW(NULL, CSIDL_DESKTOPDIRECTORY, NULL, 0, desktop) == S_OK)
        // Istniejących plików nie nadpisujemy: kolejne dostają (2), (3)...
        for (int i = 1; i < 1000; i++) {
            if (i == 1) swprintf(file, ARRAYSIZE(file), L"%ls\\%ls.html", desktop, name);
            else swprintf(file, ARRAYSIZE(file), L"%ls\\%ls (%d).html", desktop, name, i);
            f = CreateFileW(file, GENERIC_WRITE, 0, NULL, CREATE_NEW, FILE_ATTRIBUTE_NORMAL, NULL);
            if (f != INVALID_HANDLE_VALUE || GetLastError() != ERROR_FILE_EXISTS) break;
        }
    BOOL ok = f != INVALID_HANDLE_VALUE && writeFile(f, url);
    if (f != INVALID_HANDLE_VALUE) CloseHandle(f);
    if (!ok) {
        if (f != INVALID_HANDLE_VALUE) DeleteFileW(file);
        setStatus(TRUE, L"Nie udało się zapisać pliku na pulpicie.");
        return;
    }
    swprintf(msg, ARRAYSIZE(msg), L"Gotowe. Plik jest na pulpicie:\n%ls", wcsrchr(file, L'\\') + 1);
    setStatus(FALSE, msg);
}

static HWND add(HWND parent, const wchar_t *cls, const wchar_t *text, DWORD style, DWORD ex,
                int x, int y, int w, int h, int id, HFONT f) {
    HWND c = CreateWindowExW(ex, cls, text, WS_CHILD | WS_VISIBLE | style, px(x), px(y), px(w), px(h),
                             parent, (HMENU)(INT_PTR)id, GetModuleHandleW(NULL), NULL);
    SendMessageW(c, WM_SETFONT, (WPARAM)f, TRUE);
    return c;
}

static LRESULT CALLBACK wndProc(HWND w, UINT m, WPARAM wp, LPARAM lp) {
    switch (m) {
    case WM_CREATE:
        add(w, L"STATIC", L"Link do pliku", 0, 0, 24, 18, 472, 36, 0, fontTitle);
        add(w, L"STATIC", L"&Wklej link do strony:", 0, 0, 24, 64, 472, 22, 0, font);
        hLink = add(w, L"EDIT", L"", WS_TABSTOP | ES_AUTOHSCROLL, WS_EX_CLIENTEDGE, 24, 90, 340, 30, ID_LINK, font);
        SendMessageW(hLink, EM_SETLIMITTEXT, MAX_LINK, 0);
        add(w, L"BUTTON", L"Zrób plik", WS_TABSTOP | BS_DEFPUSHBUTTON, 0, 374, 89, 122, 32, IDOK, font);
        hStatus = add(w, L"STATIC", L"", SS_NOPREFIX, 0, 24, 134, 472, 48, ID_STATUS, font);
        return 0;
    case WM_SETFOCUS:
        SetFocus(hLink);
        return 0;
    case WM_COMMAND:
        if (LOWORD(wp) == IDOK) makeFile();
        return 0;
    case WM_CTLCOLORSTATIC:
        SetBkMode((HDC)wp, TRANSPARENT);
        SetTextColor((HDC)wp, (HWND)lp == hStatus && isError ? RGB(170, 20, 20) : GetSysColor(COLOR_WINDOWTEXT));
        return (LRESULT)GetSysColorBrush(COLOR_WINDOW);
    case WM_DESTROY:
        PostQuitMessage(0);
        return 0;
    }
    return DefWindowProcW(w, m, wp, lp);
}

int WINAPI wWinMain(HINSTANCE inst, HINSTANCE prev, PWSTR cmd, int show) {
    HDC dc = GetDC(NULL);
    dpi = GetDeviceCaps(dc, LOGPIXELSY);
    ReleaseDC(NULL, dc);
    font = CreateFontW(-px(16), 0, 0, 0, FW_NORMAL, 0, 0, 0, DEFAULT_CHARSET, 0, 0, CLEARTYPE_QUALITY, 0, L"Segoe UI");
    fontTitle = CreateFontW(-px(26), 0, 0, 0, FW_SEMIBOLD, 0, 0, 0, DEFAULT_CHARSET, 0, 0, CLEARTYPE_QUALITY, 0, L"Segoe UI");

    WNDCLASSW wc = { .lpfnWndProc = wndProc, .hInstance = inst, .lpszClassName = L"LinkDoPliku",
                     .hCursor = LoadCursorW(NULL, (LPCWSTR)IDC_ARROW), .hIcon = LoadIconW(inst, MAKEINTRESOURCEW(1)),
                     .hbrBackground = GetSysColorBrush(COLOR_WINDOW) };
    RegisterClassW(&wc);
    DWORD style = WS_OVERLAPPED | WS_CAPTION | WS_SYSMENU | WS_MINIMIZEBOX;
    RECT r = { 0, 0, px(520), px(200) };
    AdjustWindowRect(&r, style, FALSE);
    HWND w = CreateWindowExW(0, wc.lpszClassName, L"Link do pliku", style, CW_USEDEFAULT, CW_USEDEFAULT,
                             r.right - r.left, r.bottom - r.top, NULL, NULL, inst, NULL);
    if (!w) return 1;
    ShowWindow(w, show);

    MSG msg;
    while (GetMessageW(&msg, NULL, 0, 0) > 0)
        if (!IsDialogMessageW(w, &msg)) {
            TranslateMessage(&msg);
            DispatchMessageW(&msg);
        }
    return 0;
}
