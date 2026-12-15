"""TASK-086 : chaque fiche montre d'où elle vient, lien en clair ou fichier reçu (nom, durée, poids, date)."""
from pathlib import Path

from reelcortex import fiches


def test_lien_de_la_video_en_clair():
    l = fiches.ligne_source({"source": "https://www.youtube.com/watch?v=abc", "auteur": "Chaîne", "duree_s": 4321,
                             "date_publication": "2026-11-02"})
    texte = "\n".join(l)
    assert "<https://www.youtube.com/watch?v=abc>" in texte  # l'adresse elle-même, pas seulement le nom
    assert "Chaîne" in texte and "1 h 12 min" in texte and "2026-11-02" in texte


def test_fichier_recu_nom_duree_poids_date():
    l = fiches.ligne_source({"source": "Documentaire.avi", "duree_s": 95, "taille_octets": 734_003_200,
                             "date_ajout": "2026-12-15"})
    texte = "\n".join(l)
    assert "Documentaire.avi" in texte and "1 min 35 s" in texte and "700 Mo" in texte and "2026-12-15" in texte


def test_anglais_et_sans_source():
    assert fiches.ligne_source({}) == []
    l = fiches.ligne_source({"source": "clip.mp4", "taille_octets": 2048, "date_ajout": "2026-12-15"}, "en")
    assert "clip.mp4" in l[0] and "2 KB" in l[0] and "added 2026-12-15" in l[0]


def test_le_panneau_affiche_la_source_de_chaque_fiche():
    js = (Path(__file__).resolve().parents[1] / "reelcortex" / "web" / "app.js").read_text(encoding="utf-8")
    assert "afficherSource(e);" in js and "_t('Vidéo d’origine')" in js and "a.href = src" in js
