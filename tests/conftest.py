"""Réglages communs des tests : langue française par défaut (les tests existants vérifient des textes français).

Un test qui veut l'anglais fait simplement `monkeypatch.setenv("S2B_LANGUE", "en")`.
"""
import os

import pytest

from reelcortex import langue

# INCIDENT 2026-12-10 : des tests qui créent un cerveau (preparer_cerveau) le « mémorisaient » dans les VRAIS réglages de
# l'usager (cerveau.txt); lancée sur le PC de OWNER, la suite a remplacé son cerveau par un cerveau d'essai. Désormais,
# dès le chargement (même les serveurs lancés pour tout un module) et pour chaque test, réglages et cache vont dans un
# dossier temporaire; jamais dans ceux de l'usager. Un test qui veut un autre dossier le pose lui-même.
import tempfile

_VARIABLES = ("APPDATA", "LOCALAPPDATA", "XDG_CONFIG_HOME", "XDG_CACHE_HOME")  # où chaque système range réglages et cache


def _rediriger(base, poser):
    for nom in _VARIABLES:
        poser(nom, os.path.join(str(base), nom.lower()))


_REGLAGES_ESSAI = tempfile.mkdtemp(prefix="s2b-reglages-essai-")
_rediriger(_REGLAGES_ESSAI, os.environ.__setitem__)
for _nom in ("S2B_DOSSIER_REGLAGES", "S2B_DOSSIER_CACHE", "S2B_CERVEAU"):
    os.environ.pop(_nom, None)


@pytest.fixture(autouse=True)
def _langue_francaise(monkeypatch, tmp_path_factory):
    monkeypatch.setenv("S2B_LANGUE", "fr")
    monkeypatch.setenv("S2B_AUTODIDACTE", "0")  # pas de veille autodidacte (ni réseau) pendant les tests
    monkeypatch.setenv("S2B_SAUVEGARDE", "0")  # ni de veille de sauvegarde
    # un dossier de réglages forcé dans le shell (essais, installation portable) passerait par-dessus l'isolation de
    # chaque test (revue 059-2 : 18 échecs chez Codex); les tests qui en veulent un le posent eux-mêmes
    _rediriger(tmp_path_factory.mktemp("usager"), monkeypatch.setenv)  # chaque test : ses propres réglages
    for nom in ("S2B_DOSSIER_REGLAGES", "S2B_DOSSIER_CACHE", "S2B_CERVEAU"):
        monkeypatch.delenv(nom, raising=False)
    langue._memo.clear()
    yield
    langue._memo.clear()
