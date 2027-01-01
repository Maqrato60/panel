//go:build windows

package main

// Okno programu: pole na link, przycisk i napis ze stanem.
// Zapisana strona trafia do nowego folderu na pulpicie.

import (
	"context"
	"errors"
	"fmt"
	"runtime"
	"syscall"
	"unsafe"

	"golang.org/x/sys/windows"
)

var (
	user32   = windows.NewLazySystemDLL("user32.dll")
	gdi32    = windows.NewLazySystemDLL("gdi32.dll")
	kernel32 = windows.NewLazySystemDLL("kernel32.dll")

	pCreateWindowEx   = user32.NewProc("CreateWindowExW")
	pDefWindowProc    = user32.NewProc("DefWindowProcW")
	pRegisterClass    = user32.NewProc("RegisterClassW")
	pGetMessage       = user32.NewProc("GetMessageW")
	pIsDialogMessage  = user32.NewProc("IsDialogMessageW")
	pTranslateMessage = user32.NewProc("TranslateMessage")
	pDispatchMessage  = user32.NewProc("DispatchMessageW")
	pPostQuitMessage  = user32.NewProc("PostQuitMessage")
	pPostMessage      = user32.NewProc("PostMessageW")
	pSendMessage      = user32.NewProc("SendMessageW")
	pShowWindow       = user32.NewProc("ShowWindow")
	pSetWindowText    = user32.NewProc("SetWindowTextW")
	pGetWindowText    = user32.NewProc("GetWindowTextW")
	pGetWindowTextLen = user32.NewProc("GetWindowTextLengthW")
	pEnableWindow     = user32.NewProc("EnableWindow")
	pSetFocus         = user32.NewProc("SetFocus")
	pInvalidateRect   = user32.NewProc("InvalidateRect")
	pAdjustWindowRect = user32.NewProc("AdjustWindowRect")
	pLoadCursor       = user32.NewProc("LoadCursorW")
	pLoadIcon         = user32.NewProc("LoadIconW")
	pGetSysColor      = user32.NewProc("GetSysColor")
	pGetSysColorBrush = user32.NewProc("GetSysColorBrush")
	pGetDC            = user32.NewProc("GetDC")
	pReleaseDC        = user32.NewProc("ReleaseDC")
	pMessageBox       = user32.NewProc("MessageBoxW")
	pCreateFont       = gdi32.NewProc("CreateFontW")
	pSetBkMode        = gdi32.NewProc("SetBkMode")
	pSetTextColor     = gdi32.NewProc("SetTextColor")
	pGetDeviceCaps    = gdi32.NewProc("GetDeviceCaps")
	pGetModuleHandle  = kernel32.NewProc("GetModuleHandleW")
)

const (
	wsOverlapped    = 0x00000000
	wsCaption       = 0x00C00000
	wsSysMenu       = 0x00080000
	wsMinimizeBox   = 0x00020000
	wsChild         = 0x40000000
	wsVisible       = 0x10000000
	wsTabStop       = 0x00010000
	wsExClientEdge  = 0x00000200
	esAutoHScroll   = 0x0080
	bsDefPushButton = 0x0001
	ssNoPrefix      = 0x0080

	wmCreate         = 0x0001
	wmDestroy        = 0x0002
	wmSetFocus       = 0x0007
	wmClose          = 0x0010
	wmSetFont        = 0x0030
	wmCommand        = 0x0111
	wmCtlColorStatic = 0x0138
	wmApp            = 0x8000
	emSetLimitText   = 0x00C5
	emSetSel         = 0x00B1

	idOK          = 1
	idOtworz      = 101
	colorWindow   = 5
	colorWinText  = 8
	colorGrayText = 17
	logPixelsY    = 90
	cwUseDefault  = ^uintptr(0x7fffffff)
	idcArrow      = 32512
	mbIconWarning = 0x30
	mbYesNo       = 0x04
	idYes         = 6
)

type wndClass struct {
	style      uint32
	wndProc    uintptr
	clsExtra   int32
	wndExtra   int32
	instance   uintptr
	icon       uintptr
	cursor     uintptr
	background uintptr
	menuName   *uint16
	className  *uint16
}

type msg struct {
	hwnd    uintptr
	message uint32
	wParam  uintptr
	lParam  uintptr
	time    uint32
	pt      [2]int32
	private uint32
}

type rect struct{ left, top, right, bottom int32 }

// Stan okna. Wszystko poniżej zmienia tylko wątek okna; praca w tle
// przekazuje wyniki przez PostMessage.
var (
	okno, poleLink, przycisk, przyciskOtworz, napis uintptr
	czcionka, czcionkaTytul                         uintptr
	dpi                                             = 96
	rodzajNapisu                                    int // 0 zwykły, 1 błąd, 2 szary
	pracuje                                         bool
	anuluj                                          context.CancelFunc
	ostatniFolder                                   string
	komunikaty                                      = make(chan komunikat, 64)
)

type komunikat struct {
	rodzaj int
	tekst  string
	koniec bool
	folder string
}

func px(v int) uintptr { return uintptr(v * dpi / 96) }

func utf16(s string) *uint16 { p, _ := windows.UTF16PtrFromString(s); return p }

func ustawTekst(h uintptr, s string) { pSetWindowText.Call(h, uintptr(unsafe.Pointer(utf16(s)))) }

func ustawNapis(rodzaj int, s string) {
	rodzajNapisu = rodzaj
	ustawTekst(napis, s)
	pInvalidateRect.Call(napis, 0, 1)
}

func tekstPola(h uintptr) string {
	n, _, _ := pGetWindowTextLen.Call(h)
	buf := make([]uint16, n+1)
	pGetWindowText.Call(h, uintptr(unsafe.Pointer(&buf[0])), n+1)
	return windows.UTF16ToString(buf)
}

// wyslij przekazuje komunikat z pracy w tle do wątku okna.
func wyslij(k komunikat) {
	komunikaty <- k
	pPostMessage.Call(okno, wmApp, 0, 0)
}

func zacznij() {
	if pracuje {
		return
	}
	link, err := NormalizujLink(tekstPola(poleLink))
	if err != nil {
		ustawNapis(1, err.Error())
		pSetFocus.Call(poleLink)
		return
	}
	pulpit, err := windows.KnownFolderPath(windows.FOLDERID_Desktop, 0)
	if err != nil {
		ustawNapis(1, "Nie udało się znaleźć pulpitu.")
		return
	}
	pracuje = true
	pEnableWindow.Call(przycisk, 0)
	pEnableWindow.Call(poleLink, 0)
	pShowWindow.Call(przyciskOtworz, 0)
	ustawNapis(2, "Pobieram stronę…")
	var ctx context.Context
	ctx, anuluj = context.WithCancel(context.Background())
	go func() {
		w, err := ZapiszStrone(ctx, link, pulpit, func(s string) {
			select {
			case komunikaty <- komunikat{rodzaj: 2, tekst: s}:
				pPostMessage.Call(okno, wmApp, 0, 0)
			default: // okno nie nadąża: pomijamy ten stan
			}
		})
		if err != nil {
			var b *BladStrony
			if !errors.As(err, &b) {
				err = &BladStrony{"Coś poszło nie tak: " + err.Error()}
			}
			wyslij(komunikat{rodzaj: 1, tekst: err.Error(), koniec: true})
			return
		}
		t := fmt.Sprintf("Gotowe. Strona jest na pulpicie w folderze:\n%s", baseName(w.Folder))
		if w.Nieudane > 0 || w.Pominiete > 0 {
			t += fmt.Sprintf("\nNie pobrało się %d z %d plików strony.", w.Nieudane+w.Pominiete, w.Pobrane+w.Nieudane+w.Pominiete)
		}
		wyslij(komunikat{rodzaj: 0, tekst: t, koniec: true, folder: w.Folder})
	}()
}

func baseName(p string) string {
	for i := len(p) - 1; i >= 0; i-- {
		if p[i] == '\\' || p[i] == '/' {
			return p[i+1:]
		}
	}
	return p
}

func otworzFolder() {
	if ostatniFolder != "" {
		windows.ShellExecute(0, utf16("open"), utf16(ostatniFolder), nil, nil, windows.SW_SHOWNORMAL)
	}
}

func dodaj(klasa, tekst string, styl, ex uintptr, x, y, w, h int, id uintptr, f uintptr) uintptr {
	inst, _, _ := pGetModuleHandle.Call(0)
	hwnd, _, _ := pCreateWindowEx.Call(ex, uintptr(unsafe.Pointer(utf16(klasa))), uintptr(unsafe.Pointer(utf16(tekst))),
		wsChild|wsVisible|styl, px(x), px(y), px(w), px(h), okno, id, inst, 0)
	pSendMessage.Call(hwnd, wmSetFont, f, 1)
	return hwnd
}

func wndProc(hwnd, m, wp, lp uintptr) uintptr {
	switch m {
	case wmCreate:
		okno = hwnd
		dodaj("STATIC", "Link do pliku", 0, 0, 24, 16, 512, 36, 0, czcionkaTytul)
		dodaj("STATIC", "Wklej link, a program zapisze całą stronę z kodem na pulpicie.", ssNoPrefix, 0, 24, 54, 512, 22, 0, czcionka)
		poleLink = dodaj("EDIT", "", wsTabStop|esAutoHScroll, wsExClientEdge, 24, 88, 352, 30, 100, czcionka)
		pSendMessage.Call(poleLink, emSetLimitText, 4096, 0)
		przycisk = dodaj("BUTTON", "Zapisz stronę", wsTabStop|bsDefPushButton, 0, 386, 87, 150, 32, idOK, czcionka)
		napis = dodaj("STATIC", "", ssNoPrefix, 0, 24, 132, 512, 68, 0, czcionka)
		przyciskOtworz = dodaj("BUTTON", "Otwórz folder", wsTabStop, 0, 24, 204, 150, 32, idOtworz, czcionka)
		pShowWindow.Call(przyciskOtworz, 0)
		return 0
	case wmSetFocus:
		pSetFocus.Call(poleLink)
		return 0
	case wmCommand:
		switch wp & 0xffff {
		case idOK:
			zacznij()
		case idOtworz:
			otworzFolder()
		}
		return 0
	case wmApp:
		for {
			select {
			case k := <-komunikaty:
				if k.koniec {
					pracuje = false
					pEnableWindow.Call(przycisk, 1)
					pEnableWindow.Call(poleLink, 1)
					pSetFocus.Call(poleLink)
					pSendMessage.Call(poleLink, emSetSel, 0, ^uintptr(0))
					if k.folder != "" {
						ostatniFolder = k.folder
						pShowWindow.Call(przyciskOtworz, 1)
					}
				} else if !pracuje {
					continue // spóźniony stan po zakończeniu
				}
				ustawNapis(k.rodzaj, k.tekst)
			default:
				return 0
			}
		}
	case wmCtlColorStatic:
		pSetBkMode.Call(wp, 1)
		kolor, _, _ := pGetSysColor.Call(colorWinText)
		if lp == napis && rodzajNapisu == 1 {
			kolor = 0x1414AA // BGR: ciemnoczerwony
		}
		pSetTextColor.Call(wp, kolor)
		b, _, _ := pGetSysColorBrush.Call(colorWindow)
		return b
	case wmClose:
		if pracuje {
			r, _, _ := pMessageBox.Call(hwnd, uintptr(unsafe.Pointer(utf16("Strona jeszcze się zapisuje. Przerwać i zamknąć?"))),
				uintptr(unsafe.Pointer(utf16("Link do pliku"))), mbYesNo|mbIconWarning)
			if r != idYes {
				return 0
			}
			anuluj()
		}
	case wmDestroy:
		pPostQuitMessage.Call(0)
		return 0
	}
	r, _, _ := pDefWindowProc.Call(hwnd, m, wp, lp)
	return r
}

func main() {
	runtime.LockOSThread() // okno musi obsługiwać zawsze ten sam wątek
	dc, _, _ := pGetDC.Call(0)
	d, _, _ := pGetDeviceCaps.Call(dc, logPixelsY)
	pReleaseDC.Call(0, dc)
	if d > 0 {
		dpi = int(d)
	}
	font := func(size, weight int) uintptr {
		h, _, _ := pCreateFont.Call(uintptr(-int32(px(size))), 0, 0, 0, uintptr(weight), 0, 0, 0, 1, 0, 0, 5, 0,
			uintptr(unsafe.Pointer(utf16("Segoe UI"))))
		return h
	}
	czcionka, czcionkaTytul = font(16, 400), font(26, 600)

	inst, _, _ := pGetModuleHandle.Call(0)
	kursor, _, _ := pLoadCursor.Call(0, idcArrow)
	ikona, _, _ := pLoadIcon.Call(inst, 1)
	tlo, _, _ := pGetSysColorBrush.Call(colorWindow)
	klasa := utf16("LinkDoPliku")
	wc := wndClass{wndProc: syscall.NewCallback(wndProc), instance: inst, icon: ikona, cursor: kursor,
		background: tlo, className: klasa}
	pRegisterClass.Call(uintptr(unsafe.Pointer(&wc)))

	styl := uintptr(wsOverlapped | wsCaption | wsSysMenu | wsMinimizeBox)
	r := rect{0, 0, int32(px(560)), int32(px(252))}
	pAdjustWindowRect.Call(uintptr(unsafe.Pointer(&r)), styl, 0)
	h, _, _ := pCreateWindowEx.Call(0, uintptr(unsafe.Pointer(klasa)), uintptr(unsafe.Pointer(utf16("Link do pliku"))), styl,
		cwUseDefault, cwUseDefault, uintptr(r.right-r.left), uintptr(r.bottom-r.top), 0, 0, inst, 0)
	if h == 0 {
		return
	}
	pShowWindow.Call(h, windows.SW_SHOWNORMAL)

	var m msg
	for {
		r, _, _ := pGetMessage.Call(uintptr(unsafe.Pointer(&m)), 0, 0, 0)
		if int32(r) <= 0 {
			break
		}
		if ok, _, _ := pIsDialogMessage.Call(h, uintptr(unsafe.Pointer(&m))); ok == 0 {
			pTranslateMessage.Call(uintptr(unsafe.Pointer(&m)))
			pDispatchMessage.Call(uintptr(unsafe.Pointer(&m)))
		}
	}
}
