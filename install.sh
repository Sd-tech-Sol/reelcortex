#!/bin/sh
# reelcortex — installation en une commande (Linux et macOS), sans administrateur.
#
#   curl -LsSf https://raw.githubusercontent.com/Sd-tech-Sol/reelcortex/main/install.sh | sh
#
# - Installe avec uv (installé au besoin dans ~/.local/bin), sinon avec Python + venv + pip.
# - Crée un raccourci « ReelCortex » : menu des applications (Linux, avec le logo) ou ~/Applications/ReelCortex.app (macOS).
# - Peut être relancé sans risque (met à jour). Ne touche jamais à ton cerveau ni à tes réglages.
# Variables : S2B_VERSION (ex. 0.11.24 : installer cette version, même plus ancienne),
#             S2B_DESINSTALLER=1 (retirer le programme et son raccourci; jamais le cerveau ni les réglages),
#             S2B_SOURCE (dossier, roue .whl ou URL à installer à la place du dépôt public),
#             S2B_LANGUE (fr | en), S2B_SANS_RACCOURCI=1, S2B_SANS_UV=1 (forcer pip).
set -eu

DEPOT_URL="https://github.com/Sd-tech-Sol/reelcortex"
API_URL="https://api.github.com/repos/Sd-tech-Sol/reelcortex/releases/latest"
PAQUET="reelcortex"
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

# ---------- désinstaller : seulement ce que ce script a posé
if [ -n "${S2B_DESINSTALLER:-}" ]; then
  for f in "$(command -v uv 2>/dev/null || true)" "$HOME/.local/bin/uv" "$HOME/.cargo/bin/uv"; do
    [ -n "$f" ] && [ -x "$f" ] && { "$f" tool uninstall "$PAQUET" 2>/dev/null || true; break; }
  done
  DONNEES="${XDG_DATA_HOME:-$HOME/.local/share}/reelcortex"
  [ "$(uname -s)" = Darwin ] && DONNEES="$HOME/Library/Application Support/reelcortex-app"
  if [ -d "$DONNEES/venv" ]; then  # l'environnement seulement, jamais le dossier au-dessus
    [ "$(readlink "$HOME/.local/bin/s2b" 2>/dev/null || true)" = "$DONNEES/venv/bin/s2b" ] && rm -f "$HOME/.local/bin/s2b"
    rm -rf "$DONNEES/venv"
  fi
  rm -f "${XDG_DATA_HOME:-$HOME/.local/share}/applications/reelcortex.desktop"
  [ "$(uname -s)" = Darwin ] && rm -rf "$HOME/Applications/ReelCortex.app"
  dire "ReelCortex est désinstallé. Ton cerveau et tes réglages sont toujours là." "ReelCortex is uninstalled. Your brain and settings are still there."
  exit 0
fi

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
  # une version précise, et le fichier publié de cette version, vérifié : jamais « l'état du dépôt en ce moment »
  if [ -n "${S2B_VERSION:-}" ]; then TAG="v${S2B_VERSION#v}"
  else TAG=$(telecharger "$API_URL" 15 2>/dev/null | sed -n 's/.*"tag_name"[^"]*"\([^"]*\)".*/\1/p' | head -n 1 || true); fi
  printf '%s' "$TAG" | grep -Eq '^v[0-9]{1,4}(\.[0-9]{1,4}){1,3}([-+.][0-9A-Za-z.]{1,20})?$' || \
    echec "la dernière version n'a pas pu être identifiée (Internet ou GitHub indisponible). Réessaie dans quelques minutes." \
          "the latest version could not be identified (no Internet, or GitHub unavailable). Try again in a few minutes."
  FICHIER="$PAQUET-${TAG#v}-py3-none-any.whl"
  BASE="$DEPOT_URL/releases/download/$TAG"
  TEMP=$(mktemp -d); trap 'rm -rf "$TEMP"' EXIT
  SPEC="$TEMP/$FICHIER"
  { telecharger "$BASE/$FICHIER" 300 > "$SPEC" && telecharger "$BASE/SHA256SUMS.txt" 60 > "$TEMP/SHA256SUMS.txt"; } || \
    echec "téléchargement de la version $TAG impossible." "could not download version $TAG."
  ATTENDU=$(grep -F "$FICHIER" "$TEMP/SHA256SUMS.txt" | head -n 1 | cut -d ' ' -f 1 || true)
  if command -v sha256sum >/dev/null 2>&1; then RECU=$(sha256sum "$SPEC" | cut -d ' ' -f 1); else RECU=$(shasum -a 256 "$SPEC" | cut -d ' ' -f 1); fi
  { [ -n "$ATTENDU" ] && [ "$ATTENDU" = "$RECU" ]; } || \
    echec "le fichier reçu n'est pas celui attendu : rien n'a été installé." "the file received is not the expected one: nothing was installed."
fi
dire "reelcortex : installation depuis $SPEC" "reelcortex: installing from $SPEC"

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
  etape "Installation de reelcortex avec uv (quelques minutes la première fois)" "Installing reelcortex with uv (a few minutes the first time)"
  "$UV" tool install --force --python "$PYTHONS" "$SPEC" || echec "uv n'a pas pu installer reelcortex." "uv could not install reelcortex."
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
  DONNEES="${XDG_DATA_HOME:-$HOME/.local/share}/reelcortex"
  [ "$(uname -s)" = Darwin ] && DONNEES="$HOME/Library/Application Support/reelcortex-app"
  ENV="$DONNEES/venv"
  etape "Installation dans $ENV" "Installing into $ENV"
  [ -x "$ENV/bin/python" ] || "$PY" -m venv "$ENV" || echec "création du venv impossible (paquet python3-venv ?)" "could not create the venv (python3-venv package?)"
  "$ENV/bin/python" -m pip install --quiet --upgrade pip || true
  "$ENV/bin/python" -m pip install --upgrade "$SPEC" || echec "pip n'a pas pu installer reelcortex." "pip could not install reelcortex."
  BIN="$HOME/.local/bin"
  mkdir -p "$BIN"
  ln -sf "$ENV/bin/s2b" "$BIN/s2b"
fi
S2B="$BIN/s2b"
[ -x "$S2B" ] || echec "la commande s2b est introuvable dans $BIN" "the s2b command was not found in $BIN"

# ---------- raccourci
if [ -z "${S2B_SANS_RACCOURCI:-}" ]; then
  if [ "$(uname -s)" = Darwin ]; then
    APP="$HOME/Applications/ReelCortex.app"
    etape "Raccourci : $APP" "Shortcut: $APP"
    mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Resources"
    cat > "$APP/Contents/Resources/ReelCortex.command" <<FIN
#!/bin/sh
# Ferme cette fenêtre pour arrêter le cerveau. / Close this window to stop the brain.
exec "$S2B" ouvrir
FIN
    cat > "$APP/Contents/MacOS/ReelCortex" <<'FIN'
#!/bin/sh
exec open -a Terminal "$(dirname -- "$0")/../Resources/ReelCortex.command"
FIN
    cat > "$APP/Contents/Info.plist" <<'FIN'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>CFBundleName</key><string>ReelCortex</string>
  <key>CFBundleIdentifier</key><string>org.reelcortex.app</string>
  <key>CFBundleExecutable</key><string>ReelCortex</string>
  <key>CFBundlePackageType</key><string>APPL</string>
  <key>CFBundleShortVersionString</key><string>1</string>
</dict></plist>
FIN
    chmod +x "$APP/Contents/MacOS/ReelCortex" "$APP/Contents/Resources/ReelCortex.command"
  else
    APPS="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
    etape "Raccourci dans le menu des applications" "Shortcut in the applications menu"
    mkdir -p "$APPS"
    NOMR="ReelCortex"
    if [ "$FR" = 1 ]; then DESC="Tes vidéos courtes devenues fiches, dans un cerveau 3D"
    else DESC="Your short videos turned into notes, in a 3D brain"; fi
    ICONE="$("$S2B" chemin-icone --png 2>/dev/null || true)"
    [ -f "$ICONE" ] || ICONE="applications-science"
    rm -f "$APPS/shorts2brain.desktop"  # ancien nom (avant 0.3.0), posé par ce script
    cat > "$APPS/reelcortex.desktop" <<FIN
[Desktop Entry]
Type=Application
Name=$NOMR
Comment=$DESC
Exec="$S2B" ouvrir
Terminal=true
Icon=$ICONE
Categories=Education;Office;
FIN
    chmod 644 "$APPS/reelcortex.desktop"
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
dire "C'est prêt. Pour ouvrir ReelCortex : « reelcortex ouvrir » (ou le raccourci ReelCortex). Mise à jour plus tard : « reelcortex maj »." \
     "All set. To open ReelCortex: \"reelcortex open\" (or the ReelCortex shortcut). To update later: \"reelcortex update\"."
