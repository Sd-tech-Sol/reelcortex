#!/bin/sh
# macOS : double-clique ici (Finder) pour ouvrir le cerveau visuel. Ferme la fenêtre du Terminal pour l'arrêter.
exec /bin/sh "$(dirname -- "$0")/cerveau.sh" "$@"
