#!/bin/sh
# Lance le cerveau visuel depuis ce dossier (Linux; aussi utilisé par Cerveau.command sur macOS).
# Premier lancement : crée l'environnement .venv et installe reelcortex (quelques minutes).
# Ensuite : met à jour les composants au besoin (rapide) et ouvre le cerveau dans le navigateur.
set -eu
ICI=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
cd "$ICI"
FR=0
case "${S2B_LANGUE:-${LC_ALL:-${LC_MESSAGES:-${LANG:-}}}}" in fr*) FR=1 ;; esac
if [ "$(uname -s)" = Darwin ] && [ -z "${S2B_LANGUE:-}" ]; then
  case "$(defaults read -g AppleLocale 2>/dev/null || true)" in fr*) FR=1 ;; esac
fi
dire() { if [ "$FR" = 1 ]; then echo "$1"; else echo "$2"; fi; }

if [ ! -x .venv/bin/python ]; then
  PY=""
  for c in python3.13 python3.12 python3.11 python3; do
    if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)' 2>/dev/null; then
      PY=$c; break
    fi
  done
  if [ -n "$PY" ]; then
    dire "Création de l'environnement (.venv)…" "Creating the environment (.venv)…"
    "$PY" -m venv .venv
  elif command -v uv >/dev/null 2>&1; then
    uv venv --python ">=3.11,<3.14" .venv
    .venv/bin/python -m ensurepip -q >/dev/null 2>&1 || true
  else
    dire "Python 3.11 ou plus récent est introuvable. Installe-le (ou lance install.sh), puis réessaie." \
         "Python 3.11 or newer was not found. Install it (or run install.sh), then try again."
    exit 1
  fi
  dire "Installation des composants (quelques minutes la première fois)…" "Installing components (a few minutes the first time)…"
fi
.venv/bin/python -m pip show -q shorts2brain >/dev/null 2>&1 && .venv/bin/python -m pip uninstall -y -q shorts2brain >/dev/null 2>&1 || true  # ancien nom (avant 0.3.0)
.venv/bin/python -m pip install -q -e "$ICI" >/dev/null 2>&1 || .venv/bin/python -m pip install -e "$ICI"
exec .venv/bin/s2b ouvrir "$@"
