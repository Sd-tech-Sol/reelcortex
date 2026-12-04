"""Trouver et nettoyer des liens de vidéos dans n'importe quel texte ou export.

Fonctionne avec l'export Facebook/Messenger (JSON ou HTML, zip ou dossier),
le téléchargement du stockage sécurisé de Messenger, un simple fichier texte,
un copier-coller de liens, etc. On ne dépend d'aucun format précis : on
cherche les liens de vidéos partout.
"""
from __future__ import annotations

import html
import re
import zipfile
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlencode, urlparse

URL_RE = re.compile(r"https?://[^\s\"'<>\\)\]}|,]+", re.IGNORECASE)

EXTENSIONS_TEXTE = {".json", ".html", ".htm", ".txt", ".md", ".csv"}

_PARAMS_INUTILES = {
    "mibextid", "rdid", "share_url", "fbclid", "igsh", "igshid", "si", "s",
    "ref", "sfnsn", "app", "sk", "_rdr", "__tn__", "__cft__[0]", "is_from_webapp",
    "sender_device", "web_id", "feature", "source", "surface_type", "notif_id",
}


def _deballer(url: str) -> str:
    """Retire les redirections de Facebook (l.facebook.com/l.php?u=...)."""
    p = urlparse(url)
    if p.netloc.lower() in {"l.facebook.com", "lm.facebook.com", "l.messenger.com", "l.instagram.com"}:
        u = parse_qs(p.query).get("u")
        if u:
            return unquote(u[0])
    return url


def _domaine(hote: str, domaine: str) -> bool:
    return hote == domaine or hote.endswith("." + domaine)


def est_video(url: str) -> bool:
    p = urlparse(url)
    hote = p.netloc.lower().removeprefix("www.").removeprefix("m.").removeprefix("web.")
    chemin = p.path.lower()
    if hote in {"fb.watch", "vm.tiktok.com", "vt.tiktok.com", "youtu.be"}:
        return len(chemin) > 1
    if _domaine(hote, "facebook.com"):
        return bool(
            re.search(r"^/(reel|reels)/\w", chemin)
            or chemin.startswith("/watch")
            or re.search(r"^/share/(r|v)/\w", chemin)
            or "/videos/" in chemin
        )
    if _domaine(hote, "instagram.com"):
        return bool(re.search(r"^/(reel|reels|p|tv)/[\w-]+", chemin))
    if _domaine(hote, "youtube.com"):
        return chemin.startswith("/shorts/") or (chemin.startswith("/watch") and "v=" in p.query)
    if _domaine(hote, "tiktok.com"):
        return "/video/" in chemin or chemin.startswith("/t/")
    return False


def normaliser(url: str) -> str:
    """Une forme canonique pour éviter les doublons (même vidéo, liens différents)."""
    url = _deballer(url.strip().rstrip(".;"))
    p = urlparse(url)
    hote = p.netloc.lower().removeprefix("m.").removeprefix("web.")
    chemin = p.path
    q = parse_qs(p.query)

    if _domaine(hote, "facebook.com"):
        m = re.match(r"^/(?:reel|reels)/(\d+)", chemin)
        if m:
            return f"https://www.facebook.com/reel/{m.group(1)}"
        if chemin.startswith("/watch") and q.get("v"):
            return f"https://www.facebook.com/watch/?v={q['v'][0]}"
        m = re.search(r"/videos/(?:[^/]+/)?(\d+)", chemin)
        if m:
            return f"https://www.facebook.com/watch/?v={m.group(1)}"
        return f"https://www.facebook.com{chemin.rstrip('/')}/"
    if _domaine(hote, "instagram.com"):
        m = re.match(r"^/(reel|reels|p|tv)/([\w-]+)", chemin)
        if m:
            genre = "reel" if m.group(1) in {"reel", "reels"} else m.group(1)
            return f"https://www.instagram.com/{genre}/{m.group(2)}/"
    if _domaine(hote, "youtube.com"):
        m = re.match(r"^/shorts/([\w-]+)", chemin)
        if m:
            return f"https://www.youtube.com/shorts/{m.group(1)}"
        if q.get("v"):
            return f"https://www.youtube.com/watch?v={q['v'][0]}"
    if hote == "youtu.be":
        return f"https://www.youtube.com/watch?v={chemin.strip('/')}"
    if _domaine(hote, "tiktok.com"):
        return f"https://{hote}{chemin}"

    gardes = {k: v for k, v in q.items() if k.lower() not in _PARAMS_INUTILES and not k.lower().startswith("utm_")}
    requete = ("?" + urlencode(gardes, doseq=True)) if gardes else ""
    return f"{p.scheme}://{hote}{chemin}{requete}"


def liens_dans_texte(texte: str) -> list[str]:
    texte = html.unescape(texte.replace("\\/", "/").replace("\\u0026", "&"))
    vus: dict[str, None] = {}
    for brut in URL_RE.findall(texte):
        url = _deballer(brut)
        if est_video(url):
            vus.setdefault(normaliser(url), None)
    return list(vus)


MAX_FICHIER_ZIP = 64 * 1024 * 1024    # 64 Mo décompressés par fichier texte
MAX_TOTAL_ZIP = 1024 * 1024 * 1024     # 1 Go décompressé au total


def _lire(octets: bytes) -> str:
    try:
        return octets.decode("utf-8")
    except UnicodeDecodeError:
        return octets.decode("latin-1", errors="replace")


def liens_dans_chemin(chemin: Path) -> list[str]:
    """Fichier, dossier ou zip : renvoie tous les liens de vidéos trouvés (sans doublons)."""
    chemin = Path(chemin)
    vus: dict[str, None] = {}

    def ajouter(txt: str) -> None:
        for u in liens_dans_texte(txt):
            vus.setdefault(u, None)

    def zip_(z: zipfile.ZipFile) -> None:
        total = 0
        for info in z.infolist():
            if Path(info.filename).suffix.lower() not in EXTENSIONS_TEXTE or info.file_size > MAX_FICHIER_ZIP:
                continue  # un fichier texte énorme dans un zip = probablement une « bombe » : ignoré
            total += info.file_size
            if total > MAX_TOTAL_ZIP:
                break
            ajouter(_lire(z.read(info)))

    if chemin.is_dir():
        for f in sorted(chemin.rglob("*")):
            if f.is_file() and f.suffix.lower() in EXTENSIONS_TEXTE:
                ajouter(_lire(f.read_bytes()))
            elif f.is_file() and f.suffix.lower() == ".zip":
                with zipfile.ZipFile(f) as z:
                    zip_(z)
    elif chemin.suffix.lower() == ".zip":
        with zipfile.ZipFile(chemin) as z:
            zip_(z)
    else:
        ajouter(_lire(chemin.read_bytes()))
    return list(vus)
