"""Cet appareil, « enfant » d'un ReelCortex « mère » (TASK-090).

OWNER : « j'installe une version sur mon laptop, je dis que j'ai déjà un ReelCortex (mère), et ça me donne accès au
même que sur mon PC, et que tout soit synchronisé… et pareil sur mon Android ». Choix de OWNER (2026-12-23) :
- l'enfant garde une COPIE des fiches de la mère, pour lire même hors ligne;
- hors de la maison, on passe par Tailscale (réseau privé entre ses appareils, rien d'ouvert sur Internet);
- c'est TOUJOURS la mère qui apprend : l'enfant lui envoie les liens, ou les garde en attente s'il ne la joint pas.

Ce module réutilise le jumelage, le client épinglé et la copie synchronisée qui existaient déjà (TASK-030) :
- `devenir(id, dossier)` : la mère est un appareil distant déjà jumelé; son dossier de copie devient le cerveau ici;
- `synchroniser()` : ramène les fiches nouvelles ou changées (règles de la copie : conflit → deux versions gardées,
  rien n'est supprimé sans accord), puis envoie les liens en attente;
- `envoyer(texte)` : un lien à apprendre part à la mère; si elle est injoignable, il attend ici.
La mère est essayée à toutes ses adresses connues (Wi-Fi, Tailscale), la dernière qui a marché d'abord.
Tout vit dans les réglages des appareils (`appareils.json`), jamais dans le cerveau ni dans le dépôt.
"""
from __future__ import annotations

import threading
from datetime import datetime
from pathlib import Path

from . import appareils, structure, synchro
from . import client_appareil as cli
from .langue import t

MAX_EN_ATTENTE = 500
MINUTES_SYNCHRO = 3
_verrou = threading.RLock()


def _mere() -> dict | None:
    m = appareils.lire().get("mere")
    return m if isinstance(m, dict) and m.get("id") else None


def _ecrire_mere(m: dict | None) -> None:
    with appareils._verrou:  # noqa: SLF001 — même fichier, même verrou
        d = appareils.lire()
        d["mere"] = m
        appareils.ecrire(d)


def actif() -> bool:
    return _mere() is not None


def etat() -> dict:
    m = _mere()
    if not m:
        return {"actif": False}
    d = appareils.distant(m["id"]) or {}
    return {"actif": True, "id": m["id"], "nom": d.get("nom") or m.get("nom") or "?", "dossier": m.get("dossier"),
            "derniere": m.get("derniere"), "en_ligne": bool(m.get("en_ligne")), "erreur": m.get("erreur") or "",
            "en_attente": sum(not x.get("refus") for x in m.get("envois") or []),
            "refuses": [{"texte": x["texte"][:200], "refus": x["refus"]} for x in m.get("envois") or [] if x.get("refus")],
            "adresses": m.get("adresses") or [],
            "rapport": m.get("rapport") or {}}


def dossier_defaut() -> Path:
    return Path.home() / "Documents" / "ReelCortex"


def devenir(ident: str, dossier: str | Path | None = None) -> dict:
    """Cet appareil suit la mère `ident` (déjà jumelée). Le dossier de copie devient son cerveau."""
    d = appareils.distant(ident)
    if not d:
        raise ValueError("Appareil inconnu : jumelle d'abord cet appareil avec ton appareil principal.")
    chemin = Path(dossier).expanduser() if dossier else dossier_defaut()
    if not chemin.is_absolute():
        raise ValueError("Choisis un dossier complet (ex. C:\\Users\\toi\\Documents\\ReelCortex).")
    chemin.mkdir(parents=True, exist_ok=True)
    ancien = _mere() or {}
    m = {"id": d["id"], "nom": d["nom"], "dossier": str(chemin), "derniere": None, "en_ligne": False, "erreur": "",
         "envois": ancien.get("envois", []) if ancien.get("id") == d["id"] else [],
         "adresses": [d["adresse"]], "port": int(d["port"]),
         "depuis": datetime.now().isoformat(timespec="seconds")}
    if ancien.get("id") != d["id"]:
        _garder_envois(ancien)
    _ecrire_mere(m)
    appareils.regler_distant(d["id"], copie=str(chemin))
    appareils.journaliser("enfant", d["adresse"], f"suit {d['nom']}")
    return etat()


def _garder_envois(m: dict | None) -> None:
    textes = [str(x["texte"]) for x in (m or {}).get("envois") or []]
    if textes and m.get("dossier"):
        structure.ajouter_liens(Path(m["dossier"]), textes)


def quitter() -> dict:
    """Ne plus suivre la mère. La copie reste telle quelle (rien n'est supprimé) et les liens jamais envoyés vont dans sa
    boîte de dépôt : cet appareil les apprendra (TASK-151)."""
    m = _mere()
    _garder_envois(m)
    _ecrire_mere(None)
    if m:
        appareils.journaliser("enfant_fin", "", f"ne suit plus {m.get('nom')}")
    return {"actif": False}


def _clients(m: dict, delai: float):
    """Un client par adresse connue de la mère, la dernière qui a marché d'abord (autorité toujours épinglée)."""
    d = appareils.distant(m["id"])
    if not d:
        raise cli.ErreurAppareil("L'appareil principal n'est plus jumelé : jumelle-le de nouveau dans Réglages › Appareils.")
    vues, adresses = set(), [d["adresse"], *(m.get("adresses") or [])]
    for a in adresses:
        if a in vues:
            continue
        vues.add(a)
        try:
            yield a, cli.pour(d | {"adresse": a, "port": int(m.get("port") or d["port"])}, delai)
        except cli.ErreurAppareil:
            continue


def _injoignable(e: Exception) -> bool:
    return str(e).startswith("Appareil injoignable")


def _joindre(m: dict, delai: float = 30):
    """La première adresse qui répond (et apprend au passage toutes les adresses de la mère)."""
    erreur: Exception | None = None
    for a, c in _clients(m, delai):
        try:
            info = c.json("GET", "/api/info")
        except cli.ErreurAppareil as e:
            erreur = e
            if _injoignable(e):
                continue
            raise
        connues = [a] + [x for x in (info.get("adresses") or []) if isinstance(x, str)]
        m["adresses"] = list(dict.fromkeys(connues))[:8]
        if isinstance(info.get("port"), int):
            m["port"] = info["port"]
        if a != (appareils.distant(m["id"]) or {}).get("adresse"):
            appareils.maj_adresse_distant(m["id"], a, int(m.get("port") or 0) or c.port)
        return c
    raise erreur or cli.ErreurAppareil("Appareil injoignable : aucune adresse connue.")


def _lots(texte: str, taille: int = 20_000) -> list[str]:
    """Un long texte en plusieurs envois, coupé entre deux lignes : aucun lien ne se perd (TASK-151)."""
    lots = [""]
    for ligne in texte.splitlines():
        if lots[-1] and len(lots[-1]) + len(ligne) > taille:
            lots.append("")
        lots[-1] += ligne + "\n"
    return [x.strip() for x in lots if x.strip()]


def _envoyer_un(c, texte: str) -> None:
    c.json("POST", "/api/apprendre", corps={"texte": texte})


def envoyer(texte: str) -> dict:
    """Un lien (ou plusieurs) à apprendre : à la mère tout de suite, ou en attente ici si elle est injoignable."""
    lots = _lots(str(texte or ""))
    if not lots:
        raise ValueError("Rien à envoyer.")
    with _verrou:
        m = _mere()
        if not m:
            raise ValueError("Cet appareil ne suit aucune mère.")
        try:
            c = _joindre(m, delai=20)
            while lots:
                _envoyer_un(c, lots[0])
                lots.pop(0)
            m.update(en_ligne=True, erreur="")
            _ecrire_mere(m)
            return {"envoye": True, "en_attente": len(m.get("envois") or []), "mere": m["nom"]}
        except cli.ErreurAppareil as e:
            if not e.passagere:
                raise ValueError(str(e))  # refus de la mère (droits) : on le dit, on ne garde pas
            envois = list(m.get("envois") or [])
            if len(envois) + len(lots) > MAX_EN_ATTENTE:  # jamais en effacer un pour en garder un autre
                raise ValueError(t("Déjà {0} liens en attente sur cet appareil : rien n'a été ajouté.", len(envois)))
            envois += [{"texte": x, "date": datetime.now().isoformat(timespec="seconds")} for x in lots]
            m.update(envois=envois, en_ligne=not _injoignable(e), erreur=str(e)[:300])
            _ecrire_mere(m)
            return {"envoye": False, "en_attente": len(envois), "mere": m["nom"]}


def oublier_refuses() -> dict:
    """Retirer de la liste les liens que l'appareil principal a refusés (demandé par la personne)."""
    with _verrou:
        m = _mere()
        if m:
            m["envois"] = [x for x in m.get("envois") or [] if not x.get("refus")]
            _ecrire_mere(m)
    return etat()


def synchroniser(apres_ecriture=None) -> dict:
    """Ramène les fiches de la mère et envoie les liens en attente. `apres_ecriture(chemins)` : réindexer, etc."""
    with _verrou:
        m = _mere()
        if not m:
            raise ValueError("Cet appareil ne suit aucune mère.")
        try:
            c = _joindre(m)
        except cli.ErreurAppareil as e:
            m.update(en_ligne=False, erreur=str(e)[:300])
            _ecrire_mere(m)
            return etat()
        envoyes, restants, arret = 0, [], False
        for x in m.get("envois") or []:
            if x.get("refus") or arret:
                restants.append(x)
                continue
            try:
                _envoyer_un(c, x["texte"])
                envoyes += 1
            except cli.ErreurAppareil as e:
                if e.passagere:
                    arret = True  # panne : ce lien et les suivants repartiront
                else:
                    x = x | {"refus": str(e)[:300]}  # refusé : gardé et montré, il ne bloque pas les autres
                restants.append(x)
        m["envois"] = restants
        d = appareils.distant(m["id"]) or {}
        try:
            rapport = synchro.tirer(c, Path(m["dossier"]), d.get("nom") or m["nom"], "copie")
        except (cli.ErreurAppareil, ValueError) as e:
            m.update(en_ligne=not _injoignable(e), erreur=str(e)[:300])
            _ecrire_mere(m)
            return etat()
        m.update(en_ligne=True, erreur="",
                 derniere=datetime.now().isoformat(timespec="seconds"),
                 rapport={"nouveaux": rapport["nouveaux"], "mis_a_jour": rapport["mis_a_jour"],
                          "conflits": len(rapport["conflits"]), "proposees": len(rapport["suppressions_proposees"]),
                          "envoyes": envoyes, "fichiers": rapport["fichiers"]})
        _ecrire_mere(m)
    if apres_ecriture and rapport["ecrits"]:
        try:
            apres_ecriture(rapport["ecrits"])
        except Exception:  # noqa: BLE001 — l'index se refera à la prochaine passe
            pass
    return etat()


class Suiveur:
    """Synchronise toutes les quelques minutes, tant que cet appareil suit une mère. Jamais bloquant."""

    def __init__(self, apres_ecriture=None, minutes: float = MINUTES_SYNCHRO):
        self.apres, self.minutes = apres_ecriture, minutes
        self._reveil = threading.Event()
        self._fil: threading.Thread | None = None

    def lancer(self) -> None:
        if self._fil and self._fil.is_alive():
            return
        self._fil = threading.Thread(target=self._boucle, name="s2b-enfant", daemon=True)
        self._fil.start()

    def maintenant(self) -> None:
        self._reveil.set()

    def _boucle(self) -> None:
        while True:
            if actif():
                try:
                    synchroniser(self.apres)
                except Exception:  # noqa: BLE001
                    pass
            self._reveil.wait(self.minutes * 60)
            self._reveil.clear()
