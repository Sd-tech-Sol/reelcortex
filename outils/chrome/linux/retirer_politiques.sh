#!/bin/sh
# shorts2brain : retire les politiques posées par installer_politiques.sh (Chrome, Chromium, Edge). sudo requis.
set -eu
SUDO=""
[ "$(id -u)" -eq 0 ] || SUDO="sudo"
for d in /etc/opt/chrome/policies/managed /etc/chromium/policies/managed \
         /etc/chromium-browser/policies/managed /etc/opt/edge/policies/managed; do
  if [ -f "$d/shorts2brain_veille.json" ]; then
    $SUDO rm -f "$d/shorts2brain_veille.json"
    echo "  retiré : $d/shorts2brain_veille.json"
  fi
done
echo "Fait. Dans le navigateur : chrome://policy › Recharger les règles."
