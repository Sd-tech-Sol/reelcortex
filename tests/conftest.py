"""Réglages communs des tests : langue française par défaut (les tests existants vérifient des textes français).

Un test qui veut l'anglais fait simplement `monkeypatch.setenv("S2B_LANGUE", "en")`.
"""
import os

import pytest

from reelcortex import langue

# avant tout (même les serveurs de test lancés pour un module entier) : jamais le dossier de réglages forcé du shell
for _nom in ("S2B_DOSSIER_REGLAGES", "S2B_DOSSIER_CACHE"):
    os.environ.pop(_nom, None)


@pytest.fixture(autouse=True)
def _langue_francaise(monkeypatch):
    monkeypatch.setenv("S2B_LANGUE", "fr")
    monkeypatch.setenv("S2B_AUTODIDACTE", "0")  # pas de veille autodidacte (ni réseau) pendant les tests
    # un dossier de réglages forcé dans le shell (essais, installation portable) passerait par-dessus l'isolation de
    # chaque test (revue 059-2 : 18 échecs chez Codex); les tests qui en veulent un le posent eux-mêmes
    for nom in ("S2B_DOSSIER_REGLAGES", "S2B_DOSSIER_CACHE"):
        monkeypatch.delenv(nom, raising=False)
    langue._memo.clear()
    yield
    langue._memo.clear()
