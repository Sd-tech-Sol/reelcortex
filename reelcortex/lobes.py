"""Lobes : relier d'autres cerveaux (dossiers existants) SANS les déplacer.

Règle d'or : un lobe est lu sur place, jamais modifié. Aucun fichier n'y est écrit, déplacé, renommé
ni supprimé. Tout ce que reelcortex fabrique pour un lobe (liste, index de recherche) vit dans le
cerveau vidéo : `.s2b/lobes.json` et `.s2b/lobes/<id>.sqlite`. Retirer un lobe efface seulement ça.

L'indexation est progressive : un fil en arrière-plan parcourt le dossier, lit le texte des documents
(Markdown, texte, PDF, Word, courriels, HTML) et ne relit ensuite que ce qui a changé.
"""
from __future__ import annotations

import email
import email.policy
import html
import json
import os
import re
import sqlite3
import threading
import time
import uuid
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Callable

from .ecriture import est_un_lien
from .config import Config
from .fiches import LIGATURES, sans_accents
from .langue import t as tl

FICHIER = "lobes.json"
COULEURS = ["#ffd166", "#4cc9f0", "#f72585", "#b5e48c", "#ff9e00", "#c77dff"]
EXT_TEXTE = {".md", ".txt", ".csv", ".json", ".log", ".xml", ".yaml", ".yml", ".tex", ".rst"}
EXT_HTML = {".html", ".htm"}
EXT_DOCS = {".pdf", ".docx", ".odt", ".eml"}
EXT_IMAGES = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".heic", ".bmp", ".tif", ".tiff"}
EXT_MEDIAS = {".mp3", ".wav", ".m4a", ".ogg", ".flac", ".mp4", ".mov", ".mkv", ".webm", ".avi"}
EXT_BUREAU = {".doc", ".xlsx", ".xls", ".pptx", ".ppt", ".ods", ".odp", ".ics"}
# Code : son texte est cherchable, mais il ne s'ouvre JAMAIS d'ici (l'ouvrir pourrait l'exécuter).
EXT_CODE = {".py", ".ps1", ".sh", ".js", ".ts", ".sql", ".toml", ".ini", ".cfg"}
EXT_INDEXEES = EXT_TEXTE | EXT_HTML | EXT_DOCS | EXT_IMAGES | EXT_MEDIAS | EXT_BUREAU | EXT_CODE
# « Ouvrir le fichier » seulement pour des documents et des médias : jamais un programme ou un script.
EXT_OUVRABLES = EXT_TEXTE | EXT_HTML | EXT_DOCS | EXT_IMAGES | EXT_MEDIAS | EXT_BUREAU
IGNORER = {"node_modules", "__pycache__", "venv", ".venv", "$RECYCLE.BIN", "System Volume Information"}
MAX_OCTETS = {"texte": 10 * 1024 ** 2, "doc": 60 * 1024 ** 2}
MAX_CARACTERES = 300_000      # texte gardé par document (recherche et lecture)
MAX_PAGES_PDF = 80
# Version de ce qui est lu. Si elle change (nouveaux types de fichiers), la passe suivante refait la référence
# sans signaler de faux « nouveaux » fichiers.
VERSION_INDEX = "2"


# ------------------------------------------------------------------ registre des lobes
def _registre(cfg: Config) -> Path:
    return cfg.interne / FICHIER


def lister(cfg: Config) -> list[dict]:
    f = _registre(cfg)
    if not f.exists():
        return []
    try:
        return json.loads(f.read_text(encoding="utf-8")).get("lobes", [])
    except (OSError, json.JSONDecodeError):
        return []


def _sauver(cfg: Config, lobes: list[dict]) -> None:
    f = _registre(cfg)
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps({"lobes": lobes}, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(f)


def trouver(cfg: Config, ident: str) -> dict | None:
    return next((l for l in lister(cfg) if l["id"] == ident), None)


def ajouter(cfg: Config, chemin: str, nom: str = "") -> dict:
    if not isinstance(chemin, str) or not chemin.strip():
        raise ValueError(tl("Choisis le dossier de ton cerveau existant."))
    p = Path(chemin.strip()).expanduser()
    if not p.is_absolute():
        raise ValueError(tl("Donne le chemin complet du dossier."))
    p = p.resolve()
    if not p.is_dir():
        raise ValueError(tl("Dossier introuvable : {0}", p))
    cerveau = cfg.cerveau.resolve()
    if p == cerveau or cerveau in p.parents:
        raise ValueError(tl("C'est ton cerveau vidéo lui-même (ou un de ses dossiers) : il est déjà affiché."))
    if p == Path(p.anchor) or p == Path.home().resolve():
        raise ValueError(tl("Choisis un dossier précis, pas tout le disque ni tout ton dossier personnel."))
    lobes = lister(cfg)
    for l in lobes:
        deja = Path(l["chemin"])
        if deja == p:
            raise ValueError(tl("Ce dossier est déjà relié (« {0} »).", l['nom']))
        if deja in p.parents or p in deja.parents:
            raise ValueError(tl("Ce dossier recoupe le cerveau « {0} » déjà relié.", l['nom']))
    lobe = {
        "id": uuid.uuid4().hex[:10],
        "nom": (nom or p.name).strip()[:60] or p.name,
        "chemin": str(p),
        "couleur": COULEURS[len(lobes) % len(COULEURS)],
        "ia_peut_lire": True,
        "ajoute_le": datetime.now().isoformat(timespec="seconds"),
    }
    lobes.append(lobe)
    _sauver(cfg, lobes)
    return lobe


# Lobe réseau (TASK-030) : le cerveau d'un appareil jumelé, lu par son API du réseau local et gardé en cache dans
# .s2b/lobes_reseau/<appareil>/. Le module des appareils pose ici la fonction qui rafraîchit ce cache.
RAFRAICHIR_RESEAU: Callable[[Config, dict], object] | None = None


def ajouter_reseau(cfg: Config, appareil: str, nom: str) -> dict:
    """Lobe en lecture seule vers un appareil jumelé (déjà relié : le même est rendu)."""
    if not re.fullmatch(r"[0-9a-f]{16}", appareil):
        raise ValueError("appareil invalide")
    lobes = lister(cfg)
    deja = next((l for l in lobes if l.get("genre") == "reseau" and l.get("appareil") == appareil), None)
    if deja:
        return deja
    cache = cfg.interne / "lobes_reseau" / appareil
    cache.mkdir(parents=True, exist_ok=True)
    lobe = {"id": uuid.uuid4().hex[:10], "nom": (nom or "Appareil").strip()[:60], "chemin": str(cache.resolve()),
            "couleur": COULEURS[len(lobes) % len(COULEURS)], "ia_peut_lire": True, "genre": "reseau",
            "appareil": appareil, "ajoute_le": datetime.now().isoformat(timespec="seconds")}
    lobes.append(lobe)
    _sauver(cfg, lobes)
    return lobe


def modifier(cfg: Config, ident: str, **champs) -> dict:
    lobes = lister(cfg)
    lobe = next((l for l in lobes if l["id"] == ident), None)
    if not lobe:
        raise KeyError(ident)
    if lobe.get("genre") == "reseau" and champs.get("depot_autorise"):
        raise ValueError("Un cerveau relié par le réseau est en lecture seule : pas de dépôt.")
    if "ia_peut_lire" in champs:
        if not isinstance(champs["ia_peut_lire"], bool):
            raise ValueError(tl("oui/non attendu"))
        lobe["ia_peut_lire"] = champs["ia_peut_lire"]
        if not champs["ia_peut_lire"]:  # « local seulement » l'emporte sur tout partage, et le retire pour de bon
            from . import partage_ia
            retires = partage_ia.lire(cfg)["lobes"]
            if retires.pop(ident, None):
                partage_ia.regler(cfg, lobes_partages=retires)
    for cle in ("depot", "travail"):  # boîte de dépôt et dossier où ouvrir l'agent : dossiers connus du lobe
        if cle in champs:
            v = champs[cle]
            if v is None:
                lobe.pop(cle, None)
            elif not isinstance(v, str) or dossier_valide(cfg, lobe, v) is None:
                raise ValueError(tl("dossier introuvable dans ce cerveau"))
            else:
                lobe[cle] = "" if v == "(racine)" else v
    if "depot_autorise" in champs:
        if not isinstance(champs["depot_autorise"], bool):
            raise ValueError(tl("oui/non attendu"))
        lobe["depot_autorise"] = champs["depot_autorise"]
    if "agent_defaut" in champs:
        v = champs["agent_defaut"]
        if v is not None and not (isinstance(v, str) and re.fullmatch(r"[a-z0-9_-]{1,30}", v)):
            raise ValueError(tl("agent invalide"))
        lobe["agent_defaut"] = v
    if "phrases" in champs:
        v = champs["phrases"]
        if not isinstance(v, list) or len(v) > 20 or any(not isinstance(x, str) or not x.strip() or len(x) > 500 for x in v):
            raise ValueError(tl("phrases invalides (20 au plus, 500 caractères chacune)"))
        lobe["phrases"] = [" ".join(x.split()) for x in v]
    if "couleur" in champs:
        if not isinstance(champs["couleur"], str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", champs["couleur"]):
            raise ValueError(tl("couleur #RRGGBB attendue"))
        lobe["couleur"] = champs["couleur"].lower()
    if "nom" in champs:
        nom = str(champs["nom"]).strip()[:60]
        if not nom or any(c in nom for c in "\r\n\x00"):
            raise ValueError(tl("nom invalide"))
        lobe["nom"] = nom
    _sauver(cfg, lobes)
    return lobe


def retirer(cfg: Config, ident: str) -> bool:
    """Délie le lobe : efface sa ligne et SON index (dans .s2b). Le dossier lui-même n'est pas touché."""
    lobes = lister(cfg)
    reste = [l for l in lobes if l["id"] != ident]
    if len(reste) == len(lobes):
        return False
    _sauver(cfg, reste)
    for suffixe in ("", "-wal", "-shm"):
        (_fichier_index(cfg, ident).parent / f"{ident}.sqlite{suffixe}").unlink(missing_ok=True)
    parti = next(l for l in lobes if l["id"] == ident)
    if parti.get("genre") == "reseau":  # son cache est à nous (dans .s2b) : il part avec lui
        import shutil

        cache = Path(parti["chemin"]).resolve()
        if (cfg.interne / "lobes_reseau").resolve() in cache.parents:
            shutil.rmtree(cache, ignore_errors=True)
    return True


# ------------------------------------------------------------------ index d'un lobe
def _fichier_index(cfg: Config, ident: str) -> Path:
    if not re.fullmatch(r"[0-9a-f]{10}", ident):
        raise ValueError(tl("identifiant de cerveau relié invalide"))
    return cfg.interne / "lobes" / f"{ident}.sqlite"


def _base(cfg: Config, ident: str) -> sqlite3.Connection:
    f = _fichier_index(cfg, ident)
    f.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(f, timeout=30)
    db.executescript("""
        CREATE TABLE IF NOT EXISTS docs (chemin TEXT PRIMARY KEY, mtime REAL, taille INTEGER,
            dossier TEXT, titre TEXT, genre TEXT);
        CREATE VIRTUAL TABLE IF NOT EXISTS textes USING fts5(chemin UNINDEXED, titre, corps,
            tokenize='unicode61 remove_diacritics 2');
        CREATE TABLE IF NOT EXISTS meta (cle TEXT PRIMARY KEY, valeur TEXT);
        CREATE TABLE IF NOT EXISTS dossiers (chemin TEXT PRIMARY KEY);
        CREATE TABLE IF NOT EXISTS lus_images (chemin TEXT PRIMARY KEY, empreinte TEXT, caracteres INTEGER);
        CREATE TABLE IF NOT EXISTS textes_images (empreinte TEXT PRIMARY KEY, texte TEXT);
        CREATE TABLE IF NOT EXISTS changements (id INTEGER PRIMARY KEY AUTOINCREMENT, quand TEXT, genre TEXT,
            type TEXT, chemin TEXT, ancien TEXT, vu INTEGER NOT NULL DEFAULT 0);
    """)
    return db


def _texte_propre(t: str) -> str:
    t = t.translate(LIGATURES)  # « nœud » cherchable comme « noeud », accents gardés pour la lecture
    t = re.sub(r"[ \t\x0b\x0c\r]+", " ", t)
    return re.sub(r"\n\s*\n\s*\n+", "\n\n", t).strip()[:MAX_CARACTERES]


def _lire_texte(f: Path) -> str:
    octets = f.read_bytes()
    try:
        return octets.decode("utf-8")
    except UnicodeDecodeError:
        return octets.decode("latin-1", errors="replace")


def _sans_balises(t: str) -> str:
    t = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", t)
    t = re.sub(r"(?i)<br\s*/?>|</p>|</div>|</h\d>|</li>", "\n", t)
    return html.unescape(re.sub(r"<[^>]+>", " ", t))


def extraire(f: Path) -> tuple[str, str, str]:
    """(genre, titre, texte) d'un fichier. Ne lève jamais : un document illisible garde son nom."""
    ext = f.suffix.lower()
    titre, texte, genre = f.stem, "", "fichier"
    try:
        taille = f.stat().st_size
        if ext in EXT_IMAGES:
            return "image", f.stem, ""
        if ext in EXT_MEDIAS:
            return "média", f.stem, ""
        if ext in EXT_BUREAU:
            return "bureautique", f.stem, ""
        if ext in EXT_TEXTE | EXT_HTML | EXT_CODE and taille <= MAX_OCTETS["texte"]:
            texte = _lire_texte(f)
            genre = "code" if ext in EXT_CODE else "texte"
            if ext == ".md":
                m = re.search(r'^titre:\s*"?(.+?)"?\s*$', texte[:3000], re.M) or re.search(r"^#\s+(.+)$", texte, re.M)
                if m:
                    titre = m.group(1).strip()
            if ext in EXT_HTML:
                m = re.search(r"(?is)<title>(.*?)</title>", texte)
                titre = html.unescape(m.group(1)).strip() if m and m.group(1).strip() else titre
                texte = _sans_balises(texte)
        elif ext == ".pdf" and taille <= MAX_OCTETS["doc"]:
            genre = "pdf"
            from pypdf import PdfReader

            lecteur = PdfReader(str(f))
            morceaux = []
            for page in lecteur.pages[:MAX_PAGES_PDF]:
                morceaux.append(page.extract_text() or "")
                if sum(map(len, morceaux)) > MAX_CARACTERES:
                    break
            texte = "\n\n".join(morceaux)
            meta_titre = (lecteur.metadata or {}).get("/Title") if lecteur.metadata else None
            if meta_titre and str(meta_titre).strip():
                titre = str(meta_titre).strip()
        elif ext in (".docx", ".odt") and taille <= MAX_OCTETS["doc"]:
            genre = "document"
            interne = "word/document.xml" if ext == ".docx" else "content.xml"
            with zipfile.ZipFile(f) as z:
                info = z.getinfo(interne)
                if info.file_size <= 50 * 1024 ** 2:  # garde contre une « bombe » de décompression
                    xml = z.read(info).decode("utf-8", errors="replace")
                    texte = _sans_balises(re.sub(r"</w:p>|</text:p>", "\n", xml))
        elif ext == ".eml" and taille <= MAX_OCTETS["doc"]:
            genre = "courriel"
            msg = email.message_from_bytes(f.read_bytes(), policy=email.policy.default)
            titre = str(msg.get("subject") or f.stem)
            corps = msg.get_body(preferencelist=("plain", "html"))
            contenu = corps.get_content() if corps else ""
            if corps and corps.get_content_type() == "text/html":
                contenu = _sans_balises(contenu)
            texte = f"De : {msg.get('from', '')}\nÀ : {msg.get('to', '')}\nDate : {msg.get('date', '')}\n\n{contenu}"
    except Exception:  # fichier abîmé, protégé, verrouillé : on garde au moins son nom
        pass
    return genre, _texte_propre(str(titre))[:200] or f.stem, _texte_propre(texte)


def parcourir(racine: Path, exclure: Path | None = None, dossiers: list | None = None):
    """Fichiers indexables du lobe, sans dossiers cachés, systèmes ou de programmes.
    Si `dossiers` est une liste, chaque sous-dossier parcouru y est ajouté (chemin relatif)."""
    for dossier, sous, fichiers in os.walk(racine):
        d = Path(dossier)
        sous[:] = sorted(s for s in sous if not s.startswith(".") and s not in IGNORER and not est_un_lien(d / s)
                         and not (exclure and (d / s).resolve() == exclure))
        if dossiers is not None:
            dossiers.extend((d / s).relative_to(racine).as_posix() for s in sous)
        for nom in sorted(fichiers):
            if nom.startswith((".", "~$")):
                continue
            f = d / nom
            if f.suffix.lower() in EXT_INDEXEES and f.is_file() and not est_un_lien(f):
                yield f


def indexer(cfg: Config, lobe: dict, arret: threading.Event | None = None,
            progres: Callable[[int, int], None] | None = None) -> dict:
    """Passe d'indexation incrémentale. Ne lit que ce qui est nouveau ou modifié depuis la dernière fois."""
    if lobe.get("genre") == "reseau" and RAFRAICHIR_RESEAU is not None:
        try:
            RAFRAICHIR_RESEAU(cfg, lobe)  # appareil injoignable : on garde le cache tel quel
        except Exception:  # noqa: BLE001
            pass
    racine = Path(lobe["chemin"])
    if not racine.is_dir():
        raise FileNotFoundError(tl("Le dossier du cerveau relié « {0} » est introuvable : {1}", lobe['nom'], racine))
    db = _base(cfg, lobe["id"])
    connus = {r[0]: (r[1], r[2]) for r in db.execute("SELECT chemin, mtime, taille FROM docs")}
    meta = dict(db.execute("SELECT cle, valeur FROM meta"))
    # Changements notés seulement par rapport à une référence (pas à la toute première lecture ni après migration)
    noter = bool(meta.get("reference")) and meta.get("version") == VERSION_INDEX
    anciens_dossiers = {r[0] for r in db.execute("SELECT chemin FROM dossiers")}
    vus: set[str] = set()
    tous_dossiers: list[str] = []
    ajoutes: list[tuple[str, int]] = []
    modifies: list[str] = []
    lus = 0
    db.execute("INSERT OR REPLACE INTO meta VALUES ('etat', 'en_cours')")
    db.commit()
    for i, f in enumerate(parcourir(racine, exclure=cfg.cerveau.resolve(), dossiers=tous_dossiers), 1):
        if arret is not None and arret.is_set():
            break
        rel = f.relative_to(racine).as_posix()
        vus.add(rel)
        try:
            st = f.stat()
        except OSError:
            continue
        if connus.get(rel) == (st.st_mtime, st.st_size):
            continue
        (modifies.append(rel) if rel in connus else ajoutes.append((rel, st.st_size)))
        genre, titre, texte = extraire(f)
        dossier = rel.split("/")[0] if "/" in rel else ""
        db.execute("INSERT OR REPLACE INTO docs VALUES (?,?,?,?,?,?)", (rel, st.st_mtime, st.st_size, dossier, titre, genre))
        db.execute("DELETE FROM textes WHERE chemin=?", (rel,))
        db.execute("INSERT INTO textes(chemin, titre, corps) VALUES (?,?,?)", (rel, titre, texte))
        db.execute("DELETE FROM lus_images WHERE chemin=?", (rel,))  # nouveau contenu : ses images sont à relire
        lus += 1
        if lus % 25 == 0:
            db.commit()
            if progres:
                progres(lus, i)
    complet = not (arret is not None and arret.is_set())
    supprimes = sorted(set(connus) - vus) if complet else []
    for rel in supprimes:  # documents supprimés ou déplacés par l'usager depuis la dernière fois
        db.execute("DELETE FROM docs WHERE chemin=?", (rel,))
        db.execute("DELETE FROM textes WHERE chemin=?", (rel,))
        db.execute("DELETE FROM lus_images WHERE chemin=?", (rel,))
    if supprimes:  # le texte d'un document effacé ne reste pas dans l'index
        db.execute("DELETE FROM textes_images WHERE empreinte NOT IN (SELECT empreinte FROM lus_images)")
    resume = {"ajoutes": 0, "modifies": 0, "supprimes": 0, "deplaces": 0}
    if noter:
        quand = datetime.now().isoformat(timespec="seconds")
        lignes = []
        restants = list(ajoutes)
        for rel in supprimes:  # même nom et même taille ailleurs = déplacé
            nom, taille = rel.rsplit("/", 1)[-1], connus[rel][1]
            jumeau = next((a for a in restants if a[0].rsplit("/", 1)[-1] == nom and a[1] == taille), None)
            if jumeau:
                restants.remove(jumeau)
                lignes.append((quand, "deplace", "fichier", jumeau[0], rel))
            else:
                lignes.append((quand, "supprime", "fichier", rel, None))
        lignes += [(quand, "ajoute", "fichier", rel, None) for rel, _ in restants]
        lignes += [(quand, "modifie", "fichier", rel, None) for rel in modifies]
        if complet and anciens_dossiers:
            nouveaux_d = set(tous_dossiers)
            lignes += [(quand, "ajoute", "dossier", d, None) for d in sorted(nouveaux_d - anciens_dossiers)]
            lignes += [(quand, "supprime", "dossier", d, None) for d in sorted(anciens_dossiers - nouveaux_d)]
        db.executemany("INSERT INTO changements(quand, genre, type, chemin, ancien) VALUES (?,?,?,?,?)", lignes)
        for l in lignes:
            if l[2] == "fichier":
                resume[{"ajoute": "ajoutes", "modifie": "modifies", "supprime": "supprimes", "deplace": "deplaces"}[l[1]]] += 1
        resume["dossiers"] = sum(1 for l in lignes if l[2] == "dossier")
    retires = len(supprimes)
    if complet:
        db.execute("DELETE FROM dossiers")  # arbre complet, même les dossiers sans document lisible
        db.executemany("INSERT OR IGNORE INTO dossiers VALUES (?)", [(d,) for d in tous_dossiers])
        if not noter:  # la référence est posée : les prochaines passes signaleront les nouveautés
            db.execute("INSERT OR REPLACE INTO meta VALUES ('reference', ?)", (datetime.now().isoformat(timespec="seconds"),))
            db.execute("INSERT OR REPLACE INTO meta VALUES ('version', ?)", (VERSION_INDEX,))
    total = db.execute("SELECT COUNT(*) FROM docs").fetchone()[0]
    db.execute("INSERT OR REPLACE INTO meta VALUES ('etat', ?)", ("fini" if complet else "interrompu",))
    db.execute("INSERT OR REPLACE INTO meta VALUES ('derniere_passe', ?)", (datetime.now().isoformat(timespec="seconds"),))
    db.commit()
    db.close()
    return {"lus": lus, "retires": retires, "total": total, "complet": complet, "changements": resume}


# ------------------------------------------------------------------ changements (nouveautés)
def _dans(chemin: str, dossier: str | None) -> bool:
    return not dossier or chemin == dossier or chemin.startswith(dossier.rstrip("/") + "/")


def changements(cfg: Config, lobe: dict, dossier: str | None = None, non_vus: bool = False, n: int = 200) -> list[dict]:
    if not _fichier_index(cfg, lobe["id"]).exists():
        return []
    db = _base(cfg, lobe["id"])
    q = "SELECT id, quand, genre, type, chemin, ancien, vu FROM changements"
    q += " WHERE vu = 0" if non_vus else ""
    lignes = db.execute(q + " ORDER BY id DESC LIMIT 5000").fetchall()
    db.close()
    sortie = [{"id": i, "quand": qd, "genre": g, "type": t, "chemin": c, "ancien": a, "vu": bool(v)}
              for i, qd, g, t, c, a, v in lignes if _dans(c, dossier) or (a and _dans(a, dossier))]
    return sortie[:n]


def non_vus_par_chemin(cfg: Config, lobe: dict) -> dict[str, int]:
    """Nombre de nouveautés non vues par document et par dossier (cumulé vers les parents)."""
    if not _fichier_index(cfg, lobe["id"]).exists():
        return {}
    db = _base(cfg, lobe["id"])
    lignes = [r[0] for r in db.execute("SELECT chemin FROM changements WHERE vu = 0")]
    db.close()
    compte: dict[str, int] = {}
    for c in lignes:
        compte[c] = compte.get(c, 0) + 1
        parties = c.split("/")
        for k in range(1, len(parties)):
            d = "/".join(parties[:k])
            compte[d] = compte.get(d, 0) + 1
        compte[""] = compte.get("", 0) + 1
    return compte


def marquer_vu(cfg: Config, lobe: dict, dossier: str | None = None) -> int:
    db = _base(cfg, lobe["id"])
    if dossier:
        prefixe = dossier.rstrip("/") + "/"
        cur = db.execute("UPDATE changements SET vu = 1 WHERE vu = 0 AND (chemin = ? OR substr(chemin, 1, ?) = ?)",
                         (dossier, len(prefixe), prefixe))
    else:
        cur = db.execute("UPDATE changements SET vu = 1 WHERE vu = 0")
    db.commit()
    db.close()
    return cur.rowcount


# ------------------------------------------------------------------ lecture
def statistiques(cfg: Config, lobe: dict, max_dossiers: int = 60) -> dict:
    f = _fichier_index(cfg, lobe["id"])
    if not f.exists():
        return {"docs": 0, "dossiers": [], "etat": "a_faire", "derniere_passe": None}
    db = _base(cfg, lobe["id"])
    total = db.execute("SELECT COUNT(*) FROM docs").fetchone()[0]
    dossiers = [{"nom": r[0] or "(racine)", "docs": r[1]} for r in db.execute(
        "SELECT dossier, COUNT(*) n FROM docs GROUP BY dossier ORDER BY n DESC LIMIT ?", (max_dossiers,))]
    meta = dict(db.execute("SELECT cle, valeur FROM meta"))
    db.close()
    return {"docs": total, "dossiers": dossiers, "etat": meta.get("etat", "a_faire"),
            "derniere_passe": meta.get("derniere_passe")}


def resume_graphe(cfg: Config) -> list[dict]:
    sortie = []
    for l in lister(cfg):
        s = statistiques(cfg, l)
        nv = non_vus_par_chemin(cfg, l)
        for d in s["dossiers"]:
            d["nouveaux"] = nv.get("" if d["nom"] == "(racine)" else d["nom"], 0)
        sortie.append({"id": l["id"], "nom": l["nom"], "couleur": l["couleur"], "docs": s["docs"], "nouveaux": nv.get("", 0),
                       "dossiers": s["dossiers"], "present": Path(l["chemin"]).is_dir()})
    return sortie


def graphe_lobe(cfg: Config, lobe: dict, maximum: int = 2500, max_dossiers: int = 4000) -> dict:
    """Vue d'un seul lobe en ARBRE : chaque dossier et sous-dossier est un nœud relié à son parent,
    chaque document est un neurone relié à son dossier (les plus récents d'abord si le lobe est énorme).
    La couleur vient du dossier de premier niveau; la légende liste ces dossiers."""
    from .config import PALETTE
    from .graphe import nom_affiche

    neurones, chemins_dossiers, total = [], set(), 0
    if _fichier_index(cfg, lobe["id"]).exists():
        db = _base(cfg, lobe["id"])
        total = db.execute("SELECT COUNT(*) FROM docs").fetchone()[0]
        tous = [r[0] for r in db.execute("SELECT chemin FROM docs")]
        chemins_dossiers.update(r[0] for r in db.execute("SELECT chemin FROM dossiers"))
        for chemin, titre, genre, mtime in db.execute(
                "SELECT chemin, titre, genre, mtime FROM docs ORDER BY mtime DESC LIMIT ?", (maximum,)):
            parent = chemin.rsplit("/", 1)[0] if "/" in chemin else ""
            neurones.append({"id": chemin, "titre": titre, "categorie": chemin.split("/")[0] if parent else "(racine)",
                             "parent": f"d:{parent}" if parent else None, "type": genre, "resume": chemin,
                             "date": datetime.fromtimestamp(mtime).date().isoformat(), "degre": 0, "image": ""})
        db.close()
    else:
        tous = []
    # compte récursif des documents par dossier (+ ancêtres de chaque document, au cas où)
    compte: dict[str, int] = {}
    for chemin in tous:
        parties = chemin.split("/")[:-1]
        for k in range(1, len(parties) + 1):
            d = "/".join(parties[:k])
            compte[d] = compte.get(d, 0) + 1
            chemins_dossiers.add(d)
    nv = non_vus_par_chemin(cfg, lobe)
    for n in neurones:
        n["nouveaux"] = nv.get(n["id"], 0)
    ordonnes = sorted(chemins_dossiers, key=lambda d: (d.count("/"), -compte.get(d, 0), d))[:max_dossiers]
    gardes = set(ordonnes)
    hauts = sorted({d.split("/")[0] for d in ordonnes}, key=lambda h: (-compte.get(h, 0), h))
    couleur = {h: PALETTE[i % len(PALETTE)] for i, h in enumerate(hauts)}
    couleur["(racine)"] = lobe["couleur"]
    dossiers = []
    for d in ordonnes:
        parent = d.rsplit("/", 1)[0] if "/" in d else ""
        dossiers.append({"id": f"d:{d}", "chemin": d, "nom": d.rsplit("/", 1)[-1], "niveau": d.count("/") + 1,
                         "nouveaux": nv.get(d, 0),
                         "parent": f"d:{parent}" if parent and parent in gardes else None,
                         "docs": compte.get(d, 0), "haut": d.split("/")[0], "couleur": couleur[d.split("/")[0]]})
    for n in neurones:  # dossier écarté (lobe gigantesque) : rattaché au plus proche ancêtre gardé
        p = n["parent"][2:] if n["parent"] else ""
        while p and p not in gardes:
            p = p.rsplit("/", 1)[0] if "/" in p else ""
        n["parent"] = f"d:{p}" if p else None
    regions = [{"id": f"d:{h}", "nom": h, "libelle": nom_affiche(h), "description": "", "couleur": couleur[h],
                "fiches": compte.get(h, 0)} for h in hauts]
    racine = sum(1 for c in tous if "/" not in c)
    if racine:
        regions.append({"id": "d:(racine)", "nom": "(racine)", "libelle": tl("Racine du dossier"), "description": "",
                        "couleur": lobe["couleur"], "fiches": racine})
    return {"lobe": {"id": lobe["id"], "nom": lobe["nom"], "couleur": lobe["couleur"]}, "regions": regions,
            "dossiers": dossiers, "neurones": neurones, "synapses": [], "total": total, "affiches": len(neurones),
            "nb_dossiers": len(chemins_dossiers), "nouveaux": nv.get("", 0), "present": Path(lobe["chemin"]).is_dir()}


PARTIELS_MAX = 8


def _presque_tous(db: sqlite3.Connection, termes: list[str]) -> set[int]:
    """Documents qui ont la plupart des mots (deux au moins, et la moitié ou plus). Un seul mot commun ne dit rien."""
    compte: dict[int, int] = {}
    for terme in termes:
        for rowid, in db.execute("SELECT rowid FROM textes WHERE textes MATCH ?", (terme,)):
            compte[rowid] = compte.get(rowid, 0) + 1
    return {r for r, k in compte.items() if k >= 2 and 2 * k >= len(termes)}


def chercher(cfg: Config, requete: str, n: int = 20) -> list[dict]:
    """Les documents qui ont tous les mots utiles; sinon, quelques-uns qui en ont la plupart, marqués `moins: True`
    (TASK-123 : montrés à part, après les autres). « pour », « avec », « un » ne comptent pas."""
    from .recherche_ia import VIDES  # ici : ce module importe déjà celui-ci

    tous = [m for m in re.findall(r"\w+", sans_accents(requete).lower()) if len(m) > 1]
    mots = [m for m in tous if m not in VIDES] or tous
    if not mots:
        return []
    racines = list(dict.fromkeys(m[:-1] if len(m) > 4 and m[-1] in "sx" else m for m in mots))  # « pain pain » : un seul indice
    termes = [f'"{r}"*' for r in racines]
    resultats = []
    for l in lister(cfg):
        if not _fichier_index(cfg, l["id"]).exists():
            continue
        db = _base(cfg, l["id"])
        sql = ("SELECT t.rowid, t.chemin, d.titre, d.genre, snippet(textes, 2, '[', ']', ' … ', 14), bm25(textes, 0, 8.0, 1.0) s "
               "FROM textes t JOIN docs d ON d.chemin = t.chemin WHERE textes MATCH ? ORDER BY s LIMIT ?")
        lignes, moins = db.execute(sql, (" AND ".join(termes), n)).fetchall(), False
        if not lignes and len(termes) > 1:
            gardes, moins = _presque_tous(db, termes), True
            if gardes:
                lignes = [x for x in db.execute(sql, (" OR ".join(termes), max(n, 400))) if x[0] in gardes][:PARTIELS_MAX]
        db.close()
        for _, chemin, titre, genre, extrait, score in lignes:
            resultats.append({"lobe": l["id"], "lobe_nom": l["nom"], "couleur": l["couleur"], "chemin": chemin,
                              "titre": titre, "genre": genre, "extrait": extrait, "score": score, **({"moins": True} if moins else {})})
    resultats.sort(key=lambda r: (bool(r.get("moins")), r["score"]))
    complets = [r for r in resultats if not r.get("moins")]
    return (complets + [r for r in resultats if r.get("moins")][:PARTIELS_MAX])[:n]


def documents(cfg: Config, lobe: dict, dossier: str | None = None, n: int = 60) -> list[dict]:
    if not _fichier_index(cfg, lobe["id"]).exists():
        return []
    db = _base(cfg, lobe["id"])
    if dossier == "(racine)":
        lignes = db.execute("SELECT chemin, titre, genre, mtime FROM docs WHERE instr(chemin, '/') = 0 "
                            "ORDER BY mtime DESC LIMIT ?", (n,)).fetchall()
    elif dossier:  # le dossier et tous ses sous-dossiers
        prefixe = dossier.rstrip("/") + "/"
        lignes = db.execute("SELECT chemin, titre, genre, mtime FROM docs WHERE substr(chemin, 1, ?) = ? "
                            "ORDER BY mtime DESC LIMIT ?", (len(prefixe), prefixe, n)).fetchall()
    else:
        lignes = db.execute("SELECT chemin, titre, genre, mtime FROM docs ORDER BY mtime DESC LIMIT ?", (n,)).fetchall()
    db.close()
    return [{"chemin": c, "titre": t, "genre": g, "date": datetime.fromtimestamp(m).isoformat(timespec="minutes")}
            for c, t, g, m in lignes]


def fichier_valide(cfg: Config, lobe: dict, chemin: str) -> Path | None:
    """Seulement un document connu de l'index ET encore dans le dossier du lobe."""
    if not isinstance(chemin, str) or not chemin or len(chemin) > 1000:
        return None
    if not _fichier_index(cfg, lobe["id"]).exists():
        return None
    db = _base(cfg, lobe["id"])
    connu = db.execute("SELECT 1 FROM docs WHERE chemin=?", (chemin,)).fetchone()
    db.close()
    if not connu:
        return None
    racine = Path(lobe["chemin"]).resolve()
    try:
        f = (racine / chemin).resolve()
        f.relative_to(racine)
    except (ValueError, OSError):
        return None
    return f if f.is_file() else None


def dossier_valide(cfg: Config, lobe: dict, chemin: str) -> Path | None:
    """Un dossier connu de l'arbre du lobe (ou sa racine si chemin vide)."""
    racine = Path(lobe["chemin"]).resolve()
    if chemin in ("", "(racine)"):
        return racine if racine.is_dir() else None
    if not isinstance(chemin, str) or len(chemin) > 1000 or not _fichier_index(cfg, lobe["id"]).exists():
        return None
    db = _base(cfg, lobe["id"])
    connu = db.execute("SELECT 1 FROM dossiers WHERE chemin=?", (chemin,)).fetchone()
    db.close()
    try:
        d = (racine / chemin).resolve()
        d.relative_to(racine)
    except (ValueError, OSError):
        return None
    return d if connu and d.is_dir() else None


def texte_actuel(cfg: Config, lobe: dict, db: sqlite3.Connection, chemin: str) -> str | None:
    """Le texte du document tel qu'il est MAINTENANT : relu s'il a changé depuis la dernière lecture; None s'il a disparu
    ou n'est plus dans le dossier relié (TASK-134)."""
    f = fichier_valide(cfg, lobe, chemin)
    if f is None:
        return None
    connu = db.execute("SELECT mtime, taille FROM docs WHERE chemin=?", (chemin,)).fetchone()
    try:
        st = f.stat()
    except OSError:
        return None
    if connu != (st.st_mtime, st.st_size):
        return extraire(f)[2]  # l'index sera refait à la prochaine lecture du dossier, avec ses changements notés
    r = db.execute("SELECT corps FROM textes WHERE chemin=?", (chemin,)).fetchone()
    return r[0] or "" if r else None


def document(cfg: Config, lobe: dict, chemin: str, max_caracteres: int = 40_000) -> dict | None:
    f = fichier_valide(cfg, lobe, chemin)
    if not f:
        return None
    db = _base(cfg, lobe["id"])
    r = db.execute("SELECT d.titre, d.genre, t.corps FROM docs d JOIN textes t ON t.chemin = d.chemin WHERE d.chemin=?",
                   (chemin,)).fetchone()
    if r:
        r = (r[0], r[1], texte_actuel(cfg, lobe, db, chemin) or "")
    db.close()
    titre, genre, corps = r if r else (f.stem, "fichier", "")
    return {"lobe": lobe["id"], "lobe_nom": lobe["nom"], "couleur": lobe["couleur"], "chemin": chemin,
            "titre": titre, "genre": genre, "extension": f.suffix.lower(), "texte": corps[:max_caracteres],
            "tronque": len(corps) > max_caracteres, "ouvrable": f.suffix.lower() in EXT_OUVRABLES,
            "chemin_complet": str(f)}


# ------------------------------------------------------------------ indexeur en arrière-plan
class Indexeur:
    """Un fil, une file de lobes à (ré)indexer. Publie son avancement dans le journal de l'ouvrier."""

    def __init__(self, cfg_actuel: Callable[[], Config | None], publier: Callable[..., None]):
        self._cfg = cfg_actuel
        self._publier = publier
        self._file: list[str] = []
        self._verrou = threading.Lock()
        self._arret = threading.Event()
        self._fil: threading.Thread | None = None
        self.en_cours: dict = {}
        self.lecture: dict = {}  # lecture du texte des images, après l'indexation (TASK-111)

    def demander(self, ident: str | None = None) -> None:
        cfg = self._cfg()
        if cfg is None:
            return
        ids = [ident] if ident else [l["id"] for l in lister(cfg)]
        with self._verrou:
            for i in ids:
                if i not in self._file and self.en_cours.get("id") != i:
                    self._file.append(i)
            if not (self._fil and self._fil.is_alive()) and self._file:
                self._arret.clear()
                self._fil = threading.Thread(target=self._boucle, name="s2b-lobes", daemon=True)
                self._fil.start()

    def arreter(self) -> None:
        self._arret.set()

    def surveiller(self, minutes: Callable[[], float]) -> None:
        """Repasse sur tous les lobes à intervalle régulier (0 = jamais). Une passe ne relit que le neuf."""
        def boucle():
            attente = 0.0
            while True:
                time.sleep(15)
                attente += 15
                m = minutes()
                if m and attente >= m * 60:
                    attente = 0.0
                    self.demander()
        threading.Thread(target=boucle, name="s2b-surveillance", daemon=True).start()

    def attendre(self, delai: float = 30) -> None:
        fil = self._fil
        if fil:
            fil.join(delai)

    def _boucle(self) -> None:
        while not self._arret.is_set():
            with self._verrou:
                ident = self._file.pop(0) if self._file else None
            if ident is None:
                if self._lire_images():
                    continue
                with self._verrou:
                    if self._file:
                        continue
                    self._fil = None  # sous le verrou : une demande faite maintenant lance un nouveau fil
                    return
            cfg = self._cfg()
            lobe = trouver(cfg, ident) if cfg else None
            if not lobe:
                continue
            self.en_cours = {"id": ident, "lus": 0, "vus": 0}
            self._publier("lobe", etape="debut", lobe=ident, nom=lobe["nom"])
            debut = time.time()

            def progres(lus: int, vus: int, ident=ident) -> None:
                self.en_cours.update(lus=lus, vus=vus)
                self._publier("lobe", etape="progres", lobe=ident, lus=lus, vus=vus)

            try:
                r = indexer(cfg, lobe, self._arret, progres)
                self._publier("lobe", etape="fin", lobe=ident, nom=lobe["nom"], secondes=round(time.time() - debut), **r)
            except Exception as e:
                self._publier("lobe", etape="erreur", lobe=ident, nom=lobe["nom"], message=str(e)[:300])
            finally:
                self.en_cours = {}

    def _lire_images(self) -> bool:
        """Texte des photos, captures et PDF numérisés, quand il n'y a plus rien à indexer. Rend la main dès qu'une
        indexation est demandée (vrai : il y a du nouveau dans la file)."""
        from . import lecture_images

        cfg = self._cfg()
        if cfg is None or not cfg.data.get("lobes", {}).get("lire_images", True) or not lecture_images.disponible():
            return False

        def ceder() -> bool:
            return self._arret.is_set() or bool(self._file)

        lu = False
        try:
            for lobe in lister(cfg):
                if ceder():
                    break
                debut = time.time()

                def progres(fait: int, total: int, ident=lobe["id"]) -> None:
                    self.lecture = {"id": ident, "fait": fait, "total": total}

                try:
                    r = lecture_images.passe(cfg, lobe, ceder, progres)
                except Exception as e:  # noqa: BLE001 — la lecture des images ne bloque jamais l'indexation
                    self._publier("lobe", etape="erreur", lobe=lobe["id"], nom=lobe["nom"], message=str(e)[:300])
                    continue
                if r["lus"]:
                    lu = True
                    self._publier("lobe", etape="images", lobe=lobe["id"], nom=lobe["nom"],
                                  secondes=round(time.time() - debut), **r)
        finally:
            self.lecture = {}
        if self._file:
            return True
        if lu:
            lecture_images.liberer()
        return False
