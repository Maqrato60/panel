#!/bin/bash
# Pobiera najnowsze Formularze z GitHuba i instaluje je na miejscu starych. Dane, domena i port zostają.
# Użycie na serwerze:  sudo formularze-aktualizuj
# Pierwsza instalacja:  sudo bash aktualizuj.sh formularze.twojadomena.pl [port]
set -euo pipefail

# Cały skrypt jest w funkcji, bo instalacja podmienia ten plik w trakcie działania.
main() {
  local repo="${REPO:-https://github.com/Maqrato60/panel.git}" branch="${GALAZ:-claude/confident-bardeen-w7qaxx}"
  [ "$(id -u)" = 0 ] || { echo "Uruchom przez sudo."; exit 1; }
  if ! command -v git >/dev/null; then
    apt-get -o DPkg::Lock::Timeout=900 update -q
    apt-get -o DPkg::Lock::Timeout=900 install -y -q git
  fi
  TMP="$(mktemp -d)"
  trap 'rm -rf "$TMP"' EXIT
  echo "== Pobieranie"
  # Gdy gałąź robocza zniknie po scaleniu, aktualizacje idą z gałęzi głównej. Kod 2 oznacza, że takiej gałęzi nie ma.
  local found=0
  git ls-remote --exit-code --heads "$repo" "refs/heads/$branch" >/dev/null || found=$?
  [ "$found" != 2 ] || branch=main
  # W repozytorium są też duże filmy, więc pobieramy tylko folder formularze.
  git clone --quiet --no-checkout --depth 1 --filter=blob:none --branch "$branch" "$repo" "$TMP/repo"
  git -C "$TMP/repo" config core.sparseCheckout true
  mkdir -p "$TMP/repo/.git/info"
  echo '/formularze/' > "$TMP/repo/.git/info/sparse-checkout"
  git -C "$TMP/repo" checkout --quiet "$branch"
  [ -f "$TMP/repo/formularze/deploy/install.sh" ] || { echo "Na gałęzi $branch nie ma folderu formularze. Nic nie zostało zmienione."; exit 1; }
  bash "$TMP/repo/formularze/deploy/install.sh" "$@"
}

main "$@"
exit
