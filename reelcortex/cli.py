"""Ligne de commande : s2b <commande>."""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

from . import __version__, outils_perso, structure
from .config import Config, cerveau_par_defaut, memoriser_cerveau
from .fiches import lire_entete
from .langue import t
from .liens import liens_dans_chemin, liens_dans_texte, normaliser
from .documents import EXTENSIONS_DOCUMENT
from .telechargement import EXTENSIONS_VIDEO


def _cerveau(args) -> Config:
    chemin = Path(args.cerveau).expanduser() if args.cerveau else cerveau_par_defaut()
    if not chemin or not (chemin / ".s2b").exists():
        sys.exit(t("Aucun cerveau trouvé. Crée-le d'abord avec :  s2b init"))
    return Config.charger(chemin)


def cmd_init(args) -> None:
    chemin = Path(args.chemin or args.cerveau or (Path.home() / "Documents" / t("Cerveau_Videos"))).expanduser().resolve()
    cfg = Config.charger(chemin)
    if args.moteur:
        cfg.data["moteur"]["nom"] = args.moteur
    if not cfg.fichier.exists() or args.moteur:
        cfg.sauver()
    structure.initialiser(chemin, cfg.categories)
    from . import evolution

    evolution.assurer(cfg)
    memoriser_cerveau(chemin)
    print(t("Cerveau prêt : {0}", chemin))
    print(t("Réglages     : {0}", cfg.fichier))
    print(t("Ensuite : colle des liens dans 00_BOITE_DEPOT\\01_LIENS_A_TRAITER.md, puis lance  s2b traiter"))


def cmd_traiter(args) -> None:
    from .pipeline import traiter_file

    cfg = _cerveau(args)
    if args.moteur:
        cfg.data["moteur"]["nom"] = args.moteur
    traiter_file(cfg, limite=args.limite, reessayer=args.reessayer)


def cmd_ajouter(args) -> None:
    from .etat import Etat

    cfg = _cerveau(args)
    etat = Etat(cfg.interne / "etat.sqlite")
    n = 0
    for el in args.elements:
        p = Path(el)
        ext = p.suffix.lower()
        if p.is_file() and ext in outils_perso.EXT_OUTIL and (getattr(args, "outil", False) or ext in outils_perso.EXT_TOUJOURS
                                                             or (ext == ".zip" and outils_perso.zip_est_skill(p))):
            # prompt ou skill à toi (TASK-087) : une copie va dans la boîte de dépôt, l'original reste où il est
            depot = cfg.cerveau / outils_perso.DEPOT
            depot.mkdir(parents=True, exist_ok=True)
            cible, k = depot / p.name, 1
            while cible.exists():
                cible, k = depot / f"{p.stem}-{k}{p.suffix}", k + 1
            shutil.copy2(p, cible)
            n += etat.ajouter(str(cible.resolve()), "ajout manuel")
        elif p.exists() and p.is_file() and (p.suffix.lower() in EXTENSIONS_VIDEO or p.suffix.lower() in EXTENSIONS_DOCUMENT):
            n += etat.ajouter(str(p.resolve()), "ajout manuel")
        elif el.startswith("http"):
            liens = liens_dans_texte(el) or [normaliser(el)]
            for u in liens:
                n += etat.ajouter(u, "ajout manuel")
        else:
            print(t("Ignoré (ni lien, ni vidéo, ni document, ni prompt ou skill) : {0}", el))
    print(t("{0} élément(s) ajouté(s). Lance  s2b traiter", n))


def cmd_importer(args) -> None:
    from .etat import Etat

    cfg = _cerveau(args)
    etat = Etat(cfg.interne / "etat.sqlite")
    source = Path(args.export).expanduser()
    if not source.exists():
        sys.exit(t("Introuvable : {0}", source))
    liens = liens_dans_chemin(source)
    nouveaux = sum(etat.ajouter(u, f"import {source.name}") for u in liens)
    print(t("{0} lien(s) de vidéos trouvés, dont {1} nouveaux ajoutés à la file.", len(liens), nouveaux))
    if liens and not args.silencieux:
        par_site: dict[str, int] = {}
        for u in liens:
            site = u.split("/")[2].removeprefix("www.")
            par_site[site] = par_site.get(site, 0) + 1
        for site, k in sorted(par_site.items(), key=lambda x: -x[1]):
            print(f"  {site} : {k}")
    if nouveaux:
        print(t("Lance  s2b traiter  (ou  s2b traiter --limite 5  pour essayer sur quelques-unes d'abord)."))


def cmd_chercher(args) -> None:
    from .recherche import Index

    cfg = _cerveau(args)
    idx = Index(cfg.interne / "index.sqlite")
    res = idx.chercher(" ".join(args.requete), n=args.nombre)
    if not res:
        print(t("Aucune fiche trouvée."))
        return
    for i, r in enumerate(res, 1):
        f = cfg.cerveau / r["chemin"]
        e, _ = lire_entete(f) if f.exists() else ({}, "")
        print(f"{i}. {e.get('titre', r['chemin'])}  [{r['categorie']}]")
        print(f"   {f}")
        if r["resume"]:
            print(f"   {r['resume']}")
    if args.ouvrir:
        _ouvrir(cfg.cerveau / res[0]["chemin"])


def _ouvrir(f: Path) -> None:
    from .systeme import ouvrir_document

    ouvrir_document(f)


def cmd_etat(args) -> None:
    from .etat import Etat

    cfg = _cerveau(args)
    etat = Etat(cfg.interne / "etat.sqlite")
    c = etat.compte()
    taille = depot = 0
    for f in cfg.cerveau.rglob("*"):
        if f.is_file() and ".s2b" not in f.parts:
            if structure.BOITE in f.parts:
                depot += f.stat().st_size
            else:
                taille += f.stat().st_size
    print(t("Cerveau : {0}", cfg.cerveau))
    print(t("Moteur  : {0}", cfg['moteur']['nom']))
    print(t("Fiches faites : {0}   En attente : {1}   Échecs : {2}", c.get('fait', 0), c.get('a_faire', 0), c.get('echec', 0)))
    print(t("Place des fiches : {0:.1f} Mo   (boîte de dépôt : {1:.1f} Mo)", taille / 1_048_576, depot / 1_048_576))
    for e in etat.echecs()[:10]:
        print(f"  ✗ {e['source']}\n    {str(e['erreur'])[:200]}")


def cmd_reindexer(args) -> None:
    from .recherche import Index

    cfg = _cerveau(args)
    n = Index(cfg.interne / "index.sqlite").reconstruire(cfg.cerveau)
    structure.regenerer_index(cfg.cerveau, cfg.categories)
    print(t("{0} fiche(s) réindexée(s).", n))


def cmd_verifier(args) -> None:
    from .moteurs import creer
    from .telechargement import ffmpeg_exe

    def ligne(ok: bool, nom: str, detail: str = "") -> None:
        print(f"  [{'OK' if ok else '!!'}] {nom}" + (f" — {detail}" if detail else ""))

    print(f"ReelCortex {__version__} — Python {sys.version.split()[0]}")
    try:
        ligne(True, "ffmpeg", ffmpeg_exe())
    except Exception as e:
        ligne(False, "ffmpeg", str(e))
    for mod, nom in (("yt_dlp", "yt-dlp"), ("faster_whisper", "faster-whisper"), ("PIL", "Pillow")):
        try:
            m = __import__(mod)
            ligne(True, nom, getattr(m, "__version__", "") or getattr(getattr(m, "version", None), "__version__", ""))
        except ImportError:
            ligne(False, nom, f"pip install {nom}")
    chemin = Path(args.cerveau).expanduser() if args.cerveau else cerveau_par_defaut()
    if chemin and (chemin / ".s2b").exists():
        cfg = Config.charger(chemin)
        ligne(True, t("cerveau"), str(chemin))
        try:
            detail = creer(cfg["moteur"]["nom"], cfg).verifier()
            ligne(True, t("moteur {0}", cfg['moteur']['nom']), str(detail))
        except Exception as e:
            ligne(False, t("moteur {0}", cfg['moteur']['nom']), str(e))
    else:
        ligne(False, t("cerveau"), t("pas encore créé : s2b init"))


def cmd_ouvrir(args) -> None:
    chemin = Path(args.cerveau).expanduser() if args.cerveau else cerveau_par_defaut()
    cfg = Config.charger(chemin) if chemin and (chemin / ".s2b").exists() else None  # None = assistant
    try:
        from .serveur import lancer
    except ImportError:
        sys.exit(t("Il manque des composants du cerveau visuel. Lance :  pip install -e .  (ou double-clique INSTALLER.cmd)"))
    port = args.port or int((cfg.data if cfg else {}).get("visuel", {}).get("port", 8765))
    lancer(cfg, hote=args.hote, port=port, navigateur=not args.pas_de_navigateur)


# Alias anglais des actions de « s2b mutations »
ACTIONS_EN = {"list": "lister", "approve": "approuver", "reject": "refuser", "undo": "annuler"}


def cmd_mutations(args) -> None:
    from . import immunitaire, mutations

    args.action = ACTIONS_EN.get(args.action, args.action)
    cfg = _cerveau(args)
    if args.action == "annuler":
        p = mutations.annuler_derniere(cfg)
        print(t("Annulée : {0}", p['titre']) if p else t("Aucune amélioration visuelle à annuler."))
        return
    if args.action in ("approuver", "refuser"):
        if not args.id:
            sys.exit(t("Indique l'identifiant de l'amélioration (voir s2b mutations)."))
        try:
            p = mutations.decider(cfg, args.id, approuver=args.action == "approuver")
        except (KeyError, ValueError) as e:
            sys.exit(str(e))
        print(f"{p['titre']} : {p['statut']}")
        if p["statut"] == "approuvee":
            print(t("Consigne prête : {0}", cfg.interne / 'mutations' / p['id'] / 'MANDAT.md'))
            print(t("Pour le faire coder et tester dans une copie : s2b labo {0}", p['id']))
        return
    liste = mutations.lister(cfg)
    if not liste:
        print(t("Aucune amélioration pour l'instant."))
    for p in liste:
        print(t("[{0}] {1}\n    {2} — {3} — santé : {4}", p['statut'], p['id'], p['genre'], p['titre'], immunitaire.nom_verdict(p['sante']['verdict'])))


def cmd_labo(args) -> None:
    """Labo des mutations (TASK-033) : lancer (attend la fin), voir le rapport, intégrer, annuler, refuser."""
    from . import labo

    cfg = _cerveau(args)
    try:
        if args.action in ("rapport", "report") or args.rapport:
            labo.confirmer_installations(cfg)
            d = labo.dossier(cfg, args.id) / "RAPPORT_LABO.md"
            print(d.read_text(encoding="utf-8") if d.is_file() else t("Pas encore de rapport pour cette amélioration."))
        elif args.action in ("integrer", "integrate"):
            print(labo.integrer(cfg, args.id, empreinte=args.empreinte, confirmer=args.confirmer)["message"])
        elif args.action in ("annuler", "undo"):
            print(labo.annuler(cfg, args.id)["message"])
        elif args.action in ("refuser", "reject"):
            labo.refuser(cfg, args.id)
            print(t("Refusée : rien n'a été intégré."))
        else:
            print(t("Labo lancé : copie du programme, agent, contrôle, tests (plusieurs minutes)…"))
            labo.commande_agent(cfg, labo.dossier(cfg, args.id) / "code")
            labo.executer_labo(cfg, args.id)
            print((labo.dossier(cfg, args.id) / "RAPPORT_LABO.md").read_text(encoding="utf-8"))
    except labo.ErreurLabo as e:
        sys.exit(str(e))


def cmd_analyser_lien(args) -> None:
    from . import immunitaire

    rapports = [immunitaire.analyser(l) for l in args.liens]
    print(immunitaire.en_markdown(rapports))


def cmd_chemin_icone(args) -> None:
    """Chemin du logo installé avec le paquet : .ico (Windows) ou PNG 256 px (Linux).
    TASK-088 : l'icône du cortex porte un nom neuf (logo-cortex.ico) : Windows garde en cache l'image d'un raccourci
    par chemin de fichier, donc un raccourci refait vers l'ancien nom montrait encore la planète."""
    web = Path(__file__).parent / "web"
    print(web / ("logo-256.png" if args.png else "logo-cortex.ico"))


def cmd_version(args) -> None:
    from . import maj
    from .langue import t

    d = maj.etat(verifier=not args.hors_ligne)
    print(f"ReelCortex {d['version']}")
    print(t("Installation : {0}", d["mode"]))
    if args.hors_ligne:
        return
    if d["erreur"] and not d["derniere"]:
        print(t("Dernière version : inconnue ({0})", d["erreur"]))
    elif d["nouvelle"]:
        print(t("Nouvelle version disponible : {0} ({1}). Pour l'installer :  s2b maj", d["derniere"], d["url"]))
    else:
        print(t("À jour (dernière version publiée : {0}).", d["derniere"]))


def cmd_maj(args) -> None:
    """Met à jour reelcortex (si une nouvelle version existe), puis le téléchargeur yt-dlp."""
    from . import maj
    from .langue import t

    mode = maj.mode_installation()
    if not args.yt_dlp:
        d = maj.etat(verifier=True, forcer=True)
        if d["erreur"] and not d["derniere"]:
            print(t("Vérification de la version impossible : {0}", d["erreur"]))
        elif not d["nouvelle"]:
            print(t("ReelCortex est à jour (version {0}).", d["version"]))
        elif args.verifier:
            print(t("Nouvelle version disponible : {0} ({1}).", d["derniere"], d["url"]))
        elif not d["auto"]:
            print(t("Nouvelle version disponible : {0}.", d["derniere"]))
            print(d["instructions"])
        else:
            tag = maj.derniere_version().get("tag") or f"v{d['derniere']}"
            etapes = maj.etapes_maj(mode, tag)
            print(t("Mise à jour vers la version {0} : {1}", d["derniere"], d["commande"]))
            if sys.platform == "win32":
                # le s2b.exe en marche ne peut pas être remplacé : une fenêtre à part fait le travail après notre sortie
                maj.lancer_windows(etapes, None)
                print(t("La mise à jour continue dans une autre fenêtre (yt-dlp y est aussi mis à jour)."))
                return
            for etape in etapes:
                r = subprocess.run(etape, check=False)
                if r.returncode != 0:
                    sys.exit(t("La mise à jour a échoué (code {0}).", r.returncode))
            print(t("Mise à jour installée. Relance le cerveau pour utiliser la nouvelle version."))
    if args.verifier:
        return
    print(t("Mise à jour du téléchargeur (yt-dlp)…"))
    subprocess.run(maj.commande_ytdlp(mode), check=False)


def cmd_mcp(args) -> None:
    """Sert le connecteur MCP sur l'entrée et la sortie standard (lancé par l'application de l'IA, jamais à la main)."""
    from . import mcp_local
    chemin = Path(args.cerveau).expanduser() if args.cerveau else None
    mcp_local.servir(chemin)


def cmd_config(args) -> None:
    cfg = _cerveau(args)
    print(cfg.fichier)
    if args.ouvrir:
        _ouvrir(cfg.fichier)


def main(argv: list[str] | None = None) -> int:
    for flux in (sys.stdout, sys.stderr):
        try:
            flux.reconfigure(encoding="utf-8")  # accents corrects dans la console Windows
        except Exception:
            pass

    p = argparse.ArgumentParser(prog="s2b", description=t("Vidéos courtes -> fiches de connaissances."))
    p.add_argument("--cerveau", "--brain", help=t("dossier du cerveau (par défaut : le dernier créé avec s2b init)"))
    p.add_argument("--version", action="version", version=__version__)
    sp = p.add_subparsers(dest="commande", required=True)
    moteurs = ["claude-code", "codex", "anthropic", "ollama", "factice"]

    a = sp.add_parser("init", help=t("créer le cerveau et ses dossiers"))
    a.add_argument("chemin", nargs="?", help=t("dossier du cerveau (défaut : Documents/{0})", t("Cerveau_Videos")))
    a.add_argument("--moteur", "--engine", choices=moteurs)
    a.set_defaults(f=cmd_init)

    a = sp.add_parser("traiter", aliases=["process", "run"], help=t("traiter tout ce qui attend"))
    a.add_argument("--limite", "--limit", type=int, help=t("traiter au plus N vidéos"))
    a.add_argument("--reessayer", "--retry", action="store_true", help=t("réessayer aussi les échecs"))
    a.add_argument("--moteur", "--engine", choices=moteurs)
    a.set_defaults(f=cmd_traiter)

    a = sp.add_parser("ajouter", aliases=["add"], help=t("ajouter des liens, des vidéos, des documents, des prompts ou des skills"))
    a.add_argument("elements", nargs="+")
    a.add_argument("--outil", action="store_true",
                   help=t("les fichiers .md ou .txt donnés sont des prompts ou des skills à ranger dans la boîte à outils"))
    a.set_defaults(f=cmd_ajouter)

    a = sp.add_parser("importer", aliases=["import"], help=t("importer les liens d'un export Messenger/Facebook"))
    a.add_argument("export", help=t("zip, dossier ou fichier de l'export"))
    a.add_argument("--silencieux", "--quiet", action="store_true")
    a.set_defaults(f=cmd_importer)

    a = sp.add_parser("chercher", aliases=["search", "c"], help=t("chercher dans les fiches"))
    a.add_argument("requete", nargs="+")
    a.add_argument("-n", "--nombre", "--number", type=int, default=8)
    a.add_argument("-o", "--ouvrir", "--open", action="store_true", help=t("ouvrir le premier résultat"))
    a.set_defaults(f=cmd_chercher)

    for nom, alias, f, aide in (("etat", ["status"], cmd_etat, t("où en est le cerveau")),
                                ("reindexer", ["reindex"], cmd_reindexer, t("refaire l'index de recherche")),
                                ("verifier", ["check"], cmd_verifier, t("vérifier l'installation"))):
        sp.add_parser(nom, aliases=alias, help=aide).set_defaults(f=f)
    a = sp.add_parser("version", help=t("version installée et dernière version publiée"))
    a.add_argument("--hors-ligne", "--offline", action="store_true", help=t("ne pas regarder la dernière version en ligne"))
    a.set_defaults(f=cmd_version)
    a = sp.add_parser("chemin-icone", help=argparse.SUPPRESS)  # pour les scripts d'installation (raccourcis)
    a.add_argument("--png", action="store_true")
    a.set_defaults(f=cmd_chemin_icone)
    a = sp.add_parser("maj", aliases=["update"], help=t("mettre à jour ReelCortex et yt-dlp (le cerveau n'est pas touché)"))
    a.add_argument("--verifier", "--check", action="store_true", help=t("seulement regarder s'il y a une nouvelle version"))
    a.add_argument("--yt-dlp", action="store_true", help=t("seulement mettre à jour le téléchargeur yt-dlp"))
    a.set_defaults(f=cmd_maj)
    a = sp.add_parser("ouvrir", aliases=["open", "cerveau", "brain"], help=t("ouvrir le cerveau visuel dans le navigateur"))
    a.add_argument("--port", type=int, help=t("port local (défaut : 8765)"))
    a.add_argument("--hote", "--host", default="127.0.0.1", help=t("127.0.0.1 = ton ordinateur seulement (défaut)"))  # autre valeur refusée : voir lancer()
    a.add_argument("--pas-de-navigateur", "--no-browser", action="store_true", help=t("ne pas ouvrir le navigateur"))
    a.set_defaults(f=cmd_ouvrir)

    a = sp.add_parser("mutations", help=t("idées d'évolution du cerveau : lister, approuver, refuser, annuler"))
    a.add_argument("action", nargs="?", choices=["lister", "approuver", "refuser", "annuler", *ACTIONS_EN], default="lister")
    a.add_argument("id", nargs="?")
    a.set_defaults(f=cmd_mutations)

    a = sp.add_parser("labo", aliases=["lab"],
                      help=t("labo : l'agent code une amélioration approuvée dans une copie, contrôle et tests"))
    a.add_argument("id", help=t("identifiant de l'amélioration (voir s2b mutations)"))
    a.add_argument("action", nargs="?", default="lancer",
                   choices=["lancer", "rapport", "integrer", "annuler", "refuser", "run", "report", "integrate", "undo", "reject"])
    a.add_argument("--confirmer", "--confirm", action="store_true",
                   help=t("intégrer une amélioration dont le contrôle est « à vérifier », après avoir lu ses signaux"))
    a.add_argument("--rapport", "--report", action="store_true", help=t("afficher le rapport (comme l'action rapport)"))
    a.add_argument("--empreinte", "--fingerprint", default=None,
                   help=t("empreinte de la copie figée lue dans le rapport (au moins 12 caractères), exigée pour intégrer"))
    a.set_defaults(f=cmd_labo)

    a = sp.add_parser("analyser-lien", aliases=["immunitaire", "analyze-link", "immune"],
                      help=t("contrôle de sécurité : analyser un dépôt GitHub ou un paquet PyPI/npm (rien n'est exécuté)"))
    a.add_argument("liens", nargs="+", help=t("ex. https://github.com/a/b, https://pypi.org/project/x/, npm:y"))
    a.set_defaults(f=cmd_analyser_lien)

    a = sp.add_parser("config", aliases=["settings"], help=t("afficher (ou ouvrir) le fichier de réglages"))
    a.add_argument("-o", "--ouvrir", "--open", action="store_true")
    a.set_defaults(f=cmd_config)

    a = sp.add_parser("mcp", help=t("connecteur MCP local pour une autre IA (Claude Desktop, Claude Code) : seulement ce qui est partagé"))
    a.set_defaults(f=cmd_mcp)

    a = sp.add_parser("demo", help=t("créer un cerveau de démonstration (60 fiches synthétiques en anglais)"))
    a.add_argument("chemin", nargs="?", help=t("dossier (défaut : ~/reelcortex-demo)"))
    a.add_argument("--forcer", action="store_true", help=t("compléter un dossier qui contient déjà un cerveau"))
    a.set_defaults(f=lambda args: __import__("reelcortex.demo", fromlist=["commande"]).commande(args))

    args = p.parse_args(argv)
    args.f(args)
    return 0
