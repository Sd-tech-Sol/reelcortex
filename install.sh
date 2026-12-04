#!/bin/sh
# shorts2brain — installation en une commande (Linux et macOS), sans administrateur.
#
#   curl -LsSf https://raw.githubusercontent.com/Sd-tech-Sol/shorts2brain/main/install.sh | sh
#
# - Installe avec uv (installé au besoin dans ~/.local/bin), sinon avec Python + venv + pip.
# - Crée un raccourci : menu des applications (Linux) ou ~/Applications/Cerveau shorts2brain.app (macOS).
# - Peut être relancé sans risque (met à jour). Ne touche jamais à ton cerveau ni à tes réglages.
# Variables : S2B_SOURCE (dossier, roue .whl ou URL à installer à la place du dépôt public),
#             S2B_LANGUE (fr | en), S2B_SANS_RACCOURCI=1, S2B_SANS_UV=1 (forcer pip).
set -eu

DEPOT_URL="https://github.com/Sd-tech-Sol/shorts2brain"
API_URL="https://api.github.com/repos/Sd-tech-Sol/shorts2brain/releases/latest"
PAQUET="shorts2brain"
PYTHONS=">=3.11,<3.14"

# ---------- langue (français si le système est en français)
FR=0
case "${S2B_LANGUE:-${LC_ALL:-${LC_MESSAGES:-${LANG:-}}}}" in fr*) FR=1 ;; esac
if [ "$(uname -s)" = Darwin ] && [ -z "${S2B_LANGUE:-}" ]; then
  case "$(defaults read -g AppleLocale 2>/dev/null || true)" in fr*) FR=1 ;; esac
fi
dire() { if [ "$FR" = 1 ]; then printf '%s\n' "$1"; else printf '%s\n' "$2"; fi; }
etape() { printf '\n==> '; dire "$1" "$2"; }
echec() { printf '\n'; dire "Erreur : $1" "Error: $2" >&2; exit 1; }

telecharger() { # $1 = URL ; sortie standard
  if command -v curl >/dev/null 2>&1; then curl -fsSL --max-time "${2:-60}" "$1"
  elif command -v wget >/dev/null 2>&1; then wget -qO- --timeout="${2:-60}" "$1"
  else return 1; fi
}

# ---------- quoi installer
if [ -n "${S2B_SOURCE:-}" ]; then
  SOURCE="$S2B_SOURCE"
  case "$SOURCE" in
    http://*|https://*|git+*) SPEC="$PAQUET @ $SOURCE" ;;
    *) [ -e "$SOURCE" ] || echec "S2B_SOURCE introuvable : $SOURCE" "S2B_SOURCE not found: $SOURCE"
       SOURCE=$(CDPATH= cd -- "$(dirname -- "$SOURCE")" && pwd)/$(basename -- "$SOURCE")
       SPEC="$SOURCE" ;;
  esac
else
  TAG=$(telecharger "$API_URL" 5 2>/dev/null | sed -n 's/.*"tag_name"[^"]*"\([^"]*\)".*/\1/p' | head -n 1 || true)
  if [ -n "$TAG" ]; then
    SPEC="$PAQUET @ $DEPOT_URL/archive/refs/tags/$TAG.zip"
  else
    SPEC="$PAQUET @ $DEPOT_URL/archive/refs/heads/main.zip"
  fi
fi
dire "shorts2brain : installation depuis $SPEC" "shorts2brain: installing from $SPEC"

# ---------- uv (ou repli pip)
trouver_uv() {
  if command -v uv >/dev/null 2>&1; then command -v uv; return 0; fi
  for f in "$HOME/.local/bin/uv" "$HOME/.cargo/bin/uv"; do [ -x "$f" ] && { echo "$f"; return 0; }; done
  return 1
}
UV=""
if [ -z "${S2B_SANS_UV:-}" ]; then
  UV=$(trouver_uv || true)
  if [ -z "$UV" ]; then
    etape "Installation de uv (gestionnaire Python, dans ton dossier personnel)" "Installing uv (Python manager, in your home folder)"
    if telecharger https://astral.sh/uv/install.sh 120 | env UV_NO_MODIFY_PATH=1 sh >/dev/null 2>&1; then
      UV=$(trouver_uv || true)
    fi
    [ -n "$UV" ] || dire "uv n'a pas pu être installé : repli sur Python + pip." "Could not install uv: falling back to Python + pip."
  fi
fi

BIN=""
if [ -n "$UV" ]; then
  etape "Installation de shorts2brain avec uv (quelques minutes la première fois)" "Installing shorts2brain with uv (a few minutes the first time)"
  "$UV" tool install --force --python "$PYTHONS" "$SPEC" || echec "uv n'a pas pu installer shorts2brain." "uv could not install shorts2brain."
  BIN=$("$UV" tool dir --bin 2>/dev/null || echo "$HOME/.local/bin")
else
  etape "Recherche de Python 3.11 ou plus récent" "Looking for Python 3.11 or newer"
  PY=""
  for c in python3.13 python3.12 python3.11 python3; do
    if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys, venv; sys.exit(0 if sys.version_info >= (3, 11) else 1)' 2>/dev/null; then
      PY=$(command -v "$c"); break
    fi
  done
  [ -n "$PY" ] || echec "Python 3.11+ introuvable. Installe-le (ex. sudo apt install python3 python3-venv), puis relance." \
                       "Python 3.11+ not found. Install it (e.g. sudo apt install python3 python3-venv), then run again."
  DONNEES="${XDG_DATA_HOME:-$HOME/.local/share}/shorts2brain"
  [ "$(uname -s)" = Darwin ] && DONNEES="$HOME/Library/Application Support/shorts2brain-app"
  ENV="$DONNEES/venv"
  etape "Installation dans $ENV" "Installing into $ENV"
  [ -x "$ENV/bin/python" ] || "$PY" -m venv "$ENV" || echec "création du venv impossible (paquet python3-venv ?)" "could not create the venv (python3-venv package?)"
  "$ENV/bin/python" -m pip install --quiet --upgrade pip || true
  "$ENV/bin/python" -m pip install --upgrade "$SPEC" || echec "pip n'a pas pu installer shorts2brain." "pip could not install shorts2brain."
  BIN="$HOME/.local/bin"
  mkdir -p "$BIN"
  ln -sf "$ENV/bin/s2b" "$BIN/s2b"
fi
S2B="$BIN/s2b"
[ -x "$S2B" ] || echec "la commande s2b est introuvable dans $BIN" "the s2b command was not found in $BIN"

# ---------- raccourci
if [ -z "${S2B_SANS_RACCOURCI:-}" ]; then
  if [ "$(uname -s)" = Darwin ]; then
    APP="$HOME/Applications/Cerveau shorts2brain.app"
    etape "Raccourci : $APP" "Shortcut: $APP"
    mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Resources"
    cat > "$APP/Contents/Resources/Cerveau.command" <<FIN
#!/bin/sh
# Ferme cette fenêtre pour arrêter le cerveau. / Close this window to stop the brain.
exec "$S2B" ouvrir
FIN
    cat > "$APP/Contents/MacOS/Cerveau" <<'FIN'
#!/bin/sh
exec open -a Terminal "$(dirname -- "$0")/../Resources/Cerveau.command"
FIN
    cat > "$APP/Contents/Info.plist" <<'FIN'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>CFBundleName</key><string>Cerveau shorts2brain</string>
  <key>CFBundleIdentifier</key><string>org.shorts2brain.cerveau</string>
  <key>CFBundleExecutable</key><string>Cerveau</string>
  <key>CFBundlePackageType</key><string>APPL</string>
  <key>CFBundleShortVersionString</key><string>1</string>
</dict></plist>
FIN
    chmod +x "$APP/Contents/MacOS/Cerveau" "$APP/Contents/Resources/Cerveau.command"
  else
    APPS="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
    etape "Raccourci dans le menu des applications" "Shortcut in the applications menu"
    mkdir -p "$APPS"
    if [ "$FR" = 1 ]; then NOMR="Cerveau (shorts2brain)"; DESC="Tes vidéos courtes devenues fiches, dans un cerveau 3D"
    else NOMR="Brain (shorts2brain)"; DESC="Your short videos turned into notes, in a 3D brain"; fi
    cat > "$APPS/shorts2brain.desktop" <<FIN
[Desktop Entry]
Type=Application
Name=$NOMR
Comment=$DESC
Exec="$S2B" ouvrir
Terminal=true
Icon=applications-science
Categories=Education;Office;
FIN
    chmod 644 "$APPS/shorts2brain.desktop"
    command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database "$APPS" >/dev/null 2>&1 || true
  fi
fi

# ---------- fin
etape "Vérification" "Check"
"$S2B" version --hors-ligne || echec "s2b ne démarre pas." "s2b does not start."
case ":$PATH:" in
  *":$BIN:"*) ;;
  *) if [ -n "$UV" ]; then "$UV" tool update-shell >/dev/null 2>&1 || true; fi
     dire "Note : ajoute $BIN à ton PATH (ou ouvre un nouveau terminal) pour taper « s2b » partout." \
          "Note: add $BIN to your PATH (or open a new terminal) to type \"s2b\" anywhere." ;;
esac
printf '\n'
dire "C'est prêt. Pour ouvrir ton cerveau : « s2b ouvrir » (ou le raccourci Cerveau). Mise à jour plus tard : « s2b maj »." \
     "All set. To open your brain: \"s2b ouvrir\" (or the Brain shortcut). To update later: \"s2b update\"."
