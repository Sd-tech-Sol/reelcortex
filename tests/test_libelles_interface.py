"""Libellés des projets, de la boîte et des documents de lobe."""
import pytest

from reelcortex import langue


@pytest.mark.parametrize("fr,en,args", [
    ("initialisé (main)", "initialized (main)", ()),
    ("échec", "failed", ()),
    ("absent", "unavailable", ()),
    ("jamais", "never", ()),
    ("{0} changement", "1 change", (1,)),
    ("{0} changements", "3 changes", (3,)),
    ("Codex et autres agents", "Codex and other agents", ()),
    ("texte", "text", ()),
    ("courriel", "email", ()),
    ("Lobe {0} · {1}", "Lobe Texte du projet · text", ("Texte du projet", "text")),
])
def test_libelles_des_projets_de_la_boite_et_des_lobes(fr, en, args):
    assert langue.t(fr, *args, _code="en") == en
    assert langue.t(fr, *args, _code="fr") == fr.format(*args)
