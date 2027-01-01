//go:build !windows

package main

// Wersja z wiersza poleceń (Linux/Mac), używana do testów:
//   go run . https://www.python.org ./wyniki

import (
	"context"
	"fmt"
	"os"
)

func main() {
	if len(os.Args) != 3 {
		fmt.Fprintln(os.Stderr, "użycie: linkdopliku LINK FOLDER")
		os.Exit(2)
	}
	link, err := NormalizujLink(os.Args[1])
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
	w, err := ZapiszStrone(context.Background(), link, os.Args[2], func(s string) { fmt.Fprintln(os.Stderr, s) })
	if err != nil {
		fmt.Fprintln(os.Stderr, "BŁĄD:", err)
		os.Exit(1)
	}
	fmt.Printf("%s\npobrane=%d nieudane=%d pominiete=%d\n", w.Folder, w.Pobrane, w.Nieudane, w.Pominiete)
}
