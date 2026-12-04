"""Réglages communs des tests : langue française par défaut (les tests existants vérifient des textes français).

Un test qui veut l'anglais fait simplement `monkeypatch.setenv("S2B_LANGUE", "en")`.
"""
import pytest

from shorts2brain import langue


@pytest.fixture(autouse=True)
def _langue_francaise(monkeypatch):
    monkeypatch.setenv("S2B_LANGUE", "fr")
    langue._memo.clear()
    yield
    langue._memo.clear()
