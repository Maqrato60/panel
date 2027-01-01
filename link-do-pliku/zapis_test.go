package main

import (
	"context"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func TestNormalizujLink(t *testing.T) {
	dobre := map[string]string{
		"https://anydesk.com/pl":       "https://anydesk.com/pl",
		"  strona.pl  ":                "https://strona.pl",
		"http://x.pl/a?b=1#c":          "http://x.pl/a?b=1",
		"strona.pl/?u=https://inna.pl": "https://strona.pl/?u=https://inna.pl",
	}
	for in, want := range dobre {
		u, err := NormalizujLink(in)
		if err != nil || u.String() != want {
			t.Errorf("%q: %v %v, chcę %q", in, u, err, want)
		}
	}
	for _, in := range []string{"", "abc", "javascript:alert(1)", "file:///c:/x", "bla bla.pl", "ftp://x.pl"} {
		if _, err := NormalizujLink(in); err == nil {
			t.Errorf("%q powinien być odrzucony", in)
		}
	}
}

func TestZapiszStrone(t *testing.T) {
	mux := http.NewServeMux()
	mux.HandleFunc("/", func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "text/html; charset=utf-8")
		w.Write([]byte(`<!doctype html><html><head><base href="/x/">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'">
<link rel="stylesheet" href="/css/a.css?v=1" integrity="sha-zle" crossorigin>
<script src="/app"></script><style>body{background:url('/img/tlo.png')}</style></head>
<body><img src="img/logo.png" srcset="/img/logo.png 1x, /img/duze.png 2x">
<a href="/kontakt">Kontakt</a><a href="#gora">Góra</a><img src="data:image/gif;base64,R0lGOD">
</body></html>`))
	})
	mux.HandleFunc("/css/a.css", func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "text/css")
		w.Write([]byte(`@import "b.css"; h1{background:url(../img/tlo.png)} @font-face{src:url("/f.woff2") format("woff2")}`))
	})
	for _, p := range []string{"/css/b.css", "/app", "/img/tlo.png", "/x/img/logo.png", "/img/logo.png", "/img/duze.png", "/f.woff2"} {
		mux.HandleFunc(p, func(w http.ResponseWriter, r *http.Request) { w.Write([]byte("dane " + r.URL.Path)) })
	}
	srv := httptest.NewServer(mux)
	defer srv.Close()

	link, _ := NormalizujLink(srv.URL + "/strona")
	dir := t.TempDir()
	w, err := ZapiszStrone(context.Background(), link, dir, func(string) {})
	if err != nil {
		t.Fatal(err)
	}
	if w.Pobrane != 8 || w.Nieudane != 0 {
		t.Errorf("pobrane=%d nieudane=%d, chcę 8 i 0", w.Pobrane, w.Nieudane)
	}
	czytaj := func(p string) string {
		b, err := os.ReadFile(filepath.Join(w.Folder, p))
		if err != nil {
			t.Fatal(err)
		}
		return string(b)
	}
	html := czytaj("index.html")
	for _, want := range []string{`href="pliki/a.css"`, `src="pliki/app.js"`, `url("pliki/tlo.png")`,
		`src="pliki/logo.png"`, `srcset="pliki/logo-2.png 1x, pliki/duze.png 2x"`, `href="` + srv.URL + `/kontakt"`,
		`href="#gora"`, `src="data:image/gif`, `<meta charset="utf-8"/>`} {
		if !strings.Contains(html, want) {
			t.Errorf("index.html bez %s:\n%s", want, html)
		}
	}
	for _, zle := range []string{"integrity", "crossorigin", "<base", "Content-Security-Policy"} {
		if strings.Contains(html, zle) {
			t.Errorf("index.html dalej ma %s", zle)
		}
	}
	css := czytaj("pliki/a.css")
	if css != `@import "b.css"; h1{background:url("tlo.png")} @font-face{src:url("f.woff2") format("woff2")}` {
		t.Errorf("a.css: %s", css)
	}
	if czytaj("pliki/logo.png") != "dane /x/img/logo.png" {
		t.Error("<base href> nie został uwzględniony")
	}
	if czytaj("pliki/f.woff2") != "dane /f.woff2" {
		t.Error("zła czcionka")
	}
	// Drugi zapis tej samej strony idzie do nowego folderu.
	w2, err := ZapiszStrone(context.Background(), link, dir, func(string) {})
	if err != nil || filepath.Base(w2.Folder) != filepath.Base(w.Folder)+" (2)" {
		t.Errorf("drugi folder: %v %v", w2, err)
	}
}
