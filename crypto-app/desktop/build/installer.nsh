; Dodatkowe kroki instalatora KryptoPortfel
!macro customInstall
  ; Wpis w „Programy i funkcje” – wydawca i link pomocy
  WriteRegStr SHELL_CONTEXT "Software\Microsoft\Windows\CurrentVersion\Uninstall\${UNINSTALL_APP_KEY}" "Publisher" "KryptoPortfel"
  WriteRegStr SHELL_CONTEXT "Software\Microsoft\Windows\CurrentVersion\Uninstall\${UNINSTALL_APP_KEY}" "HelpLink" "https://github.com/maqrato60/panel"
!macroend

!macro customUnInstall
  ${ifNot} ${isUpdated}
    MessageBox MB_OK|MB_ICONINFORMATION "Twoje dane (konta, ustawienia i zaszyfrowany portfel) zostały zachowane w folderze:$\r$\n$APPDATA\KryptoPortfel$\r$\n$\r$\nJeśli chcesz je usunąć, skasuj ten folder ręcznie – ale najpierw upewnij się, że masz zapisaną frazę odzyskiwania portfela!"
  ${endIf}
!macroend

; Strona powitalna (z grafiką z boku) przed umową licencyjną
!macro customWelcomePage
  !define MUI_WELCOMEPAGE_TITLE "Witaj w instalatorze KryptoPortfel ${VERSION}"
  !define MUI_WELCOMEPAGE_TEXT "Ten kreator zainstaluje KryptoPortfel na Twoim komputerze.$\r$\n$\r$\nKryptoPortfel to rynek kryptowalut na żywo, handel (konto demo lub Binance) oraz Twój własny portfel BTC, ETH i BNB.$\r$\n$\r$\nZalecane jest zamknięcie innych aplikacji przed kontynuowaniem.$\r$\n$\r$\nKliknij Dalej, aby kontynuować."
  !insertmacro MUI_PAGE_WELCOME
!macroend
