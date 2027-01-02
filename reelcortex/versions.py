"""Versions gardées d'une fiche (TASK-145) : avant qu'une IA la change, l'ancienne est copiée dans `.s2b/versions/`.

Seul l'usager revient en arrière, depuis la fiche ouverte; la version remplacée est gardée à son tour. Chaque fiche garde les
cinquante dernières versions écrites par une IA et, comptées à part, les cinquante dernières qu'aucune IA branchée n'avait
écrites (`origine`) : une IA qui fait cent petits changements ne peut donc pas pousser dehors le texte de l'usager.

Les versions sont rangées selon le chemin de la fiche. Elles la suivent quand elle bouge, et une fiche neuve ne reçoit jamais
celles d'une autre qui portait le même nom : elles sont mises de côté dans `anciennes/`, sans être effacées."""
from __future__ import annotations

import hashlib
import json
import secrets
import shutil
import threading
from datetime import datetime
from pathlib import Path

from . import ecriture
from .config import DOSSIER_INTERNE, Config
from .langue import t

DOSSIER, INDEX, MAX = "versions", "versions.json", 50
_verrou = threading.RLock()


def _dossier(cfg: Config | Path, rel: str) -> Path:
    interne = cfg / DOSSIER_INTERNE if isinstance(cfg, Path) else cfg.interne
    return interne / DOSSIER / hashlib.sha256(rel.encode("utf-8")).hexdigest()[:20]


def _lire(d: Path) -> dict:
    """{versions, par_ia : empreinte du dernier texte écrit par une IA}. Un index occupé n'est pas un index vide : OSError."""
    brut = ecriture.lire_ou_rien(d / INDEX)
    try:
        x = json.loads(brut) if brut else {}
        return {"versions": [v for v in x.get("versions", []) if isinstance(v, dict) and isinstance(v.get("id"), str)], "par_ia": str(x.get("par_ia") or "")}
    except (ValueError, AttributeError, TypeError):
        return {"versions": [], "par_ia": ""}


def _index(d: Path) -> list[dict]:
    return _lire(d)["versions"]


def _noter(d: Path, rel: str, versions: list[dict], par_ia: str | None = None) -> None:
    par_ia = _lire(d)["par_ia"] if par_ia is None else par_ia
    ecriture.remplacer(d / INDEX, json.dumps({"chemin": rel, "par_ia": par_ia, "versions": versions}, ensure_ascii=False, indent=1))


def _empreinte(contenu: bytes) -> str:
    return hashlib.sha256(contenu).hexdigest()


def garder(cfg: Config, rel: str, contenu: bytes, par: str) -> str:
    """Garde ce contenu comme version d'avant. `par` : qui s'apprête à la remplacer."""
    with _verrou:
        d = _dossier(cfg, rel)
        d.mkdir(parents=True, exist_ok=True)
        ident = datetime.now().strftime("%Y%m%d-%H%M%S-") + secrets.token_hex(3)
        if not ecriture.creer_si_libre(d / f"{ident}.md", contenu):
            raise OSError(f"version déjà prise : {ident}")
        x = _lire(d)
        _noter(d, rel, [*x["versions"], {"id": ident, "quand": datetime.now().isoformat(timespec="seconds"), "par": par[:60],
                                         "origine": _empreinte(contenu) != x["par_ia"]}])
        return ident


def alleger(cfg: Config, rel: str) -> None:
    """Au-delà de cinquante de chaque sorte, les plus vieilles partent : seulement une fois la modification faite."""
    with _verrou:
        d = _dossier(cfg, rel)
        versions = _index(d)
        partent = [v for sorte in (True, False) for v in [v for v in versions if v.get("origine", True) is sorte][:-MAX]]
        if not partent:
            return
        _noter(d, rel, [v for v in versions if v not in partent])
        for vieille in partent:
            try:
                (d / f"{vieille['id']}.md").unlink(missing_ok=True)
            except OSError:  # ouverte dans un autre programme : elle ne compte déjà plus
                pass


def remplacer(cfg: Config, rel: str, neuf: str | bytes, avant: bytes, par: str, ia: bool = True) -> bool:
    """Change la fiche en gardant `avant`. Faux si elle a changé entre-temps : aucune version n'est alors perdue ni ajoutée.
    `ia` : ce nouveau texte vient d'une IA."""
    f = cfg.cerveau / rel
    garde = garder(cfg, rel, avant, par)
    try:
        fait = ecriture.remplacer(f, neuf, attendu=avant)
    except OSError:
        if f.is_file() and f.read_bytes() == avant:
            oublier(cfg, rel, garde)
        raise
    if fait:
        try:
            with _verrou:
                d = _dossier(cfg, rel)
                _noter(d, rel, _index(d), _empreinte(neuf.encode("utf-8") if isinstance(neuf, str) else neuf) if ia else "")
            alleger(cfg, rel)
        except OSError:  # la modification est faite et l'ancienne gardée : ce rangement se fera la prochaine fois
            pass
    else:
        oublier(cfg, rel, garde)
    return fait


def oublier(cfg: Config, rel: str, ident: str) -> None:
    """La modification prévue n'a pas eu lieu : sa version d'avant ne sert à rien."""
    with _verrou:
        d = _dossier(cfg, rel)
        _noter(d, rel, [v for v in _index(d) if v["id"] != ident])
        (d / f"{ident}.md").unlink(missing_ok=True)


def lister(cfg: Config, rel: str) -> list[dict]:
    """La plus récente d'abord."""
    d = _dossier(cfg, rel)
    try:
        ici = _index(d)
    except OSError:  # occupé à l'instant : la fiche s'affiche quand même
        return []
    return [v for v in reversed(ici) if (d / f"{v['id']}.md").is_file()]


def lire(cfg: Config, rel: str, ident: str) -> bytes:
    if ident not in {v["id"] for v in _index(_dossier(cfg, rel))}:  # jamais un chemin venu de la demande
        raise KeyError(ident)
    return (_dossier(cfg, rel) / f"{ident}.md").read_bytes()


def remettre(cfg: Config, rel: str, ident: str) -> None:
    contenu, f = lire(cfg, rel, ident), cfg.cerveau / rel
    for _ in range(10):
        ici = f.read_bytes()
        if remplacer(cfg, rel, contenu, ici, t("toi, en revenant en arrière"), ia=False):
            return
    raise OSError(t("« {0} » est modifiée sans arrêt par un autre programme : rien n'a été changé. Réessaie dans un instant.", f.name))


def suivre(cfg: Config, ancien: str, nouveau: str) -> None:
    """La fiche a changé de place : ses versions la suivent."""
    with _verrou:
        place_neuve(cfg, nouveau)
        a, b = _dossier(cfg, ancien), _dossier(cfg, nouveau)
        if a.is_dir() and not b.exists():
            try:
                ecriture.deplacer_dossier(a, b)
            except OSError:  # un fichier ouvert ailleurs : la fiche a déjà bougé, une copie la suit
                shutil.copytree(a, b, dirs_exist_ok=True)
            _noter(b, nouveau, _index(b))


def place_neuve(cfg: Config | Path, rel: str) -> None:
    """Une fiche arrive à cette place : les versions d'une autre, partie d'ici, ne sont pas les siennes."""
    with _verrou:
        d = _dossier(cfg, rel)
        if d.exists():
            cote = d.parent / "anciennes" / f"{d.name}-{datetime.now():%Y%m%d-%H%M%S}-{secrets.token_hex(2)}"
            cote.parent.mkdir(exist_ok=True)
            ecriture.deplacer_dossier(d, cote)
