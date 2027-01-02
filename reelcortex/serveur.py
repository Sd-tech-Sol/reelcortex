"""Serveur local du cerveau visuel (FastAPI). Lancé par `s2b ouvrir`.

Sécurité :
- écoute sur 127.0.0.1 par défaut (ton ordi seulement) ;
- refuse les en-têtes Host inconnus (protège contre le « DNS rebinding ») ;
- ne sert que les fiches et les images du cerveau, jamais un autre fichier ;
- politique de sécurité du contenu stricte (aucun script externe) ;
- toute action (POST) exige l'en-tête X-S2B et une origine locale (voir protection_csrf) ;
- les secrets (clé API, cookies) vont dans le coffre de l'utilisateur, jamais dans le cerveau,
  et ne sont jamais renvoyés à l'interface.

Sans cerveau, le serveur démarre en mode « assistant » : l'interface fait choisir le dossier.
"""
from __future__ import annotations

import asyncio
import json
import os
import threading
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from fastapi import Body, Depends, FastAPI, HTTPException, Query, Request
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from . import __version__, apparence, boite, boite_source, coffre, diagnostic, doublons, evolution, graphe, labo, lobes, modeles, mutations, passerelle, reflexes, structure, transcription, travaux, tri as tri_mod
from .config import Config, memoriser_cerveau
from .etat import Etat
from .fiches import lire_entete
from .liens import liens_dans_chemin, liens_dans_texte, normaliser
from .moteurs import creer as creer_moteur
from .recherche import Index
from . import categories as categories_mod, corbeille, journal, lecture_images, partage_ia, projets, scenarios, skill_global, sous_categories as sous_mod
from . import ecriture, outils_perso, son as son_mod, versions
from . import porte_ia, requetes, reseau_local
from . import enfant as enfant_mod
from . import maj as maj_mod, systeme
from . import langue as langue_mod
from .langue import t
from . import mondes as mondes_mod
from .documents import EXTENSIONS_DOCUMENT
from .telechargement import EXTENSIONS_VIDEO

WEB = Path(__file__).parent / "web"
EXT_IMAGES = {".webp", ".png", ".jpg", ".jpeg", ".gif"}
CSP = ("default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
       "img-src 'self' data: blob:; connect-src 'self'; object-src 'none'; base-uri 'none'; "
       "frame-ancestors 'none'")
EXT_EXPORTS = {".zip", ".json", ".html", ".htm", ".txt", ".md", ".csv"}
MAX_VIDEO = 8 * 1024 ** 3      # 8 Go (un long documentaire en AVI peut être gros)
MAX_DOCUMENT = 500 * 1024 ** 2  # 500 Mo (PDF, Word, OpenDocument)
MAX_EXPORT = 1024 ** 3         # 1 Go (un export Messenger complet peut être gros)
MAX_TEXTE = 200_000
MAX_DICTEE = 10 * 1024 ** 2      # 10 Mo : une minute de voix en fait moins d'un

MOTEURS = ("claude-code", "codex", "anthropic", "ollama", "factice")
# Réglages modifiables depuis l'interface : clé "section.nom" -> validateur. Rien d'autre n'est accepté.


def _choix(*valeurs):
    def v(x):
        if x not in valeurs:
            raise ValueError(t("valeur non permise : {0}", repr(x)))
        return x
    return v


def _texte(maxi: int):
    def v(x):
        if not isinstance(x, str) or len(x) > maxi or any(c in x for c in "\r\n\x00"):
            raise ValueError(t("texte invalide"))
        return x.strip()
    return v


def _booleen(x):
    if not isinstance(x, bool):
        raise ValueError(t("oui/non attendu"))
    return x


def _entier(mini: int, maxi: int):
    def v(x):
        if not isinstance(x, int) or isinstance(x, bool) or not mini <= x <= maxi:
            raise ValueError(t("nombre entre {0} et {1} attendu", mini, maxi))
        return x
    return v


def _url_ollama(x):
    x = _texte(200)(x)
    if not re.match(r"^https?://[\w.\-\[\]:]+/?$", x):
        raise ValueError(t("adresse invalide (ex. http://localhost:11434)"))
    return x


def _liste_moteurs(x):
    """« codex,ollama » : moteurs de relève, dans l'ordre, quand le principal atteint sa limite."""
    x = _texte(80)(x)
    noms = [n.strip() for n in x.split(",") if n.strip()]
    if any(n not in ("claude-code", "codex", "anthropic", "ollama") for n in noms):
        raise ValueError(t("moteurs permis : claude-code, codex, anthropic, ollama"))
    return ",".join(dict.fromkeys(noms))


def _vider(x):
    if x != "":
        raise ValueError(t("seule la valeur vide est permise ici (utilise le bouton d'envoi)"))
    return x


REGLAGES = {
    "moteur.nom": _choix(*MOTEURS),
    "moteur.releve": _liste_moteurs,
    "moteur.paralleles": _liste_moteurs,
    "moteur.preparations": _entier(1, 3),
    "moteur.garder_eveille": _booleen,  # TASK-089 : pas de mise en veille pendant que la file apprend
    "moteur.reprendre_au_demarrage": _booleen,  # TASK-089 : la file coupée en plein travail reprend à l'ouverture
    "claude_code.modele": _texte(80),
    "claude_code.effort": _choix("", "low", "medium", "high", "xhigh", "max"),
    "claude_code.modele_leger": _texte(80),
    "claude_code.effort_leger": _choix("", "low", "medium", "high", "xhigh", "max"),
    "codex.modele": _texte(80),
    "codex.effort": _choix("", "low", "medium", "high", "xhigh"),
    "codex.modele_leger": _texte(80),
    "codex.effort_leger": _choix("", "low", "medium", "high", "xhigh"),
    "anthropic.modele": _texte(80),
    "ollama.url": _url_ollama,
    "ollama.modele": _texte(80),
    "transcription.modele_whisper": _choix("tiny", "base", "small", "medium", "large-v3", "turbo"),
    "transcription.appareil": _choix("auto", "cpu", "cuda"),
    "transcription.langue": _texte(10),
    "general.region": _texte(80),
    "general.langue_fiches": _texte(40),
    "general.creer_categories": _booleen,
    "general.verifier_mises_a_jour": _booleen,
    "video.cookies_navigateur": _choix("", "firefox", "chrome", "edge", "brave", "opera", "vivaldi"),
    "video.cookies_fichier": _vider,
    "video.supprimer_videos_deposees": _booleen,
    "video.garder_video": _booleen,
    "images.max_fiche": _entier(1, 16),
    "lobes.surveillance_minutes": _entier(0, 1440),
    "lobes.lire_images": _booleen,
    "doublons.verifier": _booleen,
    "boite.active": _booleen,
    "boite.fraicheur_mois": _entier(0, 60),
    "boite.reseau": _booleen,
    "tri.seuil": _entier(0, 100000),
    "tri.garder": _texte(600),
    "tri.ecarter": _texte(600),
}


def _dans_le_cerveau(cerveau: Path, chemin: str) -> Path | None:
    try:
        f = (cerveau / chemin).resolve()
        f.relative_to(cerveau.resolve())
    except (ValueError, OSError):
        return None
    if any(p.startswith(".") for p in f.relative_to(cerveau.resolve()).parts):
        return None  # jamais .s2b/ (config, cookies éventuels, bases)
    return f


def protection_csrf(request: Request) -> None:
    """Les actions (POST) exigent un en-tête maison et une origine locale : un site web ouvert dans
    un autre onglet ne peut donc pas approuver une mutation à ta place."""
    if request.headers.get("x-s2b") != "1":
        raise HTTPException(403, t("Action refusée (en-tête manquant)"))
    origine = request.headers.get("origin")
    if origine:
        # l'origine doit être EXACTEMENT l'interface servie ici : même schéma, même hôte, même port
        attendu = f"{request.url.scheme}://{request.headers.get('host', '')}"
        hote = origine.split("://", 1)[-1].split(":", 1)[0]
        if origine.rstrip("/") != attendu or hote not in ("127.0.0.1", "localhost"):
            raise HTTPException(403, t("Action refusée (origine étrangère)"))


def _nom_sur(nom: str) -> str:
    nom = Path(nom or "video").name
    base = re.sub(r"[^\w.\- ]+", "_", nom, flags=re.UNICODE).strip(" .") or "video"
    return base[:120]


def _occupee(e: OSError, nom) -> HTTPException:
    """Une fiche que Windows ne laisse pas toucher : rien n'a été perdu, et on dit quoi faire."""
    if isinstance(e, PermissionError):
        return HTTPException(409, t("« {0} » est ouverte dans un autre programme : ferme-la, puis recommence. Rien n'est perdu.",
                                    Path(str(e.filename or nom)).stem))
    return HTTPException(409, str(e))


def _base_et_suffixe(nom: str) -> tuple[str, str]:
    propre = Path(_nom_sur(nom))
    return propre.stem, propre.suffix


def montrer_dans_explorateur(f: Path) -> None:
    """Explorateur Windows, Finder ou gestionnaire de fichiers Linux, le fichier sélectionné (voir systeme.py)."""
    systeme.montrer_dans_explorateur(f)


def ouvrir_document(f: Path) -> None:
    """Ouvre un DOCUMENT avec son programme habituel (l'appelant a vérifié l'extension)."""
    systeme.ouvrir_document(f)


def preparer_cerveau(chemin: Path, memoriser: bool = True) -> Config:
    """Crée (ou rouvre) un cerveau : dossiers, réglages, registre d'évolution, et s'en souvient (`memoriser`)."""
    cfg = Config.charger(chemin)
    if not cfg.fichier.exists():
        cfg.sauver()
    structure.initialiser(chemin, cfg.categories)
    evolution.assurer(cfg)
    if memoriser:
        memoriser_cerveau(chemin)
    return cfg


def choisir_emplacement(brut: str) -> Path:
    """Valide le dossier demandé. Un dossier déjà rempli (ex. Documents) reçoit un sous-dossier."""
    if not isinstance(brut, str) or not brut.strip() or len(brut) > 500:
        raise ValueError(t("Choisis un dossier."))
    p = Path(brut.strip()).expanduser()
    if not p.is_absolute():
        raise ValueError(t("Donne le chemin complet du dossier (ex. C:\\Users\\toi\\Documents\\Cerveau_Videos)."))
    p = p.resolve()
    if p == Path(p.anchor) or p == Path.home().resolve():
        p = p / t("Cerveau_Videos")
    if p.exists() and not p.is_dir():
        raise ValueError(t("Ce chemin est un fichier, pas un dossier."))
    if p.exists() and not (p / ".s2b").exists() and any(p.iterdir()):
        p = p / t("Cerveau_Videos")  # ne jamais éparpiller nos dossiers dans un dossier déjà rempli
    if not p.parent.exists():
        raise ValueError(t("Le dossier parent n'existe pas : {0}", p.parent))
    if any(p.is_relative_to(d) for d in dossiers_du_programme()):
        raise ValueError(t("Choisis un dossier hors de celui du programme : le désinstaller pourrait emporter tes fiches."))
    return p


def dossiers_du_programme() -> list[Path]:
    """Les dossiers que la désinstallation peut retirer : un cerveau n'y a jamais sa place (TASK-133)."""
    maison = Path.home()
    d = [Path(__file__).parent, maison / ".local" / "share" / "reelcortex", maison / "Library" / "Application Support" / "reelcortex-app"]
    if sys.prefix != sys.base_prefix:  # environnement Python à part
        d.append(Path(sys.prefix))
    if getattr(sys, "frozen", False):
        d.append(Path(sys.executable).parent)
    if os.environ.get("LOCALAPPDATA"):
        d += [Path(os.environ["LOCALAPPDATA"]) / "reelcortex", Path(os.environ["LOCALAPPDATA"]) / "Programs" / "ReelCortex"]
    return [x.resolve() for x in d]


def application_fastapi(**options) -> FastAPI:
    """FastAPI sans télémétrie : produit local, rien n'est mesuré ni envoyé. Les versions récentes de FastAPI branchent
    OpenTelemetry s'il est installé (et une combinaison de versions plante); les anciennes n'ont pas l'option."""
    try:
        return FastAPI(telemetry={"tracing": False, "metrics": False, "logs": False}, **options)
    except TypeError:
        return FastAPI(**options)


def creer_app(cfg: Config | None, hotes: list[str] | None = None) -> FastAPI:
    app = application_fastapi(title="ReelCortex", version=__version__, docs_url=None, redoc_url=None,
                              openapi_url=None)
    app.router.route_class = requetes.RouteSure  # corps JSON brisé ou trop gros : refus propre, jamais une erreur 500
    app.add_middleware(TrustedHostMiddleware,
                       allowed_hosts=sorted({"127.0.0.1", "localhost", *(hotes or []),
                                             *(["testserver"] if os.environ.get("PYTEST_CURRENT_TEST") else [])}))

    @app.middleware("http")
    async def entetes_securite(request: Request, call_next):
        try:
            rep = await call_next(request)
        except Exception as e:  # erreur imprévue : au journal (avec sa trace), puis réponse 500 habituelle
            journal.exception(S["cfg"].interne if S.get("cfg") else None, f"Erreur sur {request.url.path}", e)
            raise
        rep.headers["Content-Security-Policy"] = CSP
        rep.headers["X-Content-Type-Options"] = "nosniff"
        rep.headers["Referrer-Policy"] = "no-referrer"
        return rep

    S: dict = {"cfg": cfg}

    def C() -> Config:
        if S["cfg"] is None:
            raise HTTPException(409, t("Aucun cerveau choisi pour l'instant."))
        return S["cfg"]

    if cfg is not None:
        evolution.assurer(cfg)
        try:  # une mutation installée pendant que le cerveau était fermé : vérifiée au démarrage (TASK-034)
            labo.confirmer_installations(cfg)
        except Exception:  # noqa: BLE001 — jamais bloquant pour l'ouverture du cerveau
            pass
    ouvrier = travaux.Ouvrier(lambda: S["cfg"])
    if cfg is not None and travaux.a_reprendre(cfg):
        # TASK-089 : la file travaillait quand le programme s'est fermé (ou l'ordinateur a redémarré) : elle reprend
        threading.Timer(5.0, ouvrier.lancer).start()
    def _apres_paquet(r: dict) -> None:
        if r.get("gardes"):
            ouvrier.lancer()
    trieur = tri_mod.Trieur(lambda: S["cfg"], ouvrier.publier, creer_moteur, apres_paquet=_apres_paquet)
    app.state.trieur = trieur
    if cfg is not None:
        try:
            mutations.noter_stock(cfg)  # idées d'avant : note estimée, les peu utiles archivées (jamais supprimées)
        except Exception:  # pragma: no cover
            pass
    rangeur = sous_mod.Rangeur(lambda: S["cfg"], ouvrier.publier, creer_moteur)
    app.state.rangeur = rangeur
    if cfg is not None:
        tri_mod.vider_apercus(cfg)  # copies pour regarder d'une session précédente
    app.state.ouvrier = ouvrier
    indexeur = lobes.Indexeur(lambda: S["cfg"], ouvrier.publier)
    app.state.indexeur = indexeur
    if cfg is not None and lobes.lister(cfg):
        indexeur.demander()  # passe incrémentale au démarrage : ne relit que ce qui a changé
    indexeur.surveiller(lambda: float((S["cfg"].data.get("lobes", {}) if S["cfg"] else {}).get("surveillance_minutes", 2) or 0))

    @app.get("/")
    def accueil():
        # chaque script, feuille de style et image de la page porte sa date : après une mise à jour, F5 suffit (pas de vieux fichier en cache)
        html = (WEB / "index.html").read_text(encoding="utf-8")

        def versionner(m: re.Match) -> str:
            f = WEB / m.group(2)
            v = int(f.stat().st_mtime) if f.is_file() else 0
            return f'{m.group(1)}/web/{m.group(2)}?v={v}"'
        # (le logo et les icônes aussi, TASK-088 : sinon le navigateur gardait l'ancienne planète en cache)
        html = re.sub(r'((?:src|href)=")/web/([\w./-]+\.(?:js|css|svg|png|ico))"', versionner, html)
        return HTMLResponse(html, headers={"Cache-Control": "no-cache"})

    @app.get("/langue.js")
    def langue_js():
        # langue active + traductions, chargé avant tous les scripts (même origine : permis par la CSP)
        corps = "window.S2B_LANGUE = " + json.dumps(langue_mod.pour_interface(), ensure_ascii=False) + ";"
        return HTMLResponse(corps, media_type="text/javascript; charset=utf-8", headers={"Cache-Control": "no-cache"})

    @app.get("/api/langue")
    def api_langue():
        return langue_mod.pour_interface()

    @app.post("/api/langue", dependencies=[Depends(protection_csrf)])
    async def api_langue_choisir(request: Request):
        d = await request.json()
        try:
            code = langue_mod.choisir(str(d.get("choix", "")))
        except ValueError as e:
            raise HTTPException(422, str(e)) from e
        return {"code": code, "choix": langue_mod.choix()}

    @app.get("/api/graphe")
    def api_graphe():
        cfg_frais = Config.charger(C().cerveau)  # catégories créées pendant un `s2b traiter`
        return graphe.construire(cfg_frais)

    @app.get("/api/fiche")
    def api_fiche(chemin: str = Query(..., max_length=500)):
        f = graphe.fiche_valide(C().cerveau, chemin)
        if not f:
            raise HTTPException(404, t("Fiche introuvable"))
        entete, corps = lire_entete(f)
        return {"chemin": chemin, "entete": entete, "markdown": corps,
                "versions": len(versions.lister(C(), f.relative_to(C().cerveau.resolve()).as_posix()))}

    # ---------- versions d'une fiche changée par une IA (TASK-145) : voir, revenir en arrière
    def _fiche_ouverte(chemin) -> tuple[Config, Path, str]:
        c = C()
        f = graphe.fiche_valide(c.cerveau, str(chemin or "")[:500])
        if not f:
            raise HTTPException(404, t("Fiche introuvable"))
        return c, f, f.relative_to(c.cerveau.resolve()).as_posix()

    @app.get("/api/versions")
    def api_versions(chemin: str = Query(..., max_length=500)):
        c, f, rel = _fiche_ouverte(chemin)
        return {"versions": versions.lister(c, rel)}

    @app.get("/api/versions/comparer")
    def api_versions_comparer(chemin: str = Query(..., max_length=500), version: str = Query(..., max_length=60)):
        """Ce que « remettre » changerait : lignes retirées (-) et rendues (+)."""
        import difflib

        c, f, rel = _fiche_ouverte(chemin)
        try:
            vieux = versions.lire(c, rel, version).decode("utf-8", errors="replace").splitlines()
        except (KeyError, OSError):
            raise HTTPException(404, t("Cette version n'existe plus."))
        ici = f.read_text(encoding="utf-8", errors="replace").splitlines()
        lignes = [x for x in list(difflib.unified_diff(ici, vieux, lineterm="", n=0))[2:] if not x.startswith("@@")]
        return {"lignes": [x[:400] for x in lignes if x[1:].strip() and not x[1:].startswith(("modifie_par:", "modifie_le:"))][:200]}

    @app.post("/api/versions/remettre", dependencies=[Depends(protection_csrf)])
    async def api_versions_remettre(request: Request):
        corps = await request.json()
        c, f, rel = _fiche_ouverte(corps.get("chemin"))
        try:
            versions.remettre(c, rel, str(corps.get("version", ""))[:60])
        except KeyError:
            raise HTTPException(404, t("Cette version n'existe plus."))
        except OSError as e:
            raise _occupee(e, f)
        Index(c.interne / "index.sqlite").ajouter(c.cerveau, c.cerveau / rel)
        evolution.evenement(c, "version_remise", texte=t("Version d'avant remise : « {0} »", lire_entete(f)[0].get("titre") or f.stem), chemin=rel)
        return {"versions": versions.lister(c, rel)}

    # ---------- journal : voir, copier, faire lire par l'IA, ouvrir un agent sur le code de l'appli
    @app.get("/api/journal")
    def api_journal(n: int = Query(400, ge=10, le=3000)):
        c = C()
        lignes = journal.lire(c.interne, n)
        return {"lignes": lignes, "chemin": str(journal.fichier(c.interne)), "erreurs": sum("ERREUR" in l[:30] for l in lignes),
                "source_appli": str(_source_appli() or "")}

    def _contexte_diag(c) -> str:
        import platform
        o = ouvrier.statut
        return (f"Version {__version__}; {platform.system()} {platform.release()}; Python {platform.python_version()}; "
                f"moteur {c['moteur'].get('nom')}, relève « {c['moteur'].get('releve') or ''} », parallèle "
                f"« {c['moteur'].get('paralleles') or ''} »; ouvrier actif={o.get('actif')} texte=« {o.get('texte')} »; "
                f"file : {Etat(c.interne / 'etat.sqlite').compte()}")

    @app.post("/api/journal/diagnostic", dependencies=[Depends(protection_csrf)])
    async def api_journal_diag(request: Request):
        c = C()
        corps = await request.json() if request.headers.get("content-type", "").startswith("application/json") else {}
        nom = str(corps.get("moteur") or c["moteur"]["nom"])
        if nom not in ("claude-code", "codex", "anthropic", "ollama", "factice"):
            raise HTTPException(400, t("Moteur inconnu"))
        lignes = journal.lire(c.interne, 250)
        if not lignes:
            return {"resume": t("Le journal est vide : rien à analyser pour l'instant."), "cause": "", "gravite": "info",
                    "a_faire": [], "pour_le_developpeur": ""}
        consigne = journal.CONSIGNE_DIAGNOSTIC.format(contexte=_contexte_diag(c), journal="\n".join(lignes)[-30000:],
                                                   langue=langue_mod.langue_ia())

        def demander():
            import tempfile as _tf
            m = creer_moteur(nom, c)
            m.verifier()
            with _tf.TemporaryDirectory(prefix="s2b_diag_") as d:
                return m.analyser(Path(d), consigne, [])
        try:
            r = await asyncio.to_thread(demander)
        except Exception as e:
            journal.ecrire(c.interne, "ATTENTION", f"Diagnostic par {nom} impossible : {e}")
            raise HTTPException(502, t("{0} n'a pas pu lire le journal : {1}", nom, str(e)[:300]))
        journal.ecrire(c.interne, "INFO", f"Diagnostic par {nom} : {str(r.get('resume') or '')[:200]}")
        return {k: r.get(k) for k in ("resume", "cause", "gravite", "a_faire", "pour_le_developpeur")} | {"moteur": nom}

    def _source_appli() -> Path | None:
        """Le dossier du code de l'appli, s'il s'agit d'un dépôt Git (installation par clone)."""
        racine = Path(__file__).resolve().parent.parent
        return racine if (racine / ".git").exists() and (racine / "reelcortex").is_dir() else None

    @app.post("/api/journal/agent", dependencies=[Depends(protection_csrf)])
    async def api_journal_agent(request: Request):
        """Ouvre Claude Code ou Codex (console visible) dans le dossier du code, avec le journal à lire."""
        c = C()
        corps = await request.json()
        source = _source_appli()
        if not source:
            raise HTTPException(409, t("Le code de l'application n'est pas un dépôt Git sur cet ordinateur : copie le journal et "
                                       "donne-le à ton assistant."))
        agents = {a["id"]: a for a in passerelle.lister_agents()}
        agent = agents.get(str(corps.get("agent", "")))
        if not agent or agent.get("genre") == "web":
            raise HTTPException(400, t("Agent inconnu (Réglages › Agents IA)"))
        copie = c.interne / "journal_pour_agent.txt"
        copie.write_text("\n".join(journal.lire(c.interne, 600)), encoding="utf-8")
        consigne = (f"Lis le journal de l'application reelcortex dans « {copie} ». Explique-moi en {langue_mod.langue_ia()} simple ce "
                    "qui ne va pas. Si c'est un défaut du code de ce dépôt, propose une correction et attends mon accord "
                    "avant de modifier quoi que ce soit (suis AGENTS.md).")
        try:
            r = passerelle.lancer_agent(agent, source, consigne)
        except FileNotFoundError as e:
            raise HTTPException(404, str(e))
        journal.ecrire(c.interne, "INFO", f"{agent['nom']} ouvert sur le code de l'application pour lire le journal")
        return r

    # ---------- évolution d'une catégorie (prototype : le camp de bushcraft)
    @app.get("/api/evolution_categorie")
    def api_evolution_cat(categorie: str = Query(..., max_length=120)):
        r = scenarios.evolution(C(), categorie)
        if r is None:
            raise HTTPException(404, t("Pas encore de scène d'évolution pour cette catégorie"))
        return r

    # ---------- mondes : chaque catégorie a sa pièce (cuisine, gym, salle de serveurs…), personnalisable
    def _categories(c):
        return sorted({f.relative_to(c.cerveau).parts[0] for f in graphe.fiches_du_cerveau(c.cerveau)})

    @app.get("/api/mondes")
    def api_mondes():
        c = C()
        return mondes_mod.catalogue(c, _categories(c))

    @app.get("/api/monde")
    def api_monde(categorie: str = Query(..., max_length=120)):
        c = C()
        if categorie not in _categories(c):
            raise HTTPException(404, t("Catégorie inconnue"))
        return {**mondes_mod.monde(c, categorie), "proposition": mondes_mod.proposition(c, categorie)}

    @app.post("/api/mondes/{action}", dependencies=[Depends(protection_csrf)])
    async def api_mondes_action(action: str, request: Request):
        corps = await request.json()
        c = C()
        cat = str(corps.get("categorie", ""))[:120]
        if cat not in _categories(c):
            raise HTTPException(404, t("Catégorie inconnue"))
        if action == "personnaliser":
            return mondes_mod.personnaliser(c, cat, corps.get("choix") if isinstance(corps.get("choix"), dict) else {})
        if action == "oublier":
            mondes_mod.oublier(c, cat)
            return {"oublie": True}
        if action == "proposer":  # l'IA imagine le monde (un appel, jusqu'à une minute ou deux)
            def demander():
                from .moteurs import leger
                m = creer_moteur(c["moteur"]["nom"], c)
                m.verifier()
                return mondes_mod.proposer(c, cat, leger(m), souhait=str(corps.get("souhait") or "")[:300])
            try:
                return await asyncio.to_thread(demander)
            except ValueError as e:
                raise HTTPException(422, str(e))
            except Exception as e:  # noqa: BLE001
                raise HTTPException(502, " ".join(str(e).split())[:300] or t("L'IA n'a pas répondu."))
        if action == "appliquer":
            try:
                return mondes_mod.appliquer_proposition(c, cat)
            except FileNotFoundError as e:
                raise HTTPException(404, str(e))
        raise HTTPException(404, t("Action inconnue"))

    # ---------- retirer une catégorie (fiches déplacées ailleurs ou écartées, rien n'est supprimé)
    @app.get("/api/categories/fiches")
    def api_cat_fiches(categorie: str = Query(..., max_length=120)):
        c = C()
        if categorie not in c.categories:
            raise HTTPException(404, t("Catégorie inconnue"))
        sortie = []
        for rel in categories_mod.fiches_de(c, categorie):
            e = lire_entete(c.cerveau / rel)[0]
            sortie.append({"chemin": rel, "titre": str(e.get("titre") or Path(rel).stem), "resume": str(e.get("resume") or "")[:200]})
        return {"fiches": sortie, "autres": [{"nom": k, "libelle": graphe.nom_affiche(k)} for k in c.categories if k != categorie]}

    @app.post("/api/categories/retirer", dependencies=[Depends(protection_csrf)])
    async def api_cat_retirer(request: Request):
        c = C()
        corps = await request.json()
        cat = str(corps.get("categorie", ""))[:120]
        dest = corps.get("destinations") if isinstance(corps.get("destinations"), dict) else {}
        if ouvrier.actif():
            raise HTTPException(409, t("Un apprentissage est en cours : mets-le sur pause avant de retirer une catégorie."))
        try:
            r = categories_mod.retirer(c, cat, {str(k)[:500]: str(v)[:120] for k, v in dest.items()}, str(corps.get("defaut", ""))[:120])
        except KeyError:
            raise HTTPException(404, t("Catégorie inconnue"))
        except ValueError as e:
            raise HTTPException(400, str(e))
        except OSError as e:  # ce qui a déjà changé de place est entier : on le retrouve, et on peut recommencer
            Index(c.interne / "index.sqlite").reconstruire(c.cerveau)
            raise _occupee(e, cat)
        Index(c.interne / "index.sqlite").reconstruire(c.cerveau)
        structure.regenerer_index(c.cerveau, c.categories)
        evolution.evenement(c, "categorie", texte=t("Catégorie retirée : {0} ({1} fiche(s) déplacée(s))", graphe.nom_affiche(cat), len(r['deplacees'])))
        journal.ecrire(c.interne, "INFO", f"Catégorie {cat} retirée : {len(r['deplacees'])} fiche(s) déplacée(s)")
        return r

    # ---------- sous-catégories (étiquette dans l'entête des fiches, aucun fichier déplacé)
    @app.get("/api/sous_categories")
    def api_sous():
        c = C()
        exist = sous_mod.existantes(c)
        compte: dict[str, int] = {}
        for f in graphe.fiches_du_cerveau(c.cerveau):
            cat = f.relative_to(c.cerveau).parts[0]
            compte[cat] = compte.get(cat, 0) + 1
        cats = [{"nom": cat, "libelle": graphe.nom_affiche(cat), "fiches": n, "sous": exist.get(cat, {}),
                 "sans": n - sum(exist.get(cat, {}).values()), "proposition": sous_mod.proposition(c, cat) is not None,
                 "peut_defaire": sous_mod.peut_defaire(c, cat), "rangeable": n >= sous_mod.SEUIL}
                for cat, n in sorted(compte.items())]
        return {"categories": cats, "statut": rangeur.statut, "seuil": sous_mod.SEUIL}

    @app.get("/api/sous_categories/proposition")
    def api_sous_prop(categorie: str = Query(..., max_length=120)):
        p = sous_mod.proposition(C(), categorie)
        if not p:
            raise HTTPException(404, t("Aucune proposition"))
        p.pop("fiches", None)
        return p

    @app.post("/api/sous_categories/{action}", dependencies=[Depends(protection_csrf)])
    async def api_sous_action(action: str, request: Request):
        corps = await request.json()
        cat = str(corps.get("categorie", ""))[:120]
        c = C()
        if action != "etiqueter" and cat not in {f.relative_to(c.cerveau).parts[0] for f in graphe.fiches_du_cerveau(c.cerveau)}:
            raise HTTPException(404, t("Catégorie inconnue"))
        if action == "proposer":
            if not rangeur.lancer(cat):
                raise HTTPException(409, t("Un rangement est déjà en cours."))
            return {"lance": True}
        if action == "appliquer":
            ren = corps.get("renommer") if isinstance(corps.get("renommer"), dict) else {}
            try:
                n = sous_mod.appliquer(c, cat, {str(a)[:60]: str(b)[:60] for a, b in list(ren.items())[:20]})
            except FileNotFoundError as e:
                raise HTTPException(404, str(e))
            except OSError as e:  # « Appliquer » reprend où il en était
                raise _occupee(e, cat)
            Index(c.interne / "index.sqlite").reconstruire(c.cerveau)
            evolution.evenement(c, "sous_categories", texte=t("{0} rangée en sous-catégories ({1} fiches)", graphe.nom_affiche(cat), n))
            return {"etiquetees": n}
        if action == "abandonner":
            f = sous_mod._fichier_prop(c, cat)
            f.unlink(missing_ok=True)
            return {"abandonne": True}
        if action == "defaire":
            try:
                n = sous_mod.defaire(c, cat)
            except OSError as e:
                raise _occupee(e, cat)
            evolution.evenement(c, "sous_categories", texte=t("Sous-catégories de {0} défaites ({1} fiches)", graphe.nom_affiche(cat), n))
            return {"remises": n}
        if action == "etiqueter":  # changer la sous-catégorie d'une seule fiche (depuis la fiche ouverte)
            f = graphe.fiche_valide(c.cerveau, str(corps.get("chemin", ""))[:500])
            if not f:
                raise HTTPException(404, t("Fiche introuvable"))
            try:
                ancienne = sous_mod.etiqueter(f, str(corps.get("sous", ""))[:60])
            except OSError as e:
                raise _occupee(e, f)
            evolution.evenement(c, "sous_categories", texte=t("Fiche déplacée dans « {0} »", sous_mod.nom_propre(corps.get('sous')) or t("aucune")))
            return {"ancienne": ancienne, "nouvelle": sous_mod.nom_propre(corps.get("sous"))}
        raise HTTPException(404, t("Action inconnue"))

    @app.post("/api/fiche/montrer", dependencies=[Depends(protection_csrf)])
    async def api_montrer(request: Request):
        """Ouvre l'explorateur de fichiers sur le dossier de la fiche, la fiche sélectionnée."""
        corps = await request.json()
        f = graphe.fiche_valide(C().cerveau, str(corps.get("chemin", ""))[:500])
        if not f:
            raise HTTPException(404, t("Fiche introuvable"))
        try:
            montrer_dans_explorateur(f)
        except OSError as e:
            raise HTTPException(500, t("Impossible d'ouvrir le dossier : {0}", e))
        return {"dossier": f.parent.name}

    @app.post("/api/fiche/corbeille", dependencies=[Depends(protection_csrf)])
    async def api_corbeille(request: Request):
        """La fiche et ses images vont dans la corbeille de l'ordinateur (TASK-153). Seulement d'ici : ni une IA, ni un appareil relié."""
        corps = await request.json()
        c, f, rel = _fiche_ouverte(corps.get("chemin"))
        if enfant_mod.actif() and Path(enfant_mod.etat().get("dossier") or "").resolve() == c.cerveau.resolve():
            raise HTTPException(409, t("Ces fiches viennent de ton appareil principal : mets-la à la corbeille depuis celui-ci."))
        if lire_entete(f)[0].get("type") == "element_ia":
            raise HTTPException(409, t("Cet élément se gère dans ta boîte à outils."))
        try:
            return await asyncio.to_thread(corbeille.mettre, c, rel)
        except FileNotFoundError:
            raise HTTPException(404, t("Fiche introuvable"))
        except OSError as e:
            raise _occupee(e, f)

    @app.get("/api/image")
    def api_image(chemin: str = Query(..., max_length=500)):
        f = _dans_le_cerveau(C().cerveau, chemin)
        if not f or f.suffix.lower() not in EXT_IMAGES or not f.is_file():
            raise HTTPException(404, t("Image introuvable"))
        return FileResponse(f, headers={"Cache-Control": "max-age=86400"})

    @app.get("/api/chercher")
    def api_chercher(q: str = Query(..., max_length=200), n: int = Query(30, ge=1, le=100),
                     categorie: str = Query("", max_length=200)):
        from . import sens

        # une connexion SQLite par requête : le serveur répond depuis plusieurs fils d'exécution
        return {"resultats": sens.chercher(C(), q, n=n, categorie=categorie or None),
                "lobes": [] if categorie else lobes.chercher(C(), q, n=n)}

    # ---------- recherche par le sens (TASK-121) : modèle téléchargé une fois, sur clic; tout le calcul se fait ici
    @app.get("/api/sens")
    def api_sens():
        from . import sens

        return sens.etat(C())

    @app.post("/api/sens/preparer", dependencies=[Depends(protection_csrf)])
    def api_sens_preparer():
        from . import sens

        return {"prepare": sens.preparer(C())}

    @app.post("/api/sens", dependencies=[Depends(protection_csrf)])
    async def api_sens_regler(request: Request):
        from . import sens

        corps = await request.json()
        if not isinstance(corps, dict) or not isinstance(corps.get("actif"), bool):
            raise HTTPException(400, t("Rien à enregistrer."))
        c = Config.charger(C().cerveau)
        r = await asyncio.to_thread(sens.regler, c, corps["actif"])
        S["cfg"] = c
        return r

    @app.get("/api/evolution")
    def api_evolution():
        c = C()
        return {"evenements": evolution.histoire(c), **evolution.bilan(c)}

    @app.get("/api/evenements")
    async def api_evenements(request: Request, depuis: int = Query(-1)):
        async def flux():
            cerveau = S["cfg"]
            dernier = depuis if (depuis >= 0 or cerveau is None) else len(evolution.lire(cerveau))
            dernier_travail = ouvrier.dernier
            attente, grandi = 0, True  # à l'ouverture : un jalon franchi pendant que personne ne regardait s'annonce maintenant
            while not await request.is_disconnected():
                if S["cfg"] is not cerveau:  # cerveau choisi ou changé : on repart de sa fin
                    cerveau = S["cfg"]
                    dernier, grandi = len(evolution.lire(cerveau)) if cerveau else 0, True
                if cerveau is not None:
                    for e in evolution.lire(cerveau, depuis=dernier):
                        dernier = max(dernier, int(e.get("n", 0)))
                        grandi = grandi or e.get("type") in evolution.FAIT_GRANDIR
                        yield f"id: {dernier}\nevent: evolution\ndata: {json.dumps(e, ensure_ascii=False)}\n\n"
                    if grandi:  # un jalon franchi s'écrit au registre et part au tour suivant, une seule fois
                        grandi = False
                        await asyncio.to_thread(evolution.annoncer, cerveau)
                for e in ouvrier.evenements(dernier_travail):
                    dernier_travail = e["n"]
                    yield f"event: travail\ndata: {json.dumps(e, ensure_ascii=False)}\n\n"
                attente += 1
                if attente >= 15:  # garde la connexion ouverte
                    attente = 0
                    yield ": ping\n\n"
                await asyncio.sleep(1)

        return StreamingResponse(flux(), media_type="text/event-stream",
                                 headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

    # ------------------------------------------------ son de l'ordi pour la veille (niveaux seulement, rien n'est gardé)
    @app.get("/api/son/etat")
    def api_son_etat():
        ok, raison = son_mod.CAPTEUR.disponible()
        return {"disponible": ok, "raison": raison, "bandes": son_mod.NB}

    @app.get("/api/son")
    async def api_son(request: Request):
        capteur = son_mod.CAPTEUR
        ok, raison = capteur.disponible()
        if not ok:
            raise HTTPException(503, raison)

        return StreamingResponse(son_mod.flux(capteur, request.is_disconnected), media_type="text/event-stream",
                                 headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

    @app.get("/api/apparence")
    def api_apparence():
        return apparence.lire(C())

    @app.get("/api/mutations")
    def api_mutations():
        liste = mutations.lister(C())
        for m in liste:
            if m.get("pertinence") is None:  # stock d'avant : estimation simple, pour trier
                m["pertinence"] = mutations.pertinence_estimee(m)
            m["references"] = [{"texte": l, "url": mutations.lien_web(l)} for l in m.get("liens") or []]
        return {"mutations": liste, "en_attente": sum(1 for m in liste if m.get("statut") == "proposee"),
                "seuil": mutations.SEUIL_UTILE}

    @app.post("/api/mutations/reevaluer", dependencies=[Depends(protection_csrf)])
    async def api_mutations_reevaluer(request: Request):
        corps = await request.json() if request.headers.get("content-type", "").startswith("application/json") else {}
        c = C()
        moteur = None
        if corps.get("ia", True):
            from .moteurs import leger
            try:
                moteur = leger(creer_moteur(c["moteur"]["nom"], c))
                moteur.verifier()
            except Exception:
                moteur = None
        try:
            return await asyncio.to_thread(mutations.reevaluer, c, moteur)
        except Exception as e:  # l'IA en panne : estimation simple
            r = mutations.reevaluer(c, None)
            r["erreur"] = str(e)[:200]
            return r

    # ---------- labo des mutations (TASK-033) : l'agent code la mutation dans une copie, contrôle, tests
    @app.get("/api/mutations/{ident}/labo")
    def api_labo(ident: str):
        try:
            r = labo.rapport(C(), ident)
        except labo.ErreurLabo as e:
            raise HTTPException(404, str(e))
        r["actif"] = labo.actif(ident)
        return r

    @app.get("/api/mutations/{ident}/labo/diff")
    def api_labo_diff(ident: str):
        try:
            return {"diff": labo.diff(C(), ident)}
        except labo.ErreurLabo as e:
            raise HTTPException(404, str(e))

    @app.post("/api/mutations/{ident}/labo/{action}", dependencies=[Depends(protection_csrf)])
    async def api_labo_action(ident: str, action: str, request: Request):
        corps = await request.json() if request.headers.get("content-type", "").startswith("application/json") else {}
        try:
            if action == "lancer":
                return labo.lancer(C(), ident)
            if action == "integrer":
                if ouvrier.actif():
                    raise HTTPException(409, t("Un traitement est en cours : attends qu'il finisse avant d'intégrer."))
                empreinte = corps.get("empreinte")
                if not isinstance(empreinte, str) or not empreinte:
                    raise HTTPException(400, t("Empreinte du rapport manquante : relis le rapport avant d'intégrer."))
                return await asyncio.to_thread(labo.integrer, C(), ident, empreinte, bool(corps.get("confirmer")),
                                               None, None, labo.installeur(fermer_programme))
            if action == "annuler":
                if ouvrier.actif():
                    raise HTTPException(409, t("Un traitement est en cours : attends qu'il finisse avant d'annuler."))
                return await asyncio.to_thread(labo.annuler, C(), ident, None, labo.installeur(fermer_programme))
            if action == "refuser":
                return labo.refuser(C(), ident)
        except labo.ErreurLabo as e:
            raise HTTPException(409, str(e))
        raise HTTPException(404, t("Action inconnue"))

    @app.post("/api/mutations/{ident}/{action}", dependencies=[Depends(protection_csrf)])
    def api_decider(ident: str, action: str):
        if action in ("archiver", "remettre"):
            try:
                return mutations.archiver(C(), ident, action == "archiver")
            except KeyError:
                raise HTTPException(404, t("Amélioration introuvable"))
            except ValueError as e:
                raise HTTPException(409, str(e))
        if action not in ("approuver", "refuser"):
            raise HTTPException(404, t("Action inconnue"))
        try:
            return mutations.decider(C(), ident, approuver=action == "approuver")
        except KeyError:
            raise HTTPException(404, t("Amélioration introuvable"))
        except ValueError as e:
            raise HTTPException(409, str(e))

    @app.post("/api/apparence", dependencies=[Depends(protection_csrf)])
    async def api_apparence_ecrire(request: Request):
        """Personnalisation par l'usager : mêmes bornes que les mutations (liste blanche), version conservée."""
        corps = await request.json()
        if not isinstance(corps, dict) or not corps:
            raise HTTPException(400, t("Rien à enregistrer."))
        actuelle = apparence.lire(C())
        if "palette" in corps:  # la palette envoyée remplace l'ancienne (on peut donc retirer une couleur)
            actuelle["palette"] = {}
        return apparence.ecrire(C(), apparence.valider(corps, base=actuelle), "personnalisation")

    @app.post("/api/apparence/defaut", dependencies=[Depends(protection_csrf)])
    def api_apparence_defaut():
        return apparence.ecrire(C(), apparence.defauts(), "remise par défaut")

    @app.post("/api/apparence/annuler", dependencies=[Depends(protection_csrf)])
    def api_annuler():
        prop = mutations.annuler_derniere(C())
        if not prop:
            raise HTTPException(409, t("Aucune amélioration visuelle à annuler"))
        return {"annulee": prop["id"], "apparence": apparence.lire(C())}

    @app.get("/api/info")
    def api_info():
        c = S["cfg"]
        import sys

        return JSONResponse({
            "version": __version__, "pret": c is not None,
            "cerveau": c.cerveau.name if c else None, "chemin": str(c.cerveau) if c else None,
            "defaut": str(Path.home() / "Documents" / t("Cerveau_Videos")), "windows": sys.platform == "win32",
        })

    # ---------- version et mises à jour (maj.py) : jamais au démarrage, seulement quand l'interface le demande
    def _verifier_maj() -> bool:
        c = S["cfg"]
        return bool(c.data.get("general", {}).get("verifier_mises_a_jour", True)) if c else True

    @app.get("/api/version")
    async def api_version(forcer: bool = Query(False)):
        d = await asyncio.to_thread(maj_mod.etat, _verifier_maj(), forcer)
        return {**d, "reglable": S["cfg"] is not None}  # le réglage vit dans le cerveau

    @app.get("/api/maj")
    def api_maj_statut():
        return dict(maj_mod.STATUT)

    @app.post("/api/maj", dependencies=[Depends(protection_csrf)])
    async def api_maj():
        if ouvrier.actif():
            raise HTTPException(409, t("Un traitement est en cours : attends qu'il finisse avant de mettre à jour."))
        d = await asyncio.to_thread(maj_mod.etat, True, False)
        if not d["nouvelle"]:
            return {"lance": False, "mode": d["mode"], "message": t("Déjà à jour (version {0}).", d["version"])}

        dern = maj_mod.derniere_version()
        return await asyncio.to_thread(maj_mod.mettre_a_jour, dern.get("tag") or f"v{d['derniere']}", fermer=fermer_programme)

    # ---------- assistant : choisir ou créer le cerveau
    @app.post("/api/cerveau/parcourir", dependencies=[Depends(protection_csrf)])
    def api_parcourir():
        """Ouvre la fenêtre « Choisir un dossier » du système, sur l'ordi où tourne le serveur."""
        depart = S["cfg"].cerveau.parent if S["cfg"] else Path.home() / "Documents"
        try:
            return {"chemin": systeme.choisir_dossier(t("Où ranger ton cerveau ?"), depart)}
        except systeme.ChoixImpossible as e:
            raise HTTPException(501, str(e))

    @app.post("/api/cerveau", dependencies=[Depends(protection_csrf)])
    async def api_cerveau(request: Request):
        corps = await request.json()
        if ouvrier.actif():
            raise HTTPException(409, t("Un traitement est en cours : attends qu'il finisse pour changer de cerveau."))
        try:
            chemin = choisir_emplacement(corps.get("chemin", ""))
            chemin.mkdir(parents=True, exist_ok=True)
            nouveau = preparer_cerveau(chemin, memoriser=False)
            with verrou_cerveau:  # une seule décision : l'ouvrier ne tourne pas ET on change (rien ne démarre entre les deux)
                if ouvrier.actif():
                    raise HTTPException(409, t("Un traitement est en cours : attends qu'il finisse pour changer de cerveau."))
                memoriser_cerveau(chemin)  # écrit d'abord : s'il échoue, rien ne change (revue 048-5)
                S["cfg"] = nouveau
        except ValueError as e:
            raise HTTPException(400, str(e))
        except OSError as e:
            raise HTTPException(400, t("Impossible de créer le dossier : {0}", e.strerror or e))
        return {"chemin": str(chemin), "cerveau": chemin.name}

    # ---------- TASK-090 : cet appareil, enfant d'un ReelCortex « mère » (copie des fiches, la mère apprend)
    def _reindexer_enfant(chemins: list[str]) -> None:
        c = S["cfg"]
        m = enfant_mod.etat()
        if c is None or not m.get("actif") or Path(m["dossier"]).resolve() != c.cerveau.resolve():
            return
        idx = Index(c.interne / "index.sqlite")
        for ch in chemins:
            f = c.cerveau / ch
            if f.suffix == ".md" and f.is_file():
                idx.ajouter(c.cerveau, f, valider=False)
        idx.db.commit()

    suiveur = enfant_mod.Suiveur(_reindexer_enfant)
    app.state.suiveur = suiveur
    suiveur.lancer()

    @app.get("/api/enfant")
    def api_enfant():
        return enfant_mod.etat() | {"dossier_defaut": str(enfant_mod.dossier_defaut())}

    @app.post("/api/enfant/devenir", dependencies=[Depends(protection_csrf)])
    async def api_enfant_devenir(request: Request):
        corps = await request.json()
        if ouvrier.actif():
            raise HTTPException(409, t("Un traitement est en cours : attends qu'il finisse pour changer de cerveau."))
        try:
            e = enfant_mod.devenir(str(corps.get("id", "")), str(corps.get("dossier") or "") or None)
            chemin = Path(e["dossier"])
            nouveau = preparer_cerveau(chemin, memoriser=False)
            with verrou_cerveau:
                memoriser_cerveau(chemin)
                S["cfg"] = nouveau
        except ValueError as err:
            raise HTTPException(400, str(err))
        except OSError as err:
            raise HTTPException(400, t("Impossible de créer le dossier : {0}", err.strerror or err))
        # la première copie peut être longue (toutes les fiches et leurs images) : on la fait ici, la page attend
        etat_ = await asyncio.to_thread(enfant_mod.synchroniser, _reindexer_enfant)
        return etat_ | {"chemin": str(chemin)}

    @app.post("/api/enfant/synchroniser", dependencies=[Depends(protection_csrf)])
    async def api_enfant_synchroniser():
        try:
            return await asyncio.to_thread(enfant_mod.synchroniser, _reindexer_enfant)
        except ValueError as err:
            raise HTTPException(409, str(err))

    @app.post("/api/enfant/quitter", dependencies=[Depends(protection_csrf)])
    def api_enfant_quitter():
        return enfant_mod.quitter()

    @app.post("/api/enfant/oublier-refuses", dependencies=[Depends(protection_csrf)])
    def api_enfant_oublier_refuses():
        return enfant_mod.oublier_refuses()

    # ---------- apprendre : liens, vidéos, exports
    def _pas_sur_un_enfant() -> None:
        if enfant_mod.actif():
            raise HTTPException(409, t("Sur cet appareil, c'est ton appareil principal ({0}) qui apprend : ajoute ce fichier depuis "
                                       "celui-ci.",
                                       enfant_mod.etat().get("nom", "?")))

    verrou_cerveau = threading.RLock()  # changement de cerveau ⟂ mise en file de l'autodidacte (revue 048-2)

    def _ajouter(sources: list[str], origine: str, lancer: bool, trier: str = "auto", c: Config | None = None) -> dict:
        c = c or C()
        seuil = int((c.data.get("tri") or {}).get("seuil", 20) or 0)
        if trier == "oui" or (trier == "auto" and seuil and len(sources) >= seuil):
            r = tri_mod.Tri(c).ajouter(sources, origine)  # grosse liste : tri rapide d'abord
            if r["a_trier"]:
                trieur.lancer()
            return {"tri": True, "trouves": r["trouves"], "ajoutes": r["a_trier"], "deja": r["deja"]}
        etat = Etat(c.interne / "etat.sqlite")
        nouveaux = sum(etat.ajouter(src, origine) for src in sources)
        if lancer and nouveaux:
            ouvrier.lancer()
        return {"trouves": len(sources), "ajoutes": nouveaux, "deja": len(sources) - nouveaux}

    # ---------- mode autodidacte (TASK-042) : le cerveau cherche seul des vidéos sur un sujet, chaque jour
    from . import autodidacte as auto_mod

    def _connu(url: str, c=None) -> bool:
        etat_ = Etat((c or C()).interne / "etat.sqlite")
        return etat_.db.execute("SELECT 1 FROM elements WHERE source = ?", (normaliser(url),)).fetchone() is not None

    def _auto_ajouter(urls: list[str], sujet: str, c=None) -> dict:
        """Dans la file du cerveau `c` seulement : s'il n'est plus le cerveau ouvert, rien n'est ajouté (revue 048)."""
        sources = [normaliser(u) for u in urls]
        with verrou_cerveau:  # vérifier, écrire dans la file ET lancer, sans changement de cerveau entre les trois
            if c is not None and (S["cfg"] is None or S["cfg"].cerveau.resolve() != c.cerveau.resolve()):
                raise RuntimeError("cerveau changé")
            return _ajouter(sources, f"autodidacte : {sujet}"[:80], True, "non", c)

    @app.get("/api/autodidacte")
    def api_auto():
        return {"sujets": auto_mod.lire(C().cerveau), "defaut": auto_mod.DEFAUT}

    @app.post("/api/autodidacte", dependencies=[Depends(protection_csrf)])
    async def api_auto_creer(request: Request):
        try:
            sj = auto_mod.creer(C().cerveau, await request.json())
        except ValueError as e:
            raise HTTPException(400, t(str(e)))
        if sj.get("actif"):  # premier passage tout de suite (seulement si le sujet est actif)
            threading.Thread(target=lambda: _auto_passer(sj["id"]), daemon=True, name="s2b-autodidacte").start()
        return sj

    @app.post("/api/autodidacte/{ident}", dependencies=[Depends(protection_csrf)])
    async def api_auto_modifier(ident: str, request: Request):
        try:
            return auto_mod.modifier(C().cerveau, ident[:8], await request.json())
        except KeyError:
            raise HTTPException(404, "Sujet introuvable")
        except ValueError as e:
            raise HTTPException(400, t(str(e)))

    @app.post("/api/autodidacte/{ident}/retirer", dependencies=[Depends(protection_csrf)])
    def api_auto_retirer(ident: str):
        if not auto_mod.retirer(C().cerveau, ident[:8]):
            raise HTTPException(404, "Sujet introuvable")
        return {"retire": True}

    def _auto_passer(ident: str, forcer: bool = False) -> dict:
        c = S["cfg"]  # le même cerveau pour toute l'opération : recherche, filtre et file
        if c is None:
            return {"trouves": 0}
        try:
            return auto_mod.passer(c.cerveau, ident, lambda u: _connu(u, c), lambda urls, suj: _auto_ajouter(urls, suj, c), forcer)
        except KeyError:
            return {"trouves": 0}

    @app.post("/api/autodidacte/{ident}/chercher", dependencies=[Depends(protection_csrf)])
    async def api_auto_chercher(ident: str):
        if not any(x["id"] == ident for x in auto_mod.lire(C().cerveau)):
            raise HTTPException(404, "Sujet introuvable")
        return await asyncio.to_thread(_auto_passer, ident[:8], True)

    @app.post("/api/autodidacte/{ident}/decider", dependencies=[Depends(protection_csrf)])
    async def api_auto_decider(ident: str, request: Request):
        corps = await request.json()
        if not isinstance(corps.get("garder"), bool):  # accord ou refus EXPLICITE (revue 048)
            raise HTTPException(400, t("garder : oui ou non attendu"))
        try:
            p = auto_mod.decider(C().cerveau, ident[:8], str(corps.get("video", ""))[:20], corps["garder"])
        except KeyError:
            raise HTTPException(404, "Proposition introuvable")
        sj = next((x for x in auto_mod.lire(C().cerveau) if x["id"] == ident), {"sujet": ""})
        return {"ajout": _auto_ajouter([p["url"]], sj["sujet"]) if p else None}

    def _auto_veille() -> None:  # une fois par jour et par sujet actif (vérifié toutes les 30 minutes)
        import time as _time

        _time.sleep(90)
        while True:
            try:
                if S["cfg"] is not None:
                    for ident in auto_mod.a_passer(S["cfg"].cerveau):
                        _auto_passer(ident)
            except Exception:  # noqa: BLE001 - la veille ne doit jamais tomber
                pass
            _time.sleep(1800)

    if os.environ.get("S2B_AUTODIDACTE", "1") != "0":
        threading.Thread(target=_auto_veille, daemon=True, name="s2b-autodidacte-veille").start()

    # ---------- sauvegarde dans un dossier de nuage (TASK-103) : copie du cerveau, jamais vers un serveur à nous
    from . import sauvegarde as svg_mod

    def _svg_etat(c: Config) -> dict:
        d = svg_mod.reglages(c.cerveau)
        dest = svg_mod.destination(c.cerveau, d)
        return {**d, "mot_de_passe": svg_mod.a_un_mot_de_passe(c.cerveau), "destination": str(dest) if dest else "",
                "copie_claire": svg_mod.copie_claire_restante(c.cerveau, d),
                "frequences": list(svg_mod.FREQUENCES), "suggestions": svg_mod.suggestions()}

    @app.get("/api/sauvegarde")
    def api_svg():
        return _svg_etat(C())

    @app.post("/api/sauvegarde", dependencies=[Depends(protection_csrf)])
    async def api_svg_modifier(request: Request):
        c = C()
        try:
            await asyncio.to_thread(svg_mod.modifier, c.cerveau, await request.json())
        except (ValueError, TypeError) as e:
            raise HTTPException(400, t(str(e)))
        return _svg_etat(c)

    @app.post("/api/sauvegarde/parcourir", dependencies=[Depends(protection_csrf)])
    def api_svg_parcourir():
        try:
            return {"chemin": systeme.choisir_dossier(t("Où mettre la sauvegarde ?"), Path.home())}
        except systeme.ChoixImpossible as e:
            raise HTTPException(501, str(e))

    @app.post("/api/sauvegarde/maintenant", dependencies=[Depends(protection_csrf)])
    async def api_svg_maintenant():
        c = C()
        try:
            bilan = await asyncio.to_thread(svg_mod.sauvegarder, c.cerveau)
        except ValueError as e:
            raise HTTPException(400, str(e))
        except RuntimeError as e:
            raise HTTPException(409, str(e))
        except OSError as e:
            raise HTTPException(500, t("Copie impossible : {0}", e))
        return {"bilan": bilan, **_svg_etat(c)}

    @app.post("/api/sauvegarde/oublier-mot-de-passe", dependencies=[Depends(protection_csrf)])
    def api_svg_oublier():
        c = C()
        if svg_mod.reglages(c.cerveau).get("chiffrer"):  # suspendue, jamais poursuivie en clair sans qu'on le demande
            svg_mod.modifier(c.cerveau, {"actif": False})
        svg_mod.oublier_mot_de_passe(c.cerveau)
        return _svg_etat(c)

    @app.post("/api/sauvegarde/examiner", dependencies=[Depends(protection_csrf)])
    async def api_svg_examiner(request: Request):
        corps = await request.json()
        try:
            choix = svg_mod.lister(Path(str(corps.get("source", "")).strip()))
            if len(choix) == 1:
                return {"source": choix[0]["chemin"], "chiffree": choix[0]["chiffree"], "choix": choix}
            if not choix:
                raise ValueError(t("Aucune sauvegarde ReelCortex dans ce dossier."))
            return {"source": "", "chiffree": False, "choix": choix}
        except (ValueError, OSError) as e:
            raise HTTPException(400, str(e))

    @app.post("/api/sauvegarde/restaurer", dependencies=[Depends(protection_csrf)])
    async def api_svg_restaurer(request: Request):
        corps = await request.json()
        try:
            return await asyncio.to_thread(svg_mod.restaurer, Path(str(corps.get("source", "")).strip()),
                                           Path(str(corps.get("cible", "")).strip()), str(corps.get("mot_de_passe", "")),
                                           corps.get("precedente") is True)
        except (ValueError, OSError) as e:
            raise HTTPException(400, str(e))

    def _svg_veille() -> None:  # vérifie toutes les 10 minutes si une sauvegarde est due
        import time as _time

        _time.sleep(120)
        while True:
            try:
                c = S["cfg"]
                if c is not None and svg_mod.a_faire(c.cerveau):
                    svg_mod.sauvegarder(c.cerveau)
            except Exception:  # noqa: BLE001 - l'erreur est notée dans les réglages; la veille ne tombe jamais
                pass
            _time.sleep(600)

    if os.environ.get("S2B_SAUVEGARDE", "1") != "0":
        threading.Thread(target=_svg_veille, daemon=True, name="s2b-sauvegarde-veille").start()

    @app.post("/api/apprendre", dependencies=[Depends(protection_csrf)])
    async def api_apprendre(request: Request):
        corps = await request.json()
        texte = str(corps.get("texte", ""))
        if len(texte) > MAX_TEXTE:  # coupé, il perdrait des liens sans le dire
            raise HTTPException(413, t("Texte trop long : colle tes liens en plusieurs fois."))
        liens = liens_dans_texte(texte)
        if not liens:
            liens = [normaliser(m) for m in re.findall(r"https?://\S+", texte)]
        if not liens:
            raise HTTPException(400, t("Aucun lien de vidéo trouvé. Colle un lien qui commence par https://"))
        trier = corps.get("trier", "auto") if corps.get("trier") in ("auto", "oui", "non") else "auto"
        if enfant_mod.actif():  # TASK-090 : c'est la mère qui apprend; hors ligne, les liens attendent ici
            try:
                r = await asyncio.to_thread(enfant_mod.envoyer, "\n".join(liens))
            except ValueError as err:
                raise HTTPException(403, str(err))
            return {"trouves": len(liens), "ajoutes": len(liens) if r["envoye"] else 0, "deja": 0, "enfant": r}
        return _ajouter(liens, "interface", bool(corps.get("lancer", True)), trier)

    @app.post("/api/apprendre/outil", dependencies=[Depends(protection_csrf)])
    async def api_apprendre_outil(request: Request):
        """Un prompt ou un skill collé (TASK-087) : l'IA le range dans la boîte à outils avec son mode d'emploi."""
        _pas_sur_un_enfant()
        corps = await request.json()
        try:
            f = outils_perso.deposer_texte(C(), str(corps.get("texte", ""))[:outils_perso.MAX_TEXTE + 1],
                                           str(corps.get("nom", ""))[:80])
        except ValueError as e:
            raise HTTPException(400, str(e))
        return {"genre": "outil", **_ajouter([str(f.resolve())], "interface", bool(corps.get("lancer", True)))}

    @app.post("/api/apprendre/fichier", dependencies=[Depends(protection_csrf)])
    async def api_apprendre_fichier(request: Request, nom: str = Query(..., max_length=255),
                                    lancer: bool = Query(True), trier: str = Query("auto", pattern="^(auto|oui|non)$"),
                                    outil: bool = Query(False)):
        _pas_sur_un_enfant()
        c = C()
        ext = Path(nom).suffix.lower()
        if ext in outils_perso.EXT_OUTIL and (outil or ext in outils_perso.EXT_TOUJOURS):
            maxi = outils_perso.MAX_ARCHIVE if ext in outils_perso.EXT_ARCHIVE else outils_perso.MAX_FICHIER
            outil = True
        elif outil:
            raise HTTPException(415, t("Un prompt ou un skill : fichier .md, .txt, .prompt, .mdc, .skill ou .zip."))
        elif ext in EXTENSIONS_VIDEO:
            maxi = MAX_VIDEO
        elif ext in EXTENSIONS_DOCUMENT:
            maxi = MAX_DOCUMENT
        elif ext in EXT_EXPORTS:
            maxi = MAX_EXPORT
        else:
            raise HTTPException(415, t("Type de fichier non pris en charge : dépose une vidéo (mp4, avi, mkv, mov…), "
                                       "un document (pdf, docx, odt) ou un export Messenger (zip, json, html)."))
        attente = c.interne / "televersements"
        attente.mkdir(parents=True, exist_ok=True)
        tmp = _fichier_temporaire(attente, ext)
        taille = 0
        try:
            with open(tmp, "wb") as fh:
                async for morceau in request.stream():
                    taille += len(morceau)
                    if taille > maxi:
                        raise HTTPException(413, t("Fichier trop gros."))
                    fh.write(morceau)
            if taille == 0:
                raise HTTPException(400, t("Fichier vide."))
            if ext == ".zip" and not outil and taille <= outils_perso.MAX_ARCHIVE and outils_perso.zip_est_skill(tmp):
                outil = True  # un paquet de skill (avec son SKILL.md), pas un export Messenger
            if outil:
                if ext in outils_perso.EXT_ARCHIVE and not outils_perso.zip_est_skill(tmp):
                    raise HTTPException(400, t("Pas de SKILL.md dans ce paquet : ce n'est pas un skill."))
                depot = c.cerveau / outils_perso.DEPOT
                depot.mkdir(parents=True, exist_ok=True)
                dest = ecriture.deplacer_sans_ecraser(tmp, depot, *_base_et_suffixe(nom))
                return {"genre": "outil", **_ajouter([str(dest.resolve())], "interface", lancer)}
            if ext in EXTENSIONS_VIDEO or ext in EXTENSIONS_DOCUMENT:
                depot = c.cerveau / structure.DEPOT_VIDEOS
                depot.mkdir(parents=True, exist_ok=True)
                dest = ecriture.deplacer_sans_ecraser(tmp, depot, *_base_et_suffixe(nom))
                return {"genre": "document" if ext in EXTENSIONS_DOCUMENT else "video",
                        **_ajouter([str(dest.resolve())], "interface", lancer)}
            try:
                liens = liens_dans_chemin(tmp)
            except Exception:
                raise HTTPException(400, t("Fichier illisible (zip abîmé ?)."))
            if not liens:
                raise HTTPException(400, t("Aucun lien de vidéo trouvé dans ce fichier."))
            return {"genre": "export", **_ajouter(liens, f"import {_nom_sur(nom)}", lancer, trier)}
        finally:
            tmp.unlink(missing_ok=True)

    def _suivre_projet(parent: Path) -> None:
        """Un projet créé par « Nouveau » apparaît dans Mes projets, même hors des dossiers surveillés."""
        try:
            racines = [Path(x).resolve() for x in projets.reglages()["racines"]]
            p = parent.resolve()
            if not any(p == r or r in p.parents or (p.parent == r) for r in racines):
                projets.ajouter_racine(str(p))
            projets._cache["quand"] = 0.0
        except (ValueError, OSError):
            pass

    # ---------- mes projets de code (TASK-019) : lecture seule, gestes sur clic seulement
    @app.get("/api/projets")
    def api_projets(rafraichir: bool = Query(False)):
        r = projets.reglages()
        return {"projets": projets.lister(rafraichir), "racines": r["racines"], "vscode": projets.vscode_present(),
                "agents": passerelle.lister_agents()}

    @app.get("/api/projets/github")
    def api_projets_github(rafraichir: bool = Query(False)):
        gh = projets.github(rafraichir)
        return {"ok": gh["ok"], "message": gh["message"], "absents": projets.absents_du_pc(projets.lister(), gh)}

    @app.post("/api/projets/parcourir", dependencies=[Depends(protection_csrf)])
    def api_projets_parcourir():
        try:
            return {"chemin": systeme.choisir_dossier(t("Dossier où sont rangés des projets"), Path.home(), True)}
        except systeme.ChoixImpossible as e:
            raise HTTPException(501, str(e))

    @app.post("/api/projets/{action}", dependencies=[Depends(protection_csrf)])
    async def api_projets_action(action: str, request: Request):
        corps = {}
        if request.headers.get("content-type", "").startswith("application/json"):
            corps = await request.json()
        if action == "racine_ajouter":
            try:
                return projets.ajouter_racine(str(corps.get("chemin", ""))[:1000])
            except ValueError as e:
                raise HTTPException(400, str(e))
        if action == "racine_retirer":
            return projets.retirer_racine(str(corps.get("chemin", ""))[:1000])
        if action == "cloner":
            try:
                dest = projets.cloner(str(corps.get("depot", ""))[:200])
            except (ValueError, FileExistsError) as e:
                raise HTTPException(400, str(e))
            except (FileNotFoundError, RuntimeError, subprocess.TimeoutExpired) as e:
                raise HTTPException(502, str(e))
            return {"chemin": str(dest)}
        chemin = str(corps.get("chemin", ""))[:1000]
        d = projets.projet_valide(chemin)
        if d is None:
            raise HTTPException(404, t("Projet introuvable (rafraîchis la liste)."))
        p = next(x for x in projets.lister() if x["chemin"] == chemin)
        try:
            if action == "agent":
                agents = {a["id"]: a for a in passerelle.lister_agents()}
                agent = agents.get(str(corps.get("agent", "")))
                if not agent:
                    raise HTTPException(400, t("Agent inconnu."))
                consigne = str(corps.get("consigne") or projets.consigne_depart(p, agent["id"]))[:2000]
                r = passerelle.lancer_agent(agent, d, consigne)
                projets.retenir_agent(chemin, agent["id"])
                return r
            if action == "dossier":
                montrer_dans_explorateur(d / ".git" if (d / ".git").exists() else d)
                return {"ok": True}
            if action == "vscode":
                projets.ouvrir_vscode(d)
                return {"ok": True}
            if action == "github_web":
                if not p.get("github"):
                    raise HTTPException(400, t("Ce projet n'est pas relié à GitHub."))
                import webbrowser
                webbrowser.open(f"https://github.com/{p['github']}")
                return {"ok": True}
            if action == "verifier":
                return projets.verifier_github(d)
            if action == "masquer":
                projets.masquer(chemin, corps.get("masque", True) is not False)
                return {"ok": True}
            if action == "lobe":
                l = lobes.ajouter(C(), str(d), p["nom"])
                indexeur.demander(l["id"])
                return {"lobe": l["id"]}
        except HTTPException:
            raise
        except (FileNotFoundError, RuntimeError, ValueError, OSError, subprocess.TimeoutExpired) as e:
            raise HTTPException(502, str(e)[:300])
        raise HTTPException(404, t("Action inconnue"))

    # ---------- tri rapide d'une grosse liste (TASK-018)
    @app.get("/api/tri")
    def api_tri():
        return {"resume": tri_mod.Tri(C()).resume(), "statut": trieur.statut, "actif": trieur.actif(),
                "criteres": tri_mod.CRITERES_DEFAUT}

    @app.get("/api/tri/elements")
    def api_tri_elements(verdict: str | None = Query(None, pattern="^(garder|revoir|ecarter)$"),
                         ecartes: bool = Query(False), decides: bool = Query(False)):
        if decides:
            return {"elements": tri_mod.Tri(C()).decides()}
        return {"elements": tri_mod.Tri(C()).elements(verdict, appliques=ecartes)}

    @app.get("/api/tri/miniature")
    def api_tri_miniature(source: str = Query(..., max_length=2000)):
        f = tri_mod.Tri(C()).miniature(source)
        if not f:
            raise HTTPException(404, t("Pas d'image"))
        return FileResponse(f, media_type="image/webp", headers={"Cache-Control": "max-age=86400"})

    @app.get("/api/tri/apercu")
    def api_tri_apercu(source: str = Query(..., max_length=2000)):
        try:
            f = tri_mod.apercu(tri_mod.Tri(C()), source)
        except KeyError:
            raise HTTPException(404, t("Lien absent du tri"))
        except Exception as e:
            raise HTTPException(502, t("Vidéo impossible à préparer : {0}", ' '.join(str(e).split())[:200]))
        return FileResponse(f, media_type="video/mp4" if f.suffix == ".mp4" else None)

    @app.post("/api/tri/apercu/preparer", dependencies=[Depends(protection_csrf)])
    async def api_tri_apercu_preparer(request: Request):
        source = str((await request.json()).get("source", ""))[:2000]
        tr = tri_mod.Tri(C())

        def preparer():
            try:
                tri_mod.apercu(tr, source)
            except Exception:
                pass  # simple préparation d'avance : l'erreur réelle sera montrée au clic
        import threading as _th
        _th.Thread(target=preparer, daemon=True).start()
        return {"prepare": True}

    @app.post("/api/tri/{action}", dependencies=[Depends(protection_csrf)])
    async def api_tri_action(action: str, request: Request):
        corps = {}
        if request.headers.get("content-type", "").startswith("application/json"):
            corps = await request.json()
        tr = tri_mod.Tri(C())
        if action == "lancer":
            return {"lance": trieur.lancer()}
        if action == "pause":
            trieur.pause()
            return {"pause": True}
        if action == "choisir":
            sources = [str(s)[:2000] for s in (corps.get("sources") or [])][:5000]
            choix = corps.get("choix")
            try:
                return {"modifies": tr.choisir(sources, choix if choix in ("garder", "ecarter") else None)}
            except ValueError as e:
                raise HTTPException(400, str(e))
        if action == "appliquer":
            if trieur.actif():
                raise HTTPException(409, t("Le tri n'est pas fini : attends la fin ou mets-le en pause."))
            r = tr.appliquer()
            if corps.get("lancer", True) and r["gardes"]:
                ouvrier.lancer()
            return r
        if action == "appliquer_surs":  # apprendre tout de suite ce qui est sûr; le reste se décide au fil
            r = tr.appliquer_surs()
            if corps.get("continu") is not None:
                tr.continu(bool(corps.get("continu")))
            if r["gardes"]:
                ouvrier.lancer()
            return r
        if action == "decider":
            try:
                r = tr.decider(str(corps.get("source", ""))[:2000], str(corps.get("choix", "")))
            except KeyError:
                raise HTTPException(404, t("Lien absent du tri"))
            except ValueError as e:
                raise HTTPException(400, str(e))
            if r.get("final") == "garder" and r.get("applique"):
                ouvrier.lancer()
            return r
        if action == "annuler":
            return {"annule": tr.annuler_decision(str(corps.get("source", ""))[:2000])}
        if action == "continu":
            return {"continu": tr.continu(bool(corps.get("actif")))}
        if action == "remettre":
            if not tr.remettre(str(corps.get("source", ""))[:2000]):
                raise HTTPException(404, t("Lien introuvable parmi les écartés"))
            return {"remis": True}
        raise HTTPException(404, t("Action inconnue"))

    # ---------- file d'attente
    @app.get("/api/file")
    def api_file():
        c = C()
        etat = Etat(c.interne / "etat.sqlite")
        elements = etat.elements()
        titres = tri_mod.Tri(c).titres([e["source"] for e in elements])  # titres lus au tri, s'il y a lieu
        for e in elements:
            if titres.get(e["source"]):
                e["titre"] = titres[e["source"]]
            if e["statut"] == "echec":
                e["conseil"] = travaux.conseil(e.get("erreur") or "")
            if not e["source"].startswith("http"):
                e["affiche"] = Path(e["source"]).name  # jamais le chemin complet
                if outils_perso.est_outil(c, e["source"]):  # prompt collé : son début, pas le nom interne (TASK-087)
                    e["affiche"] = t("Prompt ou skill : {0}", re.sub(r"-[0-9a-f]{10}\.md$", "", e["affiche"]).replace("-", " "))
        return {"compte": etat.compte(), "ouvrier": ouvrier.statut, "elements": elements, "par_moteur": etat.par_moteur()}

    @app.post("/api/file/{action}", dependencies=[Depends(protection_csrf)])
    async def api_file_action(action: str, request: Request):
        corps = {}
        if request.headers.get("content-type", "").startswith("application/json"):
            corps = await request.json()
        source = corps.get("source") or None
        etat = Etat(C().interne / "etat.sqlite")
        if action == "lancer":
            return {"lance": ouvrier.lancer()}
        if action == "arreter":
            ouvrier.arreter()
            return {"arret": True}
        if action == "reessayer":
            n = etat.remettre(source)
            if n:
                ouvrier.lancer()
            return {"remis": n}
        if action == "retirer":
            if not source:
                raise HTTPException(400, t("Quel élément ?"))
            if source == ouvrier.statut.get("source"):
                raise HTTPException(409, t("Cet élément est en cours de traitement."))
            return {"retire": etat.ignorer(source)}
        raise HTTPException(404, t("Action inconnue"))

    # ---------- réglages
    # démarrer avec Windows (TASK-119) : local seulement, jamais offert au réseau
    @app.get("/api/demarrage")
    def api_demarrage():
        from . import demarrage

        return demarrage.etat()

    @app.post("/api/demarrage", dependencies=[Depends(protection_csrf)])
    async def api_demarrage_regler(request: Request):
        from . import demarrage

        corps = await request.json()
        if not isinstance(corps, dict) or not isinstance(corps.get("actif"), bool):
            raise HTTPException(400, t("Rien à enregistrer."))
        if not demarrage.disponible():
            raise HTTPException(400, t("Le démarrage automatique n’existe que sous Windows."))
        try:
            return demarrage.regler(corps["actif"])
        except OSError as e:
            raise HTTPException(500, t("Windows a refusé : {0}", e.strerror or e))

    @app.post("/api/quitter", dependencies=[Depends(protection_csrf)])
    def api_quitter():
        """Fermer ReelCortex : il n'a plus de fenêtre à lui (TASK-132). Local seulement, jamais offert au réseau."""
        fermer_programme(0.4, secours=3.0)  # une page encore ouverte garde sa ligne d'événements : on ne l'attend pas longtemps
        return {"ferme": True}

    @app.get("/api/reglages")
    def api_reglages():
        c = Config.charger(C().cerveau)
        valeurs = {}
        for cle in REGLAGES:
            section, nom = cle.split(".")
            valeurs[cle] = c.data.get(section, {}).get(nom)
        cookies = str(c["video"].get("cookies_fichier") or "")
        valeurs["video.cookies_fichier"] = ""  # le chemin n'est pas renvoyé, seulement sa présence
        return {"valeurs": valeurs, "cle_api": coffre.cle_enregistree(),
                "cookies": bool(cookies) and Path(cookies).exists(), "chemin": str(c.cerveau),
                "outils": {n: bool(shutil.which(n)) for n in ("claude", "codex", "ollama")}}

    @app.post("/api/reglages", dependencies=[Depends(protection_csrf)])
    async def api_reglages_ecrire(request: Request):
        corps = await request.json()
        if not isinstance(corps, dict) or not corps:
            raise HTTPException(400, t("Rien à enregistrer."))
        c = Config.charger(C().cerveau)
        for cle, valeur in corps.items():
            if cle not in REGLAGES:
                raise HTTPException(400, t("Réglage inconnu : {0}", cle))
            try:
                propre = REGLAGES[cle](valeur)
            except ValueError as e:
                raise HTTPException(400, f"{cle} : {e}")
            section, nom = cle.split(".")
            c.data.setdefault(section, {})[nom] = propre
        c.sauver()
        S["cfg"] = c
        return {"enregistre": sorted(corps)}

    @app.post("/api/reglages/cle", dependencies=[Depends(protection_csrf)])
    async def api_cle(request: Request):
        corps = await request.json()
        cle = str(corps.get("cle", ""))
        if len(cle) > 300 or any(ch.isspace() for ch in cle.strip()):
            raise HTTPException(400, t("Clé invalide."))
        coffre.enregistrer_cle_anthropic(cle)
        return {"cle_api": coffre.cle_enregistree()}

    @app.post("/api/reglages/cookies", dependencies=[Depends(protection_csrf)])
    async def api_cookies(request: Request):
        octets = b""
        async for morceau in request.stream():
            octets += morceau
            if len(octets) > coffre.MAX_COOKIES:
                raise HTTPException(413, t("Fichier trop gros pour un fichier de cookies."))
        try:
            f = coffre.enregistrer_cookies(octets)
        except ValueError as e:
            raise HTTPException(400, str(e))
        c = Config.charger(C().cerveau)
        c.data["video"]["cookies_fichier"] = f.as_posix()
        c.sauver()
        S["cfg"] = c
        return {"cookies": True}

    @app.post("/api/moteur/tester", dependencies=[Depends(protection_csrf)])
    async def api_tester(request: Request):
        corps = await request.json() if request.headers.get("content-type", "").startswith("application/json") else {}
        c = Config.charger(C().cerveau)
        nom = corps.get("nom") or c["moteur"]["nom"]
        if nom not in MOTEURS:
            raise HTTPException(400, t("Moteur inconnu."))

        def essayer():
            try:
                return {"ok": True, "detail": creer_moteur(nom, c).essai()}
            except Exception as e:
                return {"ok": False, "detail": str(e)[:600]}

        return await asyncio.to_thread(essayer)

    # ---------- Ollama sans terminal : état, page officielle d'installation, téléchargement du modèle des réglages
    @app.get("/api/ollama/etat")
    async def api_ollama_etat():
        from . import ollama_guide
        return await asyncio.to_thread(ollama_guide.etat, Config.charger(C().cerveau))

    @app.post("/api/ollama/telecharger", dependencies=[Depends(protection_csrf)])
    async def api_ollama_telecharger():
        from . import ollama_guide
        try:
            return await asyncio.to_thread(ollama_guide.telecharger, Config.charger(C().cerveau))
        except RuntimeError:
            raise HTTPException(409, t("Ollama ne répond pas : installe-le ou lance-le d'abord."))

    # ---------- lobes : autres cerveaux reliés sans être déplacés
    def _lobe(ident: str) -> dict:
        try:
            lobe = lobes.trouver(C(), ident)
        except ValueError:
            lobe = None
        if not lobe:
            raise HTTPException(404, t("Cerveau relié introuvable"))
        return lobe

    @app.get("/api/lobes")
    def api_lobes():
        c = C()
        sortie = []
        for l in lobes.lister(c):
            s = lobes.statistiques(c, l)
            en_cours = indexeur.en_cours if indexeur.en_cours.get("id") == l["id"] else None
            sortie.append({**l, **s, "present": Path(l["chemin"]).is_dir(), "indexation": en_cours,
                           "images": {**lecture_images.avancement(c, l),
                                      "en_cours": indexeur.lecture if indexeur.lecture.get("id") == l["id"] else None},
                           "nouveaux": lobes.non_vus_par_chemin(c, l).get("", 0)})
        return {"lobes": sortie}

    @app.post("/api/lobes", dependencies=[Depends(protection_csrf)])
    async def api_lobes_ajouter(request: Request):
        corps = await request.json()
        try:
            lobe = lobes.ajouter(C(), corps.get("chemin", ""), corps.get("nom", ""))
        except ValueError as e:
            raise HTTPException(400, str(e))
        indexeur.demander(lobe["id"])
        return lobe

    # ---------- dictée : parler au lieu d'écrire (TASK-137). Sur cet ordinateur seulement, jamais relayée aux appareils
    dictee_libre = asyncio.Semaphore(1)

    @app.get("/api/dictee")
    async def api_dictee_etat():
        conf = C()["transcription"]
        nom = conf.get("modele_whisper", "small")
        return {"pret": await asyncio.to_thread(transcription.modele_present, conf), "modele": nom,
                "taille_mo": transcription.TAILLES_MO.get(nom)}

    @app.post("/api/dictee/preparer", dependencies=[Depends(protection_csrf)])
    async def api_dictee_preparer():
        try:
            await asyncio.to_thread(transcription.preparer, C()["transcription"])
        except Exception as e:
            raise HTTPException(502, t("Le modèle de voix n’a pas pu être préparé : {0}", str(e)[:200]))
        return {"pret": True}

    @app.post("/api/dictee", dependencies=[Depends(protection_csrf)])
    async def api_dictee(request: Request):
        c = C()
        attente = c.interne / "televersements"
        attente.mkdir(parents=True, exist_ok=True)
        tmp = _fichier_temporaire(attente, ".webm")
        try:
            taille = 0
            with open(tmp, "wb") as fh:
                async for morceau in request.stream():
                    taille += len(morceau)
                    if taille > MAX_DICTEE:
                        raise HTTPException(413, t("Enregistrement trop long."))
                    fh.write(morceau)
            if taille == 0:
                raise HTTPException(400, t("Fichier vide."))
            async with dictee_libre:
                dit = await asyncio.to_thread(transcription.dicter, tmp, c["transcription"], langue_mod.active())
        except transcription.Muet:
            return {"texte": "", "recherche": ""}
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(502, t("Je n’ai pas pu écrire ce que tu as dit : {0}", " ".join(str(e).split())[:200]))
        finally:
            tmp.unlink(missing_ok=True)  # la voix ne reste jamais sur le disque
        return {"texte": dit, "recherche": transcription.en_recherche(dit)}

    @app.post("/api/lobes/{ident}/deposer", dependencies=[Depends(protection_csrf)])
    async def api_lobe_deposer(ident: str, request: Request, nom: str = Query(..., max_length=255),
                               vocal: bool = Query(False)):
        lobe = _lobe(ident)
        try:
            propre = passerelle.verifier_nom(nom)
            passerelle._dossier_depot(C(), lobe)  # autorisé et choisi, avant de recevoir quoi que ce soit
        except PermissionError as e:
            raise HTTPException(403, str(e))
        except ValueError as e:
            raise HTTPException(400, str(e))
        attente = C().interne / "televersements"
        attente.mkdir(parents=True, exist_ok=True)
        tmp = _fichier_temporaire(attente, Path(propre).suffix)
        try:
            taille = 0
            with open(tmp, "wb") as fh:
                async for morceau in request.stream():
                    taille += len(morceau)
                    if taille > passerelle.MAX_DEPOT:
                        raise HTTPException(413, t("Fichier trop gros (2 Go au plus)."))
                    fh.write(morceau)
            if taille == 0:
                raise HTTPException(400, t("Fichier vide."))
            r = await asyncio.to_thread(passerelle.deposer_fichier, C(), lobe, propre, tmp, vocal)
        finally:
            tmp.unlink(missing_ok=True)
            tmp.with_suffix(".m4a").unlink(missing_ok=True)
        indexeur.demander(ident)
        return r

    @app.post("/api/lobes/{ident}/{action}", dependencies=[Depends(protection_csrf)])
    async def api_lobe_action(ident: str, action: str, request: Request):
        lobe = _lobe(ident)
        corps = {}
        if request.headers.get("content-type", "").startswith("application/json"):
            corps = await request.json()
        if action == "reindexer":
            indexeur.demander(ident)
            return {"demande": True}
        if action == "retirer":
            if indexeur.en_cours.get("id") == ident:
                raise HTTPException(409, t("Indexation en cours : réessaie dans un instant."))
            return {"retire": lobes.retirer(C(), ident)}
        if action == "reglage":
            champs = {k: v for k, v in corps.items()
                      if k in ("ia_peut_lire", "nom", "couleur", "depot", "travail", "depot_autorise", "agent_defaut", "phrases")}
            try:
                return lobes.modifier(C(), ident, **champs)
            except ValueError as e:
                raise HTTPException(400, str(e))
        if action == "deposer_texte":
            try:
                r = passerelle.deposer_texte(C(), lobe, str(corps.get("texte", "")), str(corps.get("titre", ""))[:80])
            except PermissionError as e:
                raise HTTPException(403, str(e))
            except ValueError as e:
                raise HTTPException(400, str(e))
            indexeur.demander(ident)
            return r
        if action == "agent":
            agents = {a["id"]: a for a in passerelle.lister_agents()}
            agent = agents.get(str(corps.get("agent") or lobe.get("agent_defaut") or "claude"))
            if not agent:
                raise HTTPException(404, t("Agent inconnu (Réglages › Agents IA)."))
            rel = corps.get("dossier")
            rel = lobe.get("travail", "") if rel is None else str(rel)
            dossier = lobes.dossier_valide(C(), lobe, rel)
            if dossier is None:
                raise HTTPException(404, t("Dossier introuvable dans ce cerveau."))
            if corps.get("memoriser"):
                lobes.modifier(C(), ident, travail=rel or "(racine)", agent_defaut=agent["id"])
            try:
                return passerelle.lancer_agent(agent, dossier, str(corps.get("consigne", ""))[:4000])
            except FileNotFoundError as e:
                raise HTTPException(404, str(e))
        if action == "vu":
            return {"marques": lobes.marquer_vu(C(), lobe, corps.get("dossier") or None)}
        if action == "montrer_dossier":
            d = lobes.dossier_valide(C(), lobe, str(corps.get("chemin", "")))
            if not d:
                raise HTTPException(404, t("Dossier introuvable"))
            ouvrir_document(d)  # un dossier s'ouvre dans l'explorateur
            return {"ok": True, "chemin_complet": str(d)}
        if action in ("montrer", "ouvrir"):
            f = lobes.fichier_valide(C(), lobe, str(corps.get("chemin", "")))
            if not f:
                raise HTTPException(404, t("Document introuvable"))
            if action == "montrer":
                montrer_dans_explorateur(f)
            else:
                if f.suffix.lower() not in lobes.EXT_OUVRABLES:
                    raise HTTPException(403, t("Ce type de fichier ne s'ouvre pas d'ici (seulement des documents)."))
                ouvrir_document(f)
            return {"ok": True}
        raise HTTPException(404, t("Action inconnue"))

    @app.get("/api/lobes/{ident}/graphe")
    def api_lobe_graphe(ident: str, n: int = Query(2500, ge=10, le=10000)):
        return lobes.graphe_lobe(C(), _lobe(ident), n)

    @app.get("/api/lobes/{ident}/emplacements")
    def api_lobe_emplacements(ident: str):
        lobe = _lobe(ident)
        return {**passerelle.emplacements(C(), lobe), "derniers": passerelle.derniers_depots(C(), lobe),
                "agents": passerelle.lister_agents()}

    # ---------- « Nouveau » : cerveau ou projet de code depuis les modèles de l'usager; réflexes
    @app.get("/api/modeles")
    def api_modeles():
        return {"modeles": modeles.detecter(), "parent": str(modeles.documents()), "ajoutes": modeles.dossiers_ajoutes()}

    @app.post("/api/modeles/{action}", dependencies=[Depends(protection_csrf)])
    async def api_modeles_action(action: str, request: Request):
        corps = await request.json()
        try:
            if action == "ajouter":
                return {"ajoutes": modeles.ajouter_dossier(str(corps.get("chemin", "")))}
            if action == "retirer":
                return {"ajoutes": modeles.retirer_dossier(str(corps.get("chemin", "")))}
        except ValueError as e:
            raise HTTPException(400, str(e))
        raise HTTPException(404, t("Action inconnue"))

    @app.post("/api/nouveau", dependencies=[Depends(protection_csrf)])
    async def api_nouveau(request: Request):
        corps = await request.json()
        modele = next((m for m in modeles.detecter() if m["id"] == corps.get("modele")), None)
        if not modele:
            raise HTTPException(404, t("Modèle introuvable."))
        ch = corps.get("champs") or {}
        reponses = {str(k): str(v)[:2000] for k, v in (corps.get("reponses") or {}).items()}
        parent = str(corps.get("parent") or modeles.documents())
        try:
            if modele["genre"] == "cerveau":
                dossiers = ch.get("dossiers")
                r = await asyncio.to_thread(modeles.creer_cerveau, modele, parent, str(ch.get("nom", "")),
                                            str(ch.get("sujet", "")), str(ch.get("type", "4")), str(ch.get("objectif", "")),
                                            [str(x) for x in dossiers] if isinstance(dossiers, list) else None, reponses)
            elif modele["genre"] == "code":
                r = await asyncio.to_thread(modeles.creer_projet_code, modele, parent, str(ch.get("nom", "")),
                                            str(ch.get("but", "")), str(ch.get("visibilite", "prive")),
                                            str(ch.get("org", "Sd-tech-Sol")), bool(ch.get("audit", True)),
                                            str(ch.get("rigueur", "leger")), reponses)
                _suivre_projet(Path(parent))
            else:
                r = await asyncio.to_thread(modeles.creer_generique, modele, parent, str(ch.get("nom", "")))
        except ValueError as e:
            raise HTTPException(400, str(e))
        except OSError as e:
            raise HTTPException(400, t("Création impossible : {0}", e.strerror or e))
        if corps.get("relier", True) and S["cfg"] is not None:
            try:
                lobe = lobes.ajouter(C(), r["chemin"], r["nom"].replace("_", " ").replace("-", " "))
                lobes.indexer(C(), lobe)  # petit dossier neuf : lecture immédiate
                reglage = {"travail": "(racine)"}
                if r.get("depot"):
                    reglage.update(depot=r["depot"], depot_autorise=bool(corps.get("autoriser_depot", True)))
                lobes.modifier(C(), lobe["id"], **reglage)
                r["lobe"] = lobe["id"]
            except ValueError as e:
                r["lobe_erreur"] = str(e)
        return r

    @app.get("/api/reflexes")
    def api_reflexes():
        return {"reflexes": reflexes.lister()}

    @app.post("/api/reflexes", dependencies=[Depends(protection_csrf)])
    async def api_reflexes_ecrire(request: Request):
        corps = await request.json()
        try:
            if corps.get("importer"):
                liste, n = reflexes.importer_depuis_modeles(modeles.detecter())
                return {"reflexes": liste, "importes": n}
            return {"reflexes": reflexes.enregistrer(corps.get("reflexes"))}
        except ValueError as e:
            raise HTTPException(400, str(e))

    @app.get("/api/agents")
    def api_agents():
        return {"agents": passerelle.lister_agents(), "installes": {a["id"]: bool(shutil.which(a["commande"]))
                for a in passerelle.lister_agents() if a["genre"] == "terminal"}}

    @app.post("/api/agents", dependencies=[Depends(protection_csrf)])
    async def api_agents_ecrire(request: Request):
        corps = await request.json()
        try:
            return {"agents": passerelle.enregistrer_agents(corps.get("agents"))}
        except ValueError as e:
            raise HTTPException(400, str(e))

    @app.get("/api/lobes/{ident}/changements")
    def api_lobe_changements(ident: str, dossier: str | None = Query(None, max_length=1000),
                             non_vus: bool = Query(False), n: int = Query(200, ge=1, le=1000)):
        lobe = _lobe(ident)
        return {"changements": lobes.changements(C(), lobe, dossier, non_vus, n),
                "chemin_complet": str(Path(lobe["chemin"]) / dossier) if dossier else lobe["chemin"]}

    @app.get("/api/lobes/{ident}/documents")
    def api_lobe_documents(ident: str, dossier: str | None = Query(None, max_length=1000),
                           n: int = Query(60, ge=1, le=300)):
        return {"documents": lobes.documents(C(), _lobe(ident), dossier, n)}

    @app.get("/api/lobes/{ident}/document")
    def api_lobe_document(ident: str, chemin: str = Query(..., max_length=1000)):
        d = lobes.document(C(), _lobe(ident), chemin)
        if not d:
            raise HTTPException(404, t("Document introuvable"))
        return d

    # ---------- boîte à outils IA (TASK-016) : rien n'est installé ni exécuté, l'usager adopte
    @app.get("/api/boite")
    def api_boite():
        c = C()
        return {"elements": boite.lister(c), "libelles": {k: t(v) for k, v in boite.LIBELLES.items()},
                "racine": boite.RACINE, "dossier": str(c.cerveau / boite.RACINE)}

    @app.get("/api/boite/element")
    def api_boite_element(chemin: str = Query(..., max_length=500)):
        f = boite.element_valide(C(), chemin)
        if not f:
            raise HTTPException(404, t("Élément introuvable"))
        entete, _ = lire_entete(f)
        return {"chemin": chemin, "entete": entete, "contenu": boite.contenu(f)}

    @app.post("/api/boite/{action}", dependencies=[Depends(protection_csrf)])
    async def api_boite_action(action: str, request: Request):
        corps = await request.json()
        c = C()
        f = boite.element_valide(c, str(corps.get("chemin", ""))[:500])
        if not f:
            raise HTTPException(404, t("Élément introuvable"))
        idx = Index(c.interne / "index.sqlite")
        if action == "adopter":
            try:
                fait = boite.adopter(c, f, confirmer_alerte=corps.get("confirmer") is True)
            except PermissionError as e:
                raise HTTPException(409, str(e))
            if fait["remplace"]:
                idx.reconstruire(c.cerveau)  # l'ancienne version a quitté la boîte
            else:
                idx.ajouter(c.cerveau, f)
            return fait
        if action == "retirer":
            boite.retirer_adoption(c, f)
            idx.ajouter(c.cerveau, f)
            return {"etat": "a_essayer"}
        if action == "source":
            try:
                r = boite_source.source_complete(c, f)
            except PermissionError as e:
                raise HTTPException(409, str(e))
            except ValueError as e:
                raise HTTPException(422, str(e))
            if not r.get("deja"):
                idx.reconstruire(c.cerveau)
            return r
        if action == "reverifie":
            boite.reverifie(c, f)
            return {"verifie": True}
        if action == "montrer":
            try:
                montrer_dans_explorateur(f)
            except OSError as e:
                raise HTTPException(500, t("Impossible d'ouvrir le dossier : {0}", e))
            return {"dossier": f.parent.name}
        raise HTTPException(404, t("Action inconnue"))

    # ---------- partage avec les IA (TASK-108) : seulement sur cet ordinateur, jamais relayé aux appareils
    @app.get("/api/partage_ia")
    def api_partage_ia():
        c = C()
        return {"marque": partage_ia.marque(c), "choix": partage_ia.lire(c), **partage_ia.choix_possibles(c),
                "claude_desktop": partage_ia.etat_claude_desktop(c), "claude_code": partage_ia.commande_claude_code(c)}

    @app.post("/api/partage_ia", dependencies=[Depends(protection_csrf)])
    def api_partage_ia_regler(corps: dict = Body(...)):
        c = C()
        cats, ecr, lb, mod, vu = (corps.get(x) for x in ("categories", "ecriture", "lobes", "modifier", "marque"))
        if (cats is not None and not isinstance(cats, list)) or (ecr is not None and not isinstance(ecr, list)) \
                or (lb is not None and not isinstance(lb, dict)) or (mod is not None and not isinstance(mod, bool)) \
                or (vu is not None and not isinstance(vu, str)):
            raise HTTPException(400, t("Choix invalide."))
        try:
            choix = partage_ia.regler(c, categories=cats, ecriture=ecr, lobes_partages=lb, modifier=mod, vu=vu)
            return {"choix": choix, "marque": partage_ia.marque(c)}
        except partage_ia.Depasse as e:
            raise HTTPException(409, str(e))
        except partage_ia.Refus as e:
            raise HTTPException(400, str(e))

    @app.post("/api/partage_ia/claude_desktop/{action}", dependencies=[Depends(protection_csrf)])
    def api_partage_ia_claude(action: str):
        if action not in ("brancher", "retirer"):
            raise HTTPException(404, t("Action inconnue"))
        try:
            return partage_ia.brancher_claude_desktop(C(), retirer=action == "retirer")
        except partage_ia.Refus as e:
            raise HTTPException(409, str(e))

    @app.get("/api/boite/skill/etat")
    def api_skill_etat():
        c = C()
        return {"destinations": skill_global.etat(c), "contenu": skill_global.contenu(c), "nom": skill_global.NOM}

    @app.post("/api/boite/skill/{action}", dependencies=[Depends(protection_csrf)])
    def api_skill_action(action: str):
        c = C()
        if action == "installer":
            return {"destinations": skill_global.installer(c)}
        if action == "retirer":
            return {"destinations": skill_global.retirer(c)}
        raise HTTPException(404, t("Action inconnue"))

    @app.get("/api/boite/menage/propositions")
    def api_menage():
        return boite.menage(C())

    @app.post("/api/boite/menage/fusionner", dependencies=[Depends(protection_csrf)])
    async def api_menage_fusionner(request: Request):
        corps = await request.json()
        c = C()
        try:
            r = boite.fusionner(c, str(corps.get("genre", "")), str(corps.get("source", "")), str(corps.get("cible", "")))
        except ValueError as e:
            raise HTTPException(422, str(e))
        Index(c.interne / "index.sqlite").reconstruire(c.cerveau)
        return r

    # ---------- doublons déjà présents dans le cerveau
    @app.get("/api/doublons")
    def api_doublons():
        return {"paires": doublons.scanner(C())}

    @app.post("/api/doublons/{action}", dependencies=[Depends(protection_csrf)])
    async def api_doublons_action(action: str, request: Request):
        corps = await request.json()
        c = C()
        if action == "ignorer":
            a, b = graphe.fiche_valide(c.cerveau, str(corps.get("a", ""))), graphe.fiche_valide(c.cerveau, str(corps.get("b", "")))
            if not a or not b:
                raise HTTPException(404, t("Fiche introuvable"))
            doublons.ignorer(c, corps["a"], corps["b"])
            return {"ignore": True}
        if action == "archiver":
            vieille = graphe.fiche_valide(c.cerveau, str(corps.get("archiver", "")))
            garder = graphe.fiche_valide(c.cerveau, str(corps.get("garder", "")))
            if not vieille or not garder or vieille == garder:
                raise HTTPException(404, t("Fiche introuvable"))
            dest = doublons.archiver(c, vieille, garder, Index(c.interne / "index.sqlite"), t("Archivée à ta demande (doublon)."))
            structure.regenerer_index(c.cerveau, c.categories)
            return {"archivee": dest.relative_to(c.cerveau).as_posix()}
        raise HTTPException(404, t("Action inconnue"))

    @app.get("/api/ordi")
    async def api_ordi():
        dossier = S["cfg"].cerveau if S["cfg"] else None
        return await asyncio.to_thread(diagnostic.analyser, dossier)

    reseau_local.brancher(app, lambda: S["cfg"], protection_csrf)  # Appareils reliés (TASK-030), désactivé par défaut
    porte_ia.installer(app, lambda: S["cfg"], protection_csrf)  # Mes IA à distance (TASK-145), fermé par défaut
    app.mount("/web", StaticFiles(directory=WEB), name="web")
    return app


_SERVEURS: list = []  # serveurs uvicorn en marche : fermés proprement avant une mise à jour


def enregistrer_serveur(serveur) -> None:
    _SERVEURS.append(serveur)


def en_marche() -> bool:
    return any(not srv.should_exit for srv in _SERVEURS)


def fermer_programme(delai: float = 1.5, secours: float = 10.0) -> None:
    """Windows remplace le programme seulement une fois fermé : arrêt normal du serveur (requêtes en cours finies),
    puis sortie forcée en dernier recours (fenêtre de l'appli encore ouverte, fil bloqué)."""
    import threading

    def arreter():
        for srv in list(_SERVEURS):
            srv.should_exit = True
        fin = threading.Timer(secours, lambda: os._exit(0))
        fin.daemon = True  # le programme finit avant : rien à forcer, et ses propres ménages de fin se font
        fin.start()

    threading.Timer(delai, arreter).start()


def reserver_socket(hote: str, port: int, essais: int = 10):
    """Réserve le port demandé (ou le suivant libre) et GARDE le socket pour le serveur : aucune course entre la
    vérification et l'ouverture. Famille IPv6 pour « ::1 »; port réutilisable juste après un redémarrage."""
    import socket

    famille = socket.AF_INET6 if ":" in hote else socket.AF_INET
    adresse = "127.0.0.1" if hote == "localhost" else hote
    for p in range(port, port + essais):
        s = socket.socket(famille, socket.SOCK_STREAM)
        try:
            if os.name == "nt":
                s.setsockopt(socket.SOL_SOCKET, getattr(socket, "SO_EXCLUSIVEADDRUSE", socket.SO_REUSEADDR), 1)
            else:
                s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)  # sockets TIME_WAIT d'avant le redémarrage
            s.bind((adresse, p))
            s.listen(128)
            s.set_inheritable(True)
            return s, p
        except OSError:
            s.close()
    raise RuntimeError(t("Aucun port libre entre {0} et {1}.", port, port + essais - 1))


def _fichier_temporaire(dossier: Path, suffixe: str) -> Path:
    """Fichier temporaire vide, descripteur refermé : sous Windows un descripteur resté ouvert bloque le déplacement."""
    fd, chemin = tempfile.mkstemp(dir=dossier, suffix=suffixe)
    os.close(fd)
    return Path(chemin)


HOTES_LOCAUX = ("127.0.0.1", "localhost")  # « ::1 » : le filtre d'hôte ne reconnaît pas « [::1] », donc refusé


def lancer(cfg: Config | None, hote: str = "127.0.0.1", port: int = 8765, navigateur: bool = True) -> None:
    if hote not in HOTES_LOCAUX:
        # L'API locale n'a pas d'authentification : jamais exposée au réseau. Les autres appareils passent par
        # le mode « Appareils reliés » (jumelage, jeton, HTTPS) : Réglages › Appareils.
        raise SystemExit(t("Refusé : le cerveau n'écoute que ton ordinateur (127.0.0.1). Pour tes autres appareils, active "
                           "Réglages › Appareils (jumelage sécurisé)."))
    import threading
    import webbrowser

    import uvicorn

    sock, reel = reserver_socket(hote, port)
    if reel != port:
        print(t("Le port {0} est occupé : le cerveau prend le port {1}.", port, reel))
    if cfg is not None and port == int(cfg.data.get("visuel", {}).get("port", 8765)):
        from . import demarrage

        demarrage.noter(port, reel)  # l'icône du Bureau retrouve ce lancement au lieu d'en ouvrir un deuxième
    port = reel
    url = f"http://{'127.0.0.1' if hote == 'localhost' else ('[::1]' if hote == '::1' else hote)}:{port}/"
    print(t("Cerveau ouvert sur {0}  (Ctrl+C pour fermer)", url))
    if cfg is None:
        print(t("Aucun cerveau encore : l'assistant de premier lancement s'ouvre dans le navigateur."))
    if navigateur:
        threading.Timer(1.2, lambda: webbrowser.open(url)).start()
    serveur = uvicorn.Server(uvicorn.Config(creer_app(cfg), log_level="warning"))
    if cfg is not None:  # fiches lues d'avance : la première ouverture n'attend pas (TASK-130)
        threading.Thread(target=graphe.preparer, args=(cfg,), daemon=True, name="graphe-preparation").start()
    enregistrer_serveur(serveur)
    serveur.run(sockets=[sock])
