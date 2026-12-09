"""Mode autodidacte (TASK-042) : le cerveau cherche lui-même des vidéos courtes sur un sujet, chaque jour.

Choix par défaut (réglables par sujet) : source YouTube (recherche par yt-dlp, sans clé ni compte : TikTok et
Instagram n'ont pas de recherche ouverte, on garde le partage depuis le téléphone); vidéos d'au plus 3 minutes;
5 par jour; **« À valider »** : les vidéos trouvées attendent ton ✓ avant d'être apprises (mode « direct » possible).
Filtres : mots exclus, chaînes bloquées, déjà dans le cerveau ou déjà proposées, durée. Les titres trouvés sont des
DONNÉES (jamais des instructions); rien n'est appris sans passer par la file habituelle (analyse immunitaire comprise).

Réglages et propositions dans `<cerveau>/.s2b/autodidacte.json`; aucun cookie, aucune clé.
"""
from __future__ import annotations

import json
import os
import re
import secrets
import threading
from datetime import date, datetime
from pathlib import Path

MAX_SUJETS = 20
MAX_PROPOSITIONS = 60
DEFAUT = {"par_jour": 5, "duree_max": 180, "mode": "a_valider", "mots_exclus": [], "chaines_bloquees": [], "actif": True}
_verrou = threading.RLock()


def _fichier(cerveau: Path) -> Path:
    return Path(cerveau) / ".s2b" / "autodidacte.json"


def lire(cerveau: Path) -> list[dict]:
    with _verrou:
        f = _fichier(cerveau)
        try:
            d = json.loads(f.read_text(encoding="utf-8")) if f.exists() else []
        except (OSError, json.JSONDecodeError):
            d = []
        return [s for s in d if isinstance(s, dict) and re.fullmatch(r"[0-9a-f]{8}", str(s.get("id", "")))] if isinstance(d, list) else []


def _ecrire(cerveau: Path, sujets: list[dict]) -> None:
    f = _fichier(cerveau)
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = f.with_suffix(f".{secrets.token_hex(4)}.tmp")
    tmp.write_text(json.dumps(sujets, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, f)


def _liste_mots(v, maxi=30) -> list[str]:
    if isinstance(v, str):
        v = v.split(",")
    if not isinstance(v, list):
        raise ValueError("liste attendue")
    return [m for m in (" ".join(str(x).split()).lower()[:60] for x in v) if m][:maxi]


def valider(corps: dict, ancien: dict | None = None) -> dict:
    if not isinstance(corps, dict):
        raise ValueError("sujet invalide")
    s = dict(ancien or {**DEFAUT})
    if "sujet" in corps or not ancien:
        s["sujet"] = " ".join(str(corps.get("sujet") or "").split())[:120]
        if len(s["sujet"]) < 2:
            raise ValueError("Écris un sujet (ex. la cuisine du bœuf).")
    if "sous_sujets" in corps or not ancien:
        s["sous_sujets"] = _liste_mots(corps.get("sous_sujets") or [], 12)
    if "par_jour" in corps:
        v = corps["par_jour"]
        if not isinstance(v, int) or isinstance(v, bool) or not 1 <= v <= 30:
            raise ValueError("par jour : de 1 à 30")
        s["par_jour"] = v
    if "duree_max" in corps:
        v = corps["duree_max"]
        if not isinstance(v, int) or isinstance(v, bool) or not 15 <= v <= 1200:
            raise ValueError("durée : de 15 à 1200 secondes")
        s["duree_max"] = v
    if "mode" in corps:
        if corps["mode"] not in ("a_valider", "direct"):
            raise ValueError("mode : a_valider ou direct")
        s["mode"] = corps["mode"]
    for k in ("mots_exclus", "chaines_bloquees"):
        if k in corps:
            s[k] = _liste_mots(corps[k])
    if "actif" in corps:
        if not isinstance(corps["actif"], bool):
            raise ValueError("oui/non attendu")
        s["actif"] = corps["actif"]
    s.setdefault("propositions", [])
    s.setdefault("vus", [])
    s.setdefault("dernier", "")
    s.setdefault("journal", [])
    return s


def creer(cerveau: Path, corps: dict) -> dict:
    with _verrou:
        tous = lire(cerveau)
        if len(tous) >= MAX_SUJETS:
            raise ValueError("Trop de sujets : retires-en un d'abord.")
        s = valider(corps)
        s["id"] = secrets.token_hex(4)
        s["cree"] = datetime.now().isoformat(timespec="seconds")
        tous.append(s)
        _ecrire(cerveau, tous)
        return s


def modifier(cerveau: Path, ident: str, corps: dict) -> dict:
    with _verrou:
        tous = lire(cerveau)
        for i, s in enumerate(tous):
            if s["id"] == ident:
                tous[i] = valider(corps, s)
                _ecrire(cerveau, tous)
                return tous[i]
    raise KeyError(ident)


def retirer(cerveau: Path, ident: str) -> bool:
    with _verrou:
        tous = lire(cerveau)
        reste = [s for s in tous if s["id"] != ident]
        if len(reste) == len(tous):
            return False
        _ecrire(cerveau, reste)
        return True


# ------------------------------------------------------------------ recherche (YouTube par yt-dlp, remplaçable en test)
def chercher_youtube(requete: str, n: int) -> list[dict]:
    """Résultats bruts (sans téléchargement) : id, titre, durée, chaîne, vues."""
    import yt_dlp

    opts = {"quiet": True, "no_warnings": True, "skip_download": True, "extract_flat": "in_playlist", "noplaylist": False}
    with yt_dlp.YoutubeDL(opts) as y:
        info = y.extract_info(f"ytsearch{int(n)}:{requete}", download=False) or {}
    sortie = []
    for e in info.get("entries") or []:
        vid = str(e.get("id") or "")
        if not re.fullmatch(r"[A-Za-z0-9_-]{6,20}", vid):
            continue
        sortie.append({"id": vid, "titre": str(e.get("title") or "")[:200], "duree": e.get("duration"),
                       "chaine": str(e.get("channel") or e.get("uploader") or "")[:80], "vues": e.get("view_count")})
    return sortie


CHERCHER = chercher_youtube  # remplacé par les tests (aucun appel réseau en test)


def requetes(s: dict) -> list[str]:
    base = s["sujet"]
    r = [f"{base} shorts"] + [f"{base} {x} shorts" for x in s.get("sous_sujets", [])] + [f"{base} astuces", f"{base} explained"]
    jour = date.today().toordinal()
    return r[jour % len(r):] + r[:jour % len(r)]  # on change d'angle chaque jour


def passer(cerveau: Path, ident: str, deja_connu=lambda url: False, ajouter=None, forcer: bool = False) -> dict:
    """Un passage : cherche, filtre, puis propose (« À valider ») ou ajoute à la file (« direct »)."""
    with _verrou:
        s = next((x for x in lire(cerveau) if x["id"] == ident), None)
    if not s:
        raise KeyError(ident)
    aujourdhui = date.today().isoformat()
    if not forcer:  # passage automatique : réservé AVANT la recherche (deux veilles ne cherchent pas deux fois)
        with _verrou:
            tous = lire(cerveau)
            s = next((x for x in tous if x["id"] == ident), None)
            if not s or not s.get("actif") or s.get("dernier") == aujourdhui:
                return {"trouves": 0, "saute": True}
            s["dernier"] = aujourdhui
            _ecrire(cerveau, tous)
    vus = set(s.get("vus", [])) | {p["id"] for p in s.get("propositions", [])}
    choisis, ecartes = [], 0
    for q in requetes(s):
        if len(choisis) >= s["par_jour"]:
            break
        try:
            res = CHERCHER(q, max(10, s["par_jour"] * 3))
        except Exception as e:  # noqa: BLE001 - réseau, yt-dlp : on note et on continue
            s.setdefault("journal", []).insert(0, {"quand": datetime.now().isoformat(timespec="seconds"), "erreur": str(e)[:200]})
            break
        for r in res:
            if len(choisis) >= s["par_jour"]:
                break
            url = f"https://www.youtube.com/watch?v={r['id']}"
            titre = r["titre"].lower()
            if (r["id"] in vus or deja_connu(url) or not isinstance(r.get("duree"), (int, float)) or r["duree"] > s["duree_max"]
                    or any(m in titre for m in s.get("mots_exclus", []))
                    or r["chaine"].lower() in s.get("chaines_bloquees", [])):
                ecartes += 1
                continue
            vus.add(r["id"])
            choisis.append({**r, "url": url, "trouve": aujourdhui})
    with _verrou:
        tous = lire(cerveau)
        s2 = next((x for x in tous if x["id"] == ident), None)
        if s2 is None:
            raise KeyError(ident)
        s2["vus"] = sorted(set(s2.get("vus", [])) | {c["id"] for c in choisis})[-3000:]
        ajoute = False
        if s2["mode"] == "direct" and ajouter and choisis:
            try:
                ajouter([c["url"] for c in choisis], s2["sujet"])
                ajoute = True
            except RuntimeError:  # le cerveau a changé pendant la recherche : on garde les vidéos à valider
                pass
        if not ajoute:
            s2["propositions"] = (s2.get("propositions", []) + choisis)[-MAX_PROPOSITIONS:]
        s2["dernier"] = aujourdhui
        s2.setdefault("journal", []).insert(0, {"quand": datetime.now().isoformat(timespec="seconds"), "trouves": len(choisis),
                                                "ecartes": ecartes, "mode": s2["mode"]})
        s2["journal"] = s2["journal"][:30]
        _ecrire(cerveau, tous)
    return {"trouves": len(choisis), "ecartes": ecartes, "mode": s2["mode"]}


def decider(cerveau: Path, ident: str, video: str, garder: bool) -> dict | None:
    """✓ (garder) ou ✗ une proposition. Rend la proposition gardée (à mettre dans la file), sinon None."""
    with _verrou:
        tous = lire(cerveau)
        s = next((x for x in tous if x["id"] == ident), None)
        if not s:
            raise KeyError(ident)
        p = next((x for x in s.get("propositions", []) if x["id"] == video), None)
        if not p:
            raise KeyError(video)
        s["propositions"] = [x for x in s["propositions"] if x["id"] != video]
        if not garder and p.get("chaine"):
            s.setdefault("refus_chaines", {})
            s["refus_chaines"][p["chaine"].lower()] = s["refus_chaines"].get(p["chaine"].lower(), 0) + 1
            if s["refus_chaines"][p["chaine"].lower()] >= 3 and p["chaine"].lower() not in s.get("chaines_bloquees", []):
                s.setdefault("chaines_bloquees", []).append(p["chaine"].lower())  # refusée 3 fois : on ne la propose plus
        _ecrire(cerveau, tous)
        return p if garder else None


def a_passer(cerveau: Path) -> list[str]:
    aujourdhui = date.today().isoformat()
    return [s["id"] for s in lire(cerveau) if s.get("actif") and s.get("dernier") != aujourdhui]
