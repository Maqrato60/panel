package main

// Pobiera stronę razem z plikami, których potrzebuje (style, skrypty,
// obrazki, czcionki), i zapisuje ją w folderze:
//
//	folder/index.html
//	folder/pliki/...
//
// Adresy w HTML i CSS są przepisywane na pliki lokalne, a zwykłe linki
// do innych stron na pełne adresy, żeby dalej działały.

import (
	"bytes"
	"context"
	"errors"
	"fmt"
	"io"
	"mime"
	"net/http"
	"net/http/cookiejar"
	"net/url"
	"os"
	"path"
	"path/filepath"
	"regexp"
	"strings"
	"sync"
	"time"

	"golang.org/x/net/html"
	"golang.org/x/net/html/atom"
	"golang.org/x/net/html/charset"
)

const (
	userAgent     = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36"
	maxPage       = 20 << 20
	maxFile       = 30 << 20
	maxTotal      = 300 << 20
	maxFiles      = 600
	workers       = 8
	folderPlikow  = "pliki"
	requestTimout = 30 * time.Second
)

// BladStrony to błąd do pokazania użytkownikowi wprost.
type BladStrony struct{ Tekst string }

func (e *BladStrony) Error() string { return e.Tekst }

// Wynik opisuje zapisaną stronę.
type Wynik struct {
	Folder    string
	Pobrane   int
	Nieudane  int
	Pominiete int
}

// NormalizujLink dopisuje https:// i sprawdza, czy to link do strony.
func NormalizujLink(tekst string) (*url.URL, error) {
	tekst = strings.TrimSpace(tekst)
	if tekst == "" {
		return nil, &BladStrony{"Najpierw wklej link."}
	}
	zly := &BladStrony{"To nie wygląda na link do strony.\nPrzykład: https://www.python.org"}
	if strings.ContainsAny(tekst, " \t\r\n") {
		return nil, zly
	}
	if i := strings.Index(tekst, "://"); i < 0 || strings.ContainsAny(tekst[:i], "/?#") {
		tekst = "https://" + tekst
	}
	u, err := url.Parse(tekst)
	if err != nil || (u.Scheme != "http" && u.Scheme != "https") {
		return nil, zly
	}
	h := u.Hostname()
	if h != "localhost" && (!strings.Contains(h, ".") || strings.HasPrefix(h, ".")) {
		return nil, zly
	}
	u.Fragment = ""
	return u, nil
}

// NazwaFolderu: https://www.python.org/downloads/ -> python.org-downloads
func NazwaFolderu(u *url.URL) string {
	s := strings.TrimPrefix(u.Hostname(), "www.") + u.Path
	return bezpiecznaNazwa(s, 80, "strona")
}

var zleZnaki = regexp.MustCompile(`[^\p{L}\p{N}._]+`)

func bezpiecznaNazwa(s string, max int, domyslna string) string {
	s = zleZnaki.ReplaceAllString(s, "-")
	if r := []rune(s); len(r) > max {
		s = string(r[:max])
	}
	s = strings.Trim(s, "-.")
	if s == "" {
		return domyslna
	}
	// Nazwy zarezerwowane w Windows (CON, NUL, COM1...).
	baza := strings.ToUpper(strings.SplitN(s, ".", 2)[0])
	switch baza {
	case "CON", "PRN", "AUX", "NUL", "COM1", "COM2", "COM3", "COM4", "LPT1", "LPT2", "LPT3":
		s = "_" + s
	}
	return s
}

// WolnyFolder tworzy katalog nazwa, a gdy zajęty: "nazwa (2)", "nazwa (3)"...
func WolnyFolder(rodzic, nazwa string) (string, error) {
	for i := 1; i < 1000; i++ {
		f := filepath.Join(rodzic, nazwa)
		if i > 1 {
			f = filepath.Join(rodzic, fmt.Sprintf("%s (%d)", nazwa, i))
		}
		err := os.Mkdir(f, 0o755)
		if err == nil {
			return f, nil
		}
		if !errors.Is(err, os.ErrExist) {
			return "", err
		}
	}
	return "", errors.New("za dużo folderów o tej nazwie")
}

type zapisywacz struct {
	ctx     context.Context
	klient  *http.Client
	folder  string
	postep  func(string)
	strona  *url.URL // adres strony po przekierowaniach
	baza    *url.URL // względem tego liczone są adresy (<base href>)
	mu      sync.Mutex
	nazwy   map[string]string // adres -> nazwa pliku
	zajete  map[string]bool   // nazwy plików (małe litery)
	razem   int64
	wynik   Wynik
	wg      sync.WaitGroup
	kolejka chan zadanie
}

type zadanie struct {
	adres, nazwa string
	css          bool
}

// ZapiszStrone pobiera stronę i zapisuje ją w nowym folderze w rodzic.
func ZapiszStrone(ctx context.Context, link *url.URL, rodzic string, postep func(string)) (*Wynik, error) {
	jar, _ := cookiejar.New(nil)
	z := &zapisywacz{
		ctx:    ctx,
		klient: &http.Client{Jar: jar, Timeout: requestTimout},
		postep: postep,
		nazwy:  map[string]string{},
		zajete: map[string]bool{},
	}

	postep("Pobieram stronę…")
	tresc, koncowy, err := z.pobierzStrone(link)
	if err != nil {
		return nil, err
	}
	z.strona, z.baza = koncowy, koncowy

	doc, err := html.Parse(bytes.NewReader(tresc))
	if err != nil {
		return nil, &BladStrony{"Nie udało się odczytać kodu tej strony."}
	}

	z.folder, err = WolnyFolder(rodzic, NazwaFolderu(link))
	if err != nil {
		return nil, &BladStrony{"Nie udało się utworzyć folderu: " + err.Error()}
	}
	z.wynik.Folder = z.folder
	if err := os.Mkdir(filepath.Join(z.folder, folderPlikow), 0o755); err != nil {
		return nil, &BladStrony{"Nie udało się utworzyć folderu: " + err.Error()}
	}

	z.kolejka = make(chan zadanie, maxFiles+16)
	for i := 0; i < workers; i++ {
		go z.pracownik()
	}
	z.przerobHTML(doc)
	// Strona zostaje zapisana, zanim pobiorą się wszystkie pliki: gdyby
	// coś się zawiesiło, użytkownik ma już przynajmniej index.html.
	var buf bytes.Buffer
	if err := html.Render(&buf, doc); err != nil {
		return nil, err
	}
	if err := os.WriteFile(filepath.Join(z.folder, "index.html"), buf.Bytes(), 0o644); err != nil {
		return nil, &BladStrony{"Nie udało się zapisać pliku: " + err.Error()}
	}

	gotowe := make(chan struct{})
	go func() { z.wg.Wait(); close(gotowe) }()
	t := time.NewTicker(300 * time.Millisecond)
	defer t.Stop()
	for petla := true; petla; {
		select {
		case <-gotowe:
			petla = false
		case <-t.C:
			z.mu.Lock()
			n, w := z.wynik.Pobrane+z.wynik.Nieudane, len(z.nazwy)
			z.mu.Unlock()
			postep(fmt.Sprintf("Pobieram pliki strony: %d z %d…", n, w))
		}
	}
	close(z.kolejka)
	if ctx.Err() != nil {
		return nil, &BladStrony{"Przerwano."}
	}
	return &z.wynik, nil
}

func (z *zapisywacz) zapytanie(adres, referer string) (*http.Response, error) {
	req, err := http.NewRequestWithContext(z.ctx, http.MethodGet, adres, nil)
	if err != nil {
		return nil, err
	}
	req.Header.Set("User-Agent", userAgent)
	req.Header.Set("Accept-Language", "pl-PL,pl;q=0.9,en;q=0.8")
	if referer != "" {
		req.Header.Set("Referer", referer)
	} else {
		req.Header.Set("Accept", "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8")
	}
	return z.klient.Do(req)
}

func (z *zapisywacz) pobierzStrone(link *url.URL) ([]byte, *url.URL, error) {
	resp, err := z.zapytanie(link.String(), "")
	if err != nil {
		if z.ctx.Err() != nil {
			return nil, nil, &BladStrony{"Przerwano."}
		}
		return nil, nil, &BladStrony{"Nie udało się połączyć ze stroną.\nSprawdź link i internet."}
	}
	defer resp.Body.Close()
	surowe, err := io.ReadAll(io.LimitReader(resp.Body, maxPage+1))
	if err != nil {
		return nil, nil, &BladStrony{"Połączenie zerwało się w trakcie pobierania."}
	}
	if resp.Header.Get("Cf-Mitigated") == "challenge" || ((resp.StatusCode == 403 || resp.StatusCode == 503) && bytes.Contains(surowe, []byte("challenge-platform"))) {
		return nil, nil, &BladStrony{"Ta strona blokuje programy do pobierania stron (zabezpieczenie Cloudflare).\nOtwórz ją w przeglądarce i naciśnij Ctrl+S."}
	}
	if resp.StatusCode != http.StatusOK {
		return nil, nil, &BladStrony{fmt.Sprintf("Strona odpowiedziała błędem %d (%s).", resp.StatusCode, http.StatusText(resp.StatusCode))}
	}
	if len(surowe) > maxPage {
		return nil, nil, &BladStrony{"Ta strona jest za duża."}
	}
	typ, _, _ := mime.ParseMediaType(resp.Header.Get("Content-Type"))
	if typ != "" && typ != "text/html" && typ != "application/xhtml+xml" {
		return nil, nil, &BladStrony{"Pod tym linkiem nie ma strony, tylko plik (" + typ + ")."}
	}
	r, err := charset.NewReader(bytes.NewReader(surowe), resp.Header.Get("Content-Type"))
	if err != nil {
		return surowe, resp.Request.URL, nil
	}
	utf8, err := io.ReadAll(r)
	if err != nil {
		return surowe, resp.Request.URL, nil
	}
	return utf8, resp.Request.URL, nil
}

// --- przerabianie HTML ---

func attr(n *html.Node, klucz string) (string, bool) {
	for _, a := range n.Attr {
		if a.Namespace == "" && strings.EqualFold(a.Key, klucz) {
			return a.Val, true
		}
	}
	return "", false
}

func (z *zapisywacz) przerobHTML(doc *html.Node) {
	var usun []*html.Node
	var head *html.Node
	var odwiedz func(*html.Node)
	odwiedz = func(n *html.Node) {
		if n.Type == html.ElementNode {
			switch n.DataAtom {
			case atom.Head:
				if head == nil {
					head = n
				}
			case atom.Base:
				// Tylko pierwszy <base> się liczy; i tak go usuwamy, bo
				// adresy w kopii są już pełne albo lokalne.
				if h, ok := attr(n, "href"); ok && z.baza == z.strona {
					if b, err := z.strona.Parse(strings.TrimSpace(h)); err == nil {
						z.baza = b
					}
				}
				usun = append(usun, n)
			case atom.Meta:
				he, _ := attr(n, "http-equiv")
				_, ch := attr(n, "charset")
				he = strings.ToLower(he)
				if ch || he == "content-type" || he == "content-security-policy" || he == "refresh" {
					usun = append(usun, n)
				}
			case atom.Style:
				if n.FirstChild != nil && n.FirstChild.Type == html.TextNode {
					n.FirstChild.Data = z.przerobCSS(n.FirstChild.Data, z.baza, folderPlikow+"/")
				}
			}
			z.przerobAtrybuty(n)
		}
		for c := n.FirstChild; c != nil; c = c.NextSibling {
			odwiedz(c)
		}
	}
	odwiedz(doc)
	for _, n := range usun {
		n.Parent.RemoveChild(n)
	}
	if head != nil {
		meta := &html.Node{Type: html.ElementNode, Data: "meta", DataAtom: atom.Meta,
			Attr: []html.Attribute{{Key: "charset", Val: "utf-8"}}}
		head.InsertBefore(meta, head.FirstChild)
		head.InsertBefore(&html.Node{Type: html.CommentNode,
			Data: " Zapisano z " + strings.ReplaceAll(z.strona.String(), "--", "%2D%2D") + " "}, meta.NextSibling)
	}
}

func (z *zapisywacz) przerobAtrybuty(n *html.Node) {
	rel, _ := attr(n, "rel")
	rel = " " + strings.ToLower(rel) + " "
	as, _ := attr(n, "as")
	tag := n.Data
	lokalny := "" // rodzaj pobieranego pliku
	switch tag {
	case "link":
		switch {
		case strings.Contains(rel, " stylesheet "):
			lokalny = "css"
		case strings.Contains(rel, "icon") || strings.Contains(rel, " manifest "):
			lokalny = "plik"
		case strings.Contains(rel, "preload") || strings.Contains(rel, "modulepreload"):
			switch as {
			case "style":
				lokalny = "css"
			case "script":
				lokalny = "js"
			case "font", "image", "":
				lokalny = "plik"
			}
			if strings.Contains(rel, "modulepreload") {
				lokalny = "js"
			}
		}
	case "script":
		lokalny = "js"
	}

	zostaw := n.Attr[:0]
	for _, a := range n.Attr {
		k := strings.ToLower(a.Key)
		if a.Namespace == "" && (k == "integrity" || k == "nonce" || k == "crossorigin") {
			continue // skróty plików i nonce nie pasowałyby do kopii
		}
		switch {
		case k == "style":
			a.Val = z.przerobCSS(a.Val, z.baza, folderPlikow+"/")
		case k == "srcset" || k == "data-srcset" || k == "imagesrcset":
			a.Val = z.przerobSrcset(a.Val)
		case k == "href" && (tag == "link") && lokalny != "":
			a.Val = z.lokalnie(a.Val, lokalny)
		case k == "src" && lokalny == "js":
			a.Val = z.lokalnie(a.Val, "js")
		case (k == "src" || k == "data-src" || k == "poster" || k == "data-lazy-src" || k == "data-original") &&
			(tag == "img" || tag == "source" || tag == "video" || tag == "audio" || tag == "track" || tag == "input" || tag == "embed"):
			a.Val = z.lokalnie(a.Val, "plik")
		case (k == "href" || (a.Namespace == "xlink" && k == "href")) && tag == "image":
			a.Val = z.lokalnie(a.Val, "plik")
		case k == "href" || k == "src" || k == "action" || k == "cite" || (k == "data" && tag == "object"):
			if abs := z.absolutny(a.Val); abs != "" {
				a.Val = abs
			}
		}
		zostaw = append(zostaw, a)
	}
	n.Attr = zostaw
}

func (z *zapisywacz) przerobSrcset(v string) string {
	czesci := strings.Split(v, ",")
	for i, c := range czesci {
		pola := strings.Fields(c)
		if len(pola) == 0 {
			continue
		}
		pola[0] = z.lokalnie(pola[0], "plik")
		czesci[i] = strings.Join(pola, " ")
	}
	return strings.Join(czesci, ", ")
}

func (z *zapisywacz) absolutny(v string) string {
	v = strings.TrimSpace(v)
	if v == "" || strings.HasPrefix(v, "#") {
		return ""
	}
	u, err := z.baza.Parse(v)
	if err != nil || (u.Scheme != "http" && u.Scheme != "https") {
		return ""
	}
	return u.String()
}

// lokalnie zleca pobranie pliku i zwraca jego ścieżkę względem index.html.
func (z *zapisywacz) lokalnie(v, rodzaj string) string {
	if n := z.dodaj(z.baza, v, rodzaj); n != "" {
		return folderPlikow + "/" + n
	}
	if abs := z.absolutny(v); abs != "" {
		return abs
	}
	return v
}

// --- CSS ---

var (
	cssURL     = regexp.MustCompile(`(?i)url\(\s*(?:"([^"]*)"|'([^']*)'|([^)'"\s]*))\s*\)`)
	cssCharset = regexp.MustCompile(`(?i)^\s*@charset\s+["'][^"']*["']\s*;`)
	cssImport  = regexp.MustCompile(`(?i)@import\s+(?:"([^"]*)"|'([^']*)')`)
)

// przerobCSS przepisuje url(...) i @import; prefiks to ścieżka do folderu
// plików z miejsca, gdzie stoi ten CSS ("pliki/" w HTML, "" w pliki/*.css).
func (z *zapisywacz) przerobCSS(css string, baza *url.URL, prefiks string) string {
	zamien := func(re *regexp.Regexp, rodzaj func(string) string, format string) {
		css = re.ReplaceAllStringFunc(css, func(m string) string {
			g := re.FindStringSubmatch(m)
			adres := g[1] + g[2]
			if len(g) > 3 {
				adres += g[3]
			}
			if n := z.dodaj(baza, adres, rodzaj(adres)); n != "" {
				return fmt.Sprintf(format, prefiks+n)
			}
			if u, err := baza.Parse(strings.TrimSpace(adres)); err == nil && (u.Scheme == "http" || u.Scheme == "https") {
				return fmt.Sprintf(format, u.String())
			}
			return m
		})
	}
	zamien(cssImport, func(string) string { return "css" }, `@import "%s"`)
	zamien(cssURL, func(a string) string {
		if strings.HasSuffix(strings.ToLower(strings.SplitN(a, "?", 2)[0]), ".css") {
			return "css"
		}
		return "plik"
	}, `url("%s")`)
	return css
}

// --- pobieranie plików ---

var znaneRozszerzenia = map[string]bool{
	".css": true, ".js": true, ".mjs": true, ".json": true, ".webmanifest": true,
	".png": true, ".jpg": true, ".jpeg": true, ".gif": true, ".webp": true, ".avif": true, ".svg": true, ".ico": true, ".bmp": true,
	".woff": true, ".woff2": true, ".ttf": true, ".otf": true, ".eot": true,
	".mp4": true, ".webm": true, ".ogg": true, ".mp3": true, ".wav": true, ".vtt": true, ".pdf": true,
}

// dodaj nadaje plikowi nazwę i wstawia go do kolejki. Pusty wynik: nie pobieramy.
func (z *zapisywacz) dodaj(baza *url.URL, v, rodzaj string) string {
	v = strings.TrimSpace(v)
	if v == "" || strings.HasPrefix(v, "#") || strings.HasPrefix(strings.ToLower(v), "data:") {
		return ""
	}
	u, err := baza.Parse(v)
	if err != nil || (u.Scheme != "http" && u.Scheme != "https") {
		return ""
	}
	u.Fragment = ""
	adres := u.String()

	z.mu.Lock()
	defer z.mu.Unlock()
	if n, ok := z.nazwy[adres]; ok {
		return n
	}
	if len(z.nazwy) >= maxFiles {
		z.wynik.Pominiete++
		return ""
	}
	ext := strings.ToLower(path.Ext(u.Path))
	baz := strings.TrimSuffix(path.Base(u.Path), path.Ext(u.Path))
	if !znaneRozszerzenia[ext] {
		baz, ext = path.Base(u.Path), ""
		switch rodzaj {
		case "css":
			ext = ".css"
		case "js":
			ext = ".js"
		}
	}
	baz = bezpiecznaNazwa(baz, 60, "plik")
	nazwa := baz + ext
	for i := 2; z.zajete[strings.ToLower(nazwa)]; i++ {
		nazwa = fmt.Sprintf("%s-%d%s", baz, i, ext)
	}
	z.zajete[strings.ToLower(nazwa)] = true
	z.nazwy[adres] = nazwa
	z.wg.Add(1)
	z.kolejka <- zadanie{adres: adres, nazwa: nazwa, css: rodzaj == "css" || ext == ".css"}
	return nazwa
}

func (z *zapisywacz) pracownik() {
	for zad := range z.kolejka {
		ok := z.ctx.Err() == nil && z.pobierz(zad)
		z.mu.Lock()
		if ok {
			z.wynik.Pobrane++
		} else {
			z.wynik.Nieudane++
		}
		z.mu.Unlock()
		z.wg.Done()
	}
}

func (z *zapisywacz) pobierz(zad zadanie) bool {
	resp, err := z.zapytanie(zad.adres, z.strona.String())
	if err != nil {
		return false
	}
	defer resp.Body.Close()
	if resp.StatusCode != http.StatusOK {
		return false
	}
	dane, err := io.ReadAll(io.LimitReader(resp.Body, maxFile+1))
	if err != nil || len(dane) > maxFile {
		return false
	}
	z.mu.Lock()
	z.razem += int64(len(dane))
	zaDuzo := z.razem > maxTotal
	z.mu.Unlock()
	if zaDuzo {
		return false
	}
	if zad.css {
		if r, err := charset.NewReader(bytes.NewReader(dane), resp.Header.Get("Content-Type")); err == nil {
			if d, err := io.ReadAll(r); err == nil {
				dane = d
			}
		}
		dane = cssCharset.ReplaceAll(dane, nil) // po przekodowaniu to już UTF-8
		dane = []byte(z.przerobCSS(string(dane), resp.Request.URL, ""))
	}
	return os.WriteFile(filepath.Join(z.folder, folderPlikow, zad.nazwa), dane, 0o644) == nil
}
