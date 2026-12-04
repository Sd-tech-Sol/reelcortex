#!/bin/sh
# shorts2brain : retire les réglages posés par veille_plein_ecran.sh (Chrome, Chromium, Edge).
for domaine in com.google.Chrome org.chromium.Chromium com.microsoft.Edge; do
  for cle in AutomaticFullscreenAllowedForUrls PopupsAllowedForUrls WindowManagementAllowedForUrls; do
    defaults delete "$domaine" "$cle" 2>/dev/null || true
  done
done
echo "Fait. Quitte complètement le navigateur (Cmd+Q) et rouvre-le."
