#!/bin/sh
# shorts2brain : veille du cerveau en vrai plein écran sur tous les écrans, d'un seul clic (Linux).
# Autorise SEULEMENT l'appli locale (127.0.0.1:8765 et localhost:8765) à :
#   - passer en plein écran sans clic sur chaque écran (AutomaticFullscreenAllowedForUrls)
#   - ouvrir ses fenêtres de veille (PopupsAllowedForUrls)
#   - connaître la place des écrans (WindowManagementAllowedForUrls)
# Mêmes réglages que VEILLE_PLEIN_ECRAN.reg (Windows). Les politiques Linux sont communes à tout l'ordi :
# il faut sudo. Le navigateur affichera « Géré par votre organisation » : c'est ce réglage.
# Usage : sh installer_politiques.sh            (navigateurs trouvés : Chrome, Chromium, Edge)
#         sh installer_politiques.sh --tous     (tous les dossiers connus, même sans navigateur)
# Pour annuler : sh retirer_politiques.sh, puis chrome://policy › Recharger les règles.
set -eu
ICI=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
SOURCE="$ICI/shorts2brain_veille.json"
NOM=shorts2brain_veille.json
SUDO=""
[ "$(id -u)" -eq 0 ] || SUDO="sudo"

poser() { # $1 = dossier de politiques
  $SUDO mkdir -p "$1"
  $SUDO cp "$SOURCE" "$1/$NOM"
  $SUDO chmod 644 "$1/$NOM"
  echo "  OK : $1/$NOM"
}

tous=0
[ "${1:-}" = "--tous" ] && tous=1
fait=0
if [ $tous = 1 ] || [ -d /opt/google/chrome ] || command -v google-chrome >/dev/null 2>&1; then
  poser /etc/opt/chrome/policies/managed; fait=1
fi
if [ $tous = 1 ] || command -v chromium >/dev/null 2>&1 || command -v chromium-browser >/dev/null 2>&1; then
  poser /etc/chromium/policies/managed
  poser /etc/chromium-browser/policies/managed   # paquet Ubuntu / snap
  fait=1
fi
if [ $tous = 1 ] || [ -d /opt/microsoft/msedge ] || command -v microsoft-edge >/dev/null 2>&1; then
  poser /etc/opt/edge/policies/managed; fait=1
fi
if [ $fait = 0 ]; then
  echo "Aucun Chrome, Chromium ni Edge trouvé. Relance avec --tous pour poser les politiques quand même."
  exit 1
fi
echo "Fait. Ferme et rouvre le navigateur (ou chrome://policy › Recharger les règles)."
