"""Réglages communs des tests : langue française par défaut (les tests existants vérifient des textes français).

Un test qui veut l'anglais fait simplement `monkeypatch.setenv("S2B_LANGUE", "en")`.
"""
import pytest

from reelcortex import langue


@pytest.fixture(autouse=True)
def _langue_francaise(monkeypatch):
    monkeypatch.setenv("S2B_LANGUE", "fr")
    monkeypatch.setenv("S2B_AUTODIDACTE", "0")  # pas de veille autodidacte (ni réseau) pendant les tests
    langue._memo.clear()
    yield
    langue._memo.clear()
