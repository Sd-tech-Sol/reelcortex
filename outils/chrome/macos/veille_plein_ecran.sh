#!/bin/sh
# shorts2brain : veille du cerveau en vrai plein écran sur tous les écrans, d'un seul clic (macOS).
# Mêmes réglages que VEILLE_PLEIN_ECRAN.reg (Windows), pour ton compte seulement (pas besoin d'administrateur) :
#   AutomaticFullscreenAllowedForUrls, PopupsAllowedForUrls, WindowManagementAllowedForUrls
#   = http://127.0.0.1:8765 et http://localhost:8765 seulement.
# Chrome, Chromium et Edge. Vérifie dans chrome://policy après avoir relancé le navigateur. Si une règle n'y paraît
# pas (certains Mac ne lisent les politiques que d'un profil installé), installe plutôt
# shorts2brain_veille.mobileconfig (double-clic, puis Réglages Système › Confidentialité et sécurité › Profils).
# Pour annuler : sh annuler_veille_plein_ecran.sh
set -eu
URLS="http://127.0.0.1:8765 http://localhost:8765"
for domaine in com.google.Chrome org.chromium.Chromium com.microsoft.Edge; do
  for cle in AutomaticFullscreenAllowedForUrls PopupsAllowedForUrls WindowManagementAllowedForUrls; do
    # shellcheck disable=SC2086
    defaults write "$domaine" "$cle" -array $URLS
  done
  echo "  OK : $domaine"
done
echo "Fait. Quitte complètement le navigateur (Cmd+Q) et rouvre-le."
