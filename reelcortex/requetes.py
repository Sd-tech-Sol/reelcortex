"""Lecture prudente du corps JSON des actions (TASK-113).

Chaque action de l'interface lit un objet JSON avec `await request.json()`. Un corps brisé, vide, trop gros ou qui n'est
pas un objet faisait planter l'action (erreur 500, trace au journal). `RouteSure` remplace la requête par une version qui
refuse proprement (400 ou 413) : une seule garde pour toutes les actions, présentes et futures.
"""
from __future__ import annotations

import json
from typing import Any, Callable

from fastapi import HTTPException, Request, Response
from fastapi.routing import APIRoute

from .langue import t

MAX_JSON = 8 * 1024 * 1024  # les fichiers passent par un flux à part; aucun formulaire de l'interface n'approche 8 Mo


class RequeteSure(Request):
    async def body(self) -> bytes:
        """Le même plafond pour les deux façons de lire un corps : `request.json()` et les actions déclarées `Body(...)`
        (FastAPI appelle `body()` avant elles). Appliqué pendant la lecture, jamais après."""
        if not hasattr(self, "_body"):
            brut = bytearray()
            async for morceau in self.stream():
                brut += morceau
                if len(brut) > MAX_JSON:
                    raise HTTPException(413, t("Demande trop grosse."))
            self._body = bytes(brut)
        return self._body

    async def json(self) -> Any:
        if not hasattr(self, "_json_sur"):
            brut = await self.body()
            try:
                valeur = json.loads(brut.decode("utf-8"))
            except (UnicodeDecodeError, ValueError, RecursionError):
                raise HTTPException(400, t("Demande illisible (JSON attendu)."))
            if not isinstance(valeur, dict):
                raise HTTPException(400, t("Demande illisible (JSON attendu)."))
            self._json_sur = valeur
        return self._json_sur


class RouteSure(APIRoute):
    def get_route_handler(self) -> Callable:
        suite = super().get_route_handler()

        async def traiter(request: Request) -> Response:
            return await suite(RequeteSure(request.scope, request.receive))

        return traiter
