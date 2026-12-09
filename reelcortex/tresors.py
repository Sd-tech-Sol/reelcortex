"""Chasse au trésor dans BrainCraft (TASK-046).

L'hôte cache des trésors (un mot, une photo, une vidéo, un son ou une fiche) à un endroit de son monde (près d'un
bâtiment, sur la place ou dans une destination), pour des personnes choisies parmi ses accès (TASK-048), avec un
indice et, s'il veut, un ordre (on ne peut ouvrir le 2e qu'après le 1er). Le visiteur voit SA carte (titres, indices,
endroits), jamais le contenu avant de l'ouvrir, jamais les trésors des autres. L'hôte voit qui a trouvé quoi.

Tout reste dans le cerveau de l'hôte, dans `.s2b/tresors/` (jamais servi tel quel : le serveur refuse les dossiers
cachés) : `tresors.json` et `media/<id>.<ext>`. Rien n'est envoyé ailleurs.
"""
from __future__ import annotations

import json
import os
import re
import secrets
import threading
from datetime import datetime
from pathlib import Path

from fastapi import Request  # annotations des routes (from __future__ : résolues dans ce module)

EXT_MEDIA = {".webp": "image", ".png": "image", ".jpg": "image", ".jpeg": "image", ".gif": "image",
             ".mp4": "video", ".webm": "video", ".mov": "video", ".mp3": "audio", ".m4a": "audio", ".ogg": "audio",
             ".wav": "audio"}
TYPES_MIME = {".webp": "image/webp", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif",
              ".mp4": "video/mp4", ".webm": "video/webm", ".mov": "video/quicktime", ".mp3": "audio/mpeg",
              ".m4a": "audio/mp4", ".ogg": "audio/ogg", ".wav": "audio/wav"}
MAX_MEDIA = 200 * 1024 * 1024
MAX_TRESORS = 300
LIEUX = ("place", "batiment", "destination")
_verrou = threading.RLock()


def dossier(cerveau: Path) -> Path:
    return Path(cerveau) / ".s2b" / "tresors"


def _fichier(cerveau: Path) -> Path:
    return dossier(cerveau) / "tresors.json"


def lire(cerveau: Path) -> list[dict]:
    with _verrou:
        f = _fichier(cerveau)
        if not f.exists():
            return []
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return []
        return [t for t in d if isinstance(t, dict) and re.fullmatch(r"[0-9a-f]{12}", str(t.get("id", "")))] if isinstance(d, list) else []


def _ecrire(cerveau: Path, tresors: list[dict]) -> None:
    f = _fichier(cerveau)
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = f.with_suffix(f".{secrets.token_hex(4)}.tmp")
    tmp.write_text(json.dumps(tresors, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, f)


def _texte(v, maxi: int, defaut: str = "") -> str:
    v = " ".join(str(v if v is not None else defaut).split()) if maxi <= 200 else str(v if v is not None else defaut).strip()
    return v[:maxi]


def valider(corps: dict, acces_connus: set[str], ancien: dict | None = None) -> dict:
    """Champs permis d'un trésor, bornés. `pour` : identifiants d'accès existants (ou « tous »)."""
    if not isinstance(corps, dict):
        raise ValueError("trésor invalide")
    t = dict(ancien or {})
    if "titre" in corps or not ancien:
        t["titre"] = _texte(corps.get("titre"), 80)
        if not t["titre"]:
            raise ValueError("Donne un nom au trésor.")
    for k, maxi in (("indice", 400), ("texte", 4000)):
        if k in corps or not ancien:
            t[k] = _texte(corps.get(k), maxi)
    if "lieu" in corps or not ancien:
        lieu = corps.get("lieu") or {"type": "place"}
        if not isinstance(lieu, dict) or lieu.get("type") not in LIEUX:
            raise ValueError("endroit invalide")
        cle = _texte(lieu.get("cle"), 120)
        if lieu["type"] != "place" and (not cle or "/" in cle or cle.startswith(".")):
            raise ValueError("endroit invalide")
        t["lieu"] = {"type": lieu["type"], "cle": cle if lieu["type"] != "place" else ""}
    if "pour" in corps or not ancien:
        pour = corps.get("pour", "tous")
        if pour != "tous":
            if not isinstance(pour, list) or not pour or any(str(x) not in acces_connus for x in pour):
                raise ValueError("Choisis à qui est ce trésor (des personnes qui ont accès à ton cerveau).")
            pour = sorted({str(x) for x in pour})
        t["pour"] = pour
    if "ordre" in corps or not ancien:
        o = corps.get("ordre")
        if o in (None, "", 0):
            t["ordre"] = 0
        elif isinstance(o, int) and not isinstance(o, bool) and 1 <= o <= 99:
            t["ordre"] = o
        else:
            raise ValueError("ordre : un nombre de 1 à 99 (ou rien)")
    if "fiche" in corps or not ancien:
        fi = _texte(corps.get("fiche"), 500)
        if fi and (".." in fi.split("/") or fi.startswith((".", "/")) or "\\" in fi or ":" in fi):
            raise ValueError("fiche invalide")
        t["fiche"] = fi
    t.setdefault("media", "")
    t.setdefault("trouves", [])
    return t


def creer(cerveau: Path, corps: dict, acces_connus: set[str]) -> dict:
    with _verrou:
        tous = lire(cerveau)
        if len(tous) >= MAX_TRESORS:
            raise ValueError("Trop de trésors : retires-en d'abord.")
        t = valider(corps, acces_connus)
        t["id"] = secrets.token_hex(6)
        t["cree"] = datetime.now().isoformat(timespec="seconds")
        tous.append(t)
        _ecrire(cerveau, tous)
        return t


def modifier(cerveau: Path, ident: str, corps: dict, acces_connus: set[str]) -> dict:
    with _verrou:
        tous = lire(cerveau)
        for i, t in enumerate(tous):
            if t["id"] == ident:
                tous[i] = valider(corps, acces_connus, t)
                _ecrire(cerveau, tous)
                return tous[i]
    raise KeyError(ident)


def retirer(cerveau: Path, ident: str) -> bool:
    """Retire le trésor; son média est mis de côté (`media/retires/`), jamais effacé."""
    with _verrou:
        tous = lire(cerveau)
        t = next((x for x in tous if x["id"] == ident), None)
        if not t:
            return False
        if t.get("media"):
            m = dossier(cerveau) / "media" / t["media"]
            if m.is_file():
                cote = dossier(cerveau) / "media" / "retires"
                cote.mkdir(parents=True, exist_ok=True)
                os.replace(m, cote / m.name)
        _ecrire(cerveau, [x for x in tous if x["id"] != ident])
        return True


def poser_media(cerveau: Path, ident: str, nom: str, octets_ou_chemin) -> dict:
    ext = Path(str(nom)).suffix.lower()
    if ext not in EXT_MEDIA:
        raise ValueError("Type de fichier non pris en charge : une photo, une vidéo ou un son.")
    with _verrou:
        tous = lire(cerveau)
        t = next((x for x in tous if x["id"] == ident), None)
        if not t:
            raise KeyError(ident)
        media = dossier(cerveau) / "media"
        media.mkdir(parents=True, exist_ok=True)
        cible = media / f"{ident}{ext}"
        if isinstance(octets_ou_chemin, (bytes, bytearray)):
            cible.write_bytes(octets_ou_chemin)
        else:
            os.replace(octets_ou_chemin, cible)
        ancien = t.get("media")
        if ancien and ancien != cible.name and (media / ancien).is_file():
            cote = media / "retires"
            cote.mkdir(parents=True, exist_ok=True)
            os.replace(media / ancien, cote / ancien)
        t["media"] = cible.name
        _ecrire(cerveau, tous)
        return t


def fichier_media(cerveau: Path, t: dict) -> Path | None:
    """Le média de CE trésor : nom = <id du trésor>.<extension permise>, fichier ordinaire (pas un lien), dont le
    chemin résolu reste dans `.s2b/tresors/media/` (revue 048)."""
    nom = str(t.get("media") or "")
    ext = Path(nom).suffix.lower()
    if ext not in EXT_MEDIA or nom != f"{t.get('id', '')}{ext}" or not re.fullmatch(r"[0-9a-f]{12}", str(t.get("id", ""))):
        return None
    # ancré au cerveau : aucun composant du stockage (.s2b, tresors, media, fichier) ne peut être un lien ou une jonction
    base = Path(cerveau)
    attendu = base.resolve() / ".s2b" / "tresors" / "media" / nom
    try:
        chemin = base
        for partie in (".s2b", "tresors", "media", nom):
            chemin = chemin / partie
            if chemin.is_symlink() or (hasattr(chemin, "is_junction") and chemin.is_junction()):
                return None
        if not chemin.is_file() or chemin.resolve() != attendu:
            return None
    except OSError:
        return None
    return chemin


# ------------------------------------------------------------------ côté visiteur (et hôte qui joue)
def pour_qui(t: dict, acces: str | None) -> bool:
    """`acces` None = l'hôte lui-même (sur son ordi) : il voit tout."""
    return acces is None or t.get("pour") == "tous" or acces in (t.get("pour") or [])


def _trouve_par(t: dict, acces: str | None) -> bool:
    return any(x.get("acces") == (acces or "hote") for x in t.get("trouves", []))


def _fiche_permise(cerveau: Path, fiche: str, categorie_permise) -> bool:
    """La référence vise une vraie fiche du cerveau, dont la catégorie RÉSOLUE est permise (revue 048-2)."""
    from .graphe import fiche_valide

    f = fiche_valide(cerveau, fiche) if fiche else None
    if not f:
        return False
    try:
        rel = f.relative_to(Path(cerveau).resolve())
    except ValueError:
        return False
    # le chemin écrit dans le coffre doit être EXACTEMENT celui de la fiche (pas un alias qui montrerait un autre endroit)
    return rel.as_posix() == fiche and bool(rel.parts) and categorie_permise(rel.parts[0])


def carte(cerveau: Path, acces: str | None, categorie_permise=lambda c: True) -> list[dict]:
    """La carte au trésor d'une personne : SES trésors, sans leur contenu tant qu'ils ne sont pas trouvés."""
    mes = [t for t in lire(cerveau) if pour_qui(t, acces)
           and (t["lieu"]["type"] != "batiment" or categorie_permise(t["lieu"]["cle"]))]
    mes.sort(key=lambda t: (t.get("ordre") or 999, t.get("cree", "")))
    sortie = []
    for t in mes:
        trouve = _trouve_par(t, acces)
        bloque = bool(t.get("ordre")) and any(x.get("ordre") and x["ordre"] < t["ordre"] and not _trouve_par(x, acces) for x in mes)
        e = {"id": t["id"], "titre": t["titre"], "indice": t.get("indice", ""), "lieu": t["lieu"], "ordre": t.get("ordre", 0),
             "trouve": trouve, "bloque": bloque and not trouve}
        if trouve:
            e["contenu"] = contenu(t, lambda fi: acces is None or _fiche_permise(cerveau, fi, categorie_permise))
        sortie.append(e)
    return sortie


def contenu(t: dict, fiche_permise=lambda fi: True) -> dict:
    m = str(t.get("media") or "")
    fiche = str(t.get("fiche") or "")
    if fiche and not fiche_permise(fiche):
        fiche = ""  # une fiche d'une catégorie cachée à cette personne : ni son chemin ni sa catégorie
    return {"texte": t.get("texte", ""), "genre": EXT_MEDIA.get(Path(m).suffix.lower(), "") if m else "",
            "media": bool(m), "fiche": fiche}


def ouvrir(cerveau: Path, ident: str, acces: str | None, nom: str, categorie_permise=lambda c: True) -> dict:
    """Le visiteur ouvre un coffre : refusé s'il n'est pas pour lui ou si le précédent (ordre) n'est pas trouvé."""
    with _verrou:
        tous = lire(cerveau)
        carte_ = {e["id"]: e for e in carte(cerveau, acces, categorie_permise)}
        e = carte_.get(ident)
        if not e:
            raise KeyError(ident)
        if e["bloque"]:
            raise PermissionError("Trouve d'abord le trésor précédent.")
        t = next(x for x in tous if x["id"] == ident)
        premier = not _trouve_par(t, acces)
        if premier:
            t.setdefault("trouves", []).append({"acces": acces or "hote", "nom": _texte(nom, 40),
                                                "quand": datetime.now().isoformat(timespec="seconds")})
            _ecrire(cerveau, tous)
        return {"id": ident, "titre": t["titre"], "premier": premier,
                "contenu": contenu(t, lambda fi: acces is None or _fiche_permise(cerveau, fi, categorie_permise))}


# ------------------------------------------------------------------ routes du serveur local (l'hôte, sur son ordi)
def brancher_local(app, C, csrf) -> None:
    from fastapi import APIRouter, Depends, HTTPException, Query
    from fastapi.responses import FileResponse

    from . import appareils
    from .langue import t as tr

    r = APIRouter(prefix="/api/tresors")
    action = [Depends(csrf)]
    connus = lambda: {j["id"] for j in appareils.jumeles()}  # noqa: E731

    @r.get("")
    def api_liste():
        return {"tresors": lire(C().cerveau), "acces": [{"id": j["id"], "nom": j["nom"], "genre": j["genre"]} for j in appareils.jumeles()]}

    @r.get("/carte")
    def api_carte():
        return {"tresors": carte(C().cerveau, None)}

    @r.post("", dependencies=action)
    async def api_creer(request: Request):
        try:
            return creer(C().cerveau, await request.json(), connus())
        except ValueError as e:
            raise HTTPException(400, tr(str(e)))

    @r.post("/{ident}", dependencies=action)
    async def api_modifier(ident: str, request: Request):
        try:
            return modifier(C().cerveau, ident[:12], await request.json(), connus())
        except KeyError:
            raise HTTPException(404, "Trésor introuvable")
        except ValueError as e:
            raise HTTPException(400, tr(str(e)))

    @r.post("/{ident}/retirer", dependencies=action)
    def api_retirer(ident: str):
        if not retirer(C().cerveau, ident[:12]):
            raise HTTPException(404, "Trésor introuvable")
        return {"retire": True}

    @r.post("/{ident}/media", dependencies=action)
    async def api_media(ident: str, request: Request, nom: str = Query(..., max_length=255)):
        c = C()
        ext = Path(nom).suffix.lower()
        if ext not in EXT_MEDIA:
            raise HTTPException(415, tr("Type de fichier non pris en charge : une photo, une vidéo ou un son."))
        if not any(x["id"] == ident for x in lire(c.cerveau)):
            raise HTTPException(404, "Trésor introuvable")
        d = dossier(c.cerveau) / "media"
        d.mkdir(parents=True, exist_ok=True)
        tmp = d / f".{secrets.token_hex(6)}{ext}.part"
        taille = 0
        try:
            with open(tmp, "wb") as fh:
                async for morceau in request.stream():
                    taille += len(morceau)
                    if taille > MAX_MEDIA:
                        raise HTTPException(413, tr("Fichier trop gros."))
                    fh.write(morceau)
            if not taille:
                raise HTTPException(400, tr("Fichier vide."))
            return poser_media(c.cerveau, ident, nom, tmp)
        finally:
            if tmp.exists():
                tmp.unlink()

    @r.get("/{ident}/media")
    def api_voir_media(ident: str):
        c = C()
        t = next((x for x in lire(c.cerveau) if x["id"] == ident), None)
        f = fichier_media(c.cerveau, t) if t else None
        if not f:
            raise HTTPException(404, "Média introuvable")
        return FileResponse(f, media_type=TYPES_MIME[f.suffix.lower()], headers={"Cache-Control": "no-store"})

    @r.post("/{ident}/ouvrir", dependencies=action)
    def api_ouvrir(ident: str):
        try:
            return ouvrir(C().cerveau, ident[:12], None, "hôte")
        except KeyError:
            raise HTTPException(404, "Trésor introuvable")
        except PermissionError as e:
            raise HTTPException(409, tr(str(e)))

    app.include_router(r)
