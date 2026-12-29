"""Conteneur du labo (TASK-033, TASK-034, DEC-029 à DEC-031) : le code proposé par une mutation ne s'exécute JAMAIS
sur la machine de l'usager. Ses tests, et pour une version installée la construction de son paquet, tournent dans un
conteneur Docker ou Podman :

- sans réseau (`--network none`), sans privilèges (`--cap-drop ALL`, `no-new-privileges`, utilisateur sans droits),
  système de fichiers en lecture seule, mémoire, processeurs et nombre de processus bornés;
- la copie figée de la mutation est montée en LECTURE SEULE; les tests travaillent sur une copie jetable en mémoire;
- aucun dossier de l'usager n'est monté, aucune variable de son environnement n'est transmise.

Les dépendances sont installées à l'avance dans une image construite à partir d'un Dockerfile écrit ici (jamais à
partir du code de la mutation), en roues seulement (`--only-binary :all:`) : installer une roue n'exécute aucun code.
Cette construction a besoin du réseau (téléchargement des roues); les conteneurs de tests, eux, n'en ont aucun.
Sans Docker ni Podman, le labo ne démarre pas et le dit.
"""
from __future__ import annotations

import hashlib
import shutil
import subprocess
import tempfile
from pathlib import Path

from .langue import t

IMAGE_DEPART = "python:3.12-slim"
DOCKERFILE = """FROM {depart}
RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/*
COPY exigences.txt contraintes.txt /tmp/
{ca}RUN python -m venv /venv && /venv/bin/pip install --no-cache-dir --disable-pip-version-check --only-binary :all: -r /tmp/exigences.txt -c /tmp/contraintes.txt
"""
LIMITES = ["--network", "none", "--cap-drop", "ALL", "--security-opt", "no-new-privileges", "--pids-limit", "512",
           "--memory", "3g", "--cpus", "2", "--user", "65534:65534", "--read-only",
           "--tmpfs", "/tmp:rw,exec,size=768m,mode=1777", "--tmpfs", "/work:rw,exec,size=1536m,mode=1777"]
ENV_CONTENEUR = ["-e", "HOME=/tmp", "-e", "PYTHONDONTWRITEBYTECODE=1", "-e", "S2B_LABO=1", "-e", "PYTHONPATH=/work",
                 "-e", "GIT_CONFIG_NOSYSTEM=1", "-e", "LANG=C.UTF-8"]


class ErreurConteneur(Exception):
    pass


def trouver(choix: str = "auto", trouver_exe=shutil.which, executer=subprocess.run) -> str:
    """Le moteur de conteneurs qui RÉPOND (Docker Desktop ouvert, service Podman prêt), sinon une erreur claire."""
    noms = {"docker": ["docker"], "podman": ["podman"]}.get(choix, ["docker", "podman"])
    vus = []
    for nom in noms:
        exe = trouver_exe(nom)
        if not exe:
            continue
        vus.append(nom)
        try:
            r = executer([exe, "version", "--format", "{{.Server.Version}}"], capture_output=True, text=True,
                         timeout=30)
        except (OSError, subprocess.TimeoutExpired):
            continue
        if r.returncode == 0 and (r.stdout or "").strip():
            return exe
    if vus:
        raise ErreurConteneur(t("{0} est installé mais ne répond pas : ouvre Docker Desktop (ou démarre Podman), "
                                "puis relance le labo.", " / ".join(vus)))
    raise ErreurConteneur(t("Le labo exécute le code d'une amélioration seulement dans un conteneur isolé : installe Docker "
                            "Desktop ou Podman, puis relance le labo. Rien n'a été exécuté."))


def nom_image(exigences: list[str], depart: str = IMAGE_DEPART, contraintes: list[str] = ()) -> str:
    h = hashlib.sha256((depart + "\n" + DOCKERFILE + "\n" + "\n".join(sorted(exigences)) +
                        ("\n# contraintes\n" + "\n".join(sorted(contraintes)) if contraintes else "")
                        ).encode("utf-8")).hexdigest()
    return f"reelcortex-labo:{h[:16]}"


def preparer_image(exe: str, exigences: list[str], executer, delai: float = 1800, depart: str = IMAGE_DEPART,
                   ca: Path | None = None, contraintes: list[str] = ()) -> str:
    """Construit (une seule fois par liste de dépendances) l'image des tests. Le contexte ne contient que le
    Dockerfile, la liste des dépendances et, derrière un proxy d'entreprise, son certificat (`labo.certificat_ca`) :
    aucun fichier de la mutation."""
    image = nom_image(exigences + ([f"# ca {hashlib.sha256(ca.read_bytes()).hexdigest()}"] if ca else []), depart,
                      list(contraintes))
    r = executer([exe, "image", "inspect", image], 60)
    if r.returncode == 0:
        return image
    with tempfile.TemporaryDirectory(prefix="s2b-labo-image-") as ctx:
        lignes_ca = ""
        if ca:
            shutil.copyfile(ca, Path(ctx) / "ca.crt")
            lignes_ca = "COPY ca.crt /tmp/ca.crt\nENV PIP_CERT=/tmp/ca.crt\n"
        (Path(ctx) / "Dockerfile").write_text(DOCKERFILE.format(depart=depart, ca=lignes_ca), encoding="utf-8")
        (Path(ctx) / "exigences.txt").write_text("\n".join(exigences) + "\n", encoding="utf-8")
        # versions des dépendances ajoutées, préparées pour l'ordinateur (DEC-032) : les tests utilisent les mêmes
        (Path(ctx) / "contraintes.txt").write_text("".join(c + "\n" for c in contraintes), encoding="utf-8")
        r = executer([exe, "build", "--pull", "-t", image, ctx], delai)
    if r.returncode != 0:
        sortie = ((r.stdout or "") + "\n" + (r.stderr or "")).strip()[-1500:]
        raise ErreurConteneur(t("Préparation de l'environnement des tests impossible (dépendances en roues "
                                "seulement) : {0}", sortie))
    return image


def _montage(src: Path, dst: str, lecture_seule: bool) -> list[str]:
    """Montage en syntaxe --mount : la valeur est un champ CSV, donc un chemin avec virgule ou guillemet est cité."""
    valeur = str(src)
    if any(c in valeur for c in ',"\n'):
        valeur = '"' + valeur.replace('"', '""') + '"'
    m = f"type=bind,src={valeur},dst={dst}" if '"' not in valeur else f'type=bind,"src={valeur[1:-1]}",dst={dst}'
    return ["--mount", m + (",readonly" if lecture_seule else "")]


# Tests, en trois temps, dans le même conteneur :
#  1. on EXÉCUTE les tests de la version d'origine sur le code d'origine (copie de /ref) : la référence (combien
#     réussissent, combien sont sautés sur cette plateforme);
#  2. on lance ces tests d'origine, et eux seuls, sur le code de la mutation (tests, conftest.py et configuration
#     de pytest pris dans /ref : une mutation ne peut ni les modifier ni en retirer);
#  3. on lance À PART les nouveaux fichiers de test ajoutés par la mutation.
# Les marqueurs « S2B_… » permettent à labo.tester de lire chaque résultat séparément.
SCRIPT_TESTS = r"""
PY=/venv/bin/python; OPT='-q -rs -p no:cacheprovider -o addopts='
CFG=''; if [ -f /ref/pyproject.toml ]; then CFG='-c /ref/pyproject.toml'; fi
mkdir -p /tmp/base && cp -r /ref/. /tmp/base/ && cd /tmp/base
echo "S2B_BASE_DEBUT"
$PY -m pytest $OPT $CFG --rootdir /tmp/base > /tmp/base.log 2>&1; B=$?; grep '^SKIPPED' /tmp/base.log; tail -n 1 /tmp/base.log
echo "S2B_BASE_CODE: $B"
cp -r /src/. /work/ && if [ -d /ref/tests ]; then cp -r /ref/tests/. /work/tests/; fi
if [ -n "$S2B_PAQUET" ]; then rm -rf /work/reelcortex && $PY -c "import sys, zipfile; z = zipfile.ZipFile(sys.argv[1]); [z.extract(n, '/work') for n in z.namelist() if n.startswith('reelcortex/')]" "$S2B_PAQUET" || exit 3; echo "S2B_PAQUET_TESTE: $S2B_PAQUET"; fi
if [ -f /ref/conftest.py ]; then cp /ref/conftest.py /work/conftest.py; else rm -f /work/conftest.py; fi
cd /work
REF=$(cd /ref && find tests -name 'test_*.py' 2>/dev/null | sort)
NOUV=$(find tests -name 'test_*.py' 2>/dev/null | sort | while read f; do [ -f "/ref/$f" ] || echo "$f"; done)
echo "S2B_REFERENCE_DEBUT"
$PY -m pytest $OPT $CFG --rootdir /work $REF; R=$?
echo "S2B_REFERENCE_CODE: $R"
N=0
if [ -n "$NOUV" ]; then echo "S2B_NOUVEAUX_DEBUT"; $PY -m pytest $OPT $CFG --rootdir /work $NOUV; N=$?; fi
echo "S2B_NOUVEAUX_CODE: $N"
exit $(( R != 0 || N != 0 ))
"""


def commande_tests(exe: str, image: str, fige: Path, base: Path, nom: str, paquet: Path | None = None) -> list[str]:
    """`paquet` (roue construite par commande_paquets) : les tests portent sur SON contenu, pas sur les sources."""
    extra = [*_montage(paquet.parent, "/paquet", True), "-e", f"S2B_PAQUET=/paquet/{paquet.name}"] if paquet else []
    return [exe, "run", "--rm", "--name", nom, *LIMITES, *ENV_CONTENEUR, *_montage(fige, "/src", True),
            *_montage(base, "/ref", True), *extra, "-w", "/work", image, "sh", "-c", SCRIPT_TESTS]


# Paquets (roues) de la mutation et de la version d'avant, construits sans réseau, sans dépendances, une seule fois.
SCRIPT_PAQUETS = (
    "mkdir -p /out/mutation /out/origine /tmp/m /tmp/o && cp -r /src/. /tmp/m/ && cp -r /ref/. /tmp/o/ && "
    "/venv/bin/python -m pip wheel -q --no-deps --no-build-isolation --no-index --disable-pip-version-check "
    "-w /out/mutation /tmp/m && "
    "/venv/bin/python -m pip wheel -q --no-deps --no-build-isolation --no-index --disable-pip-version-check "
    "-w /out/origine /tmp/o"
)


def commande_paquets(exe: str, image: str, fige: Path, base: Path, sortie: Path, nom: str) -> list[str]:
    return [exe, "run", "--rm", "--name", nom, *LIMITES, *ENV_CONTENEUR, *_montage(fige, "/src", True),
            *_montage(base, "/ref", True), *_montage(sortie, "/out", False), "-w", "/tmp", image,
            "sh", "-c", SCRIPT_PAQUETS]


# Téléchargement des dépendances ajoutées (DEC-032) : le SEUL conteneur du labo qui a le réseau. Aucun code de la
# mutation n'y entre : seulement une liste d'exigences validée (packaging) et les versions déjà en service. Image
# officielle de Python, pip seul, roues seulement (rien n'est construit ni exécuté), pour la plateforme de l'hôte.
LIMITES_RESEAU = [x for i, x in enumerate(LIMITES) if x != "--network" and (i == 0 or LIMITES[i - 1] != "--network")]


def commande_telechargement(exe: str, entree: Path, sortie: Path, nom: str, cible: dict,
                            ca: Path | None = None, depart: str = IMAGE_DEPART) -> list[str]:
    cert = [*_montage(ca.parent, "/ca", True), "-e", f"PIP_CERT=/ca/{ca.name}"] if ca else []
    plateformes = [x for p in cible["plateformes"] for x in ("--platform", p)]
    abis = [x for a in cible["abis"] for x in ("--abi", a)]
    return [exe, "run", "--rm", "--name", nom, *LIMITES_RESEAU, *ENV_CONTENEUR, *cert,
            *_montage(entree, "/in", True), *_montage(sortie, "/out", False), "-w", "/tmp", depart,
            "python", "-m", "pip", "download", "--no-cache-dir", "--disable-pip-version-check", "--progress-bar", "off",
            "--only-binary", ":all:", "--python-version", cible["python"], "--implementation", cible["implementation"],
            *abis, *plateformes, "-r", "/in/exigences.txt", "-c", "/in/contraintes.txt", "-d", "/out"]


# Inventaire de l'image des tests (revue 036 B2) : les paquets ajoutés par la mutation doivent y être, aux versions
# préparées pour l'ordinateur. Sans réseau, rien de monté.
SCRIPT_INVENTAIRE = ("import importlib.metadata as m, json; "
                     "print('S2B_INVENTAIRE ' + json.dumps({(d.metadata['Name'] or '').lower(): d.version "
                     "for d in m.distributions()}))")


def commande_inventaire(exe: str, image: str, nom: str) -> list[str]:
    return [exe, "run", "--rm", "--name", nom, *LIMITES, *ENV_CONTENEUR, image, "/venv/bin/python", "-c",
            SCRIPT_INVENTAIRE]


def executer_borne(exe: str, cmd: list[str], nom: str, delai: float, executer) -> subprocess.CompletedProcess:
    """Lance le conteneur; au délai dépassé, il est détruit (pas seulement le client)."""
    try:
        return executer(cmd, delai)
    except subprocess.TimeoutExpired:
        try:
            executer([exe, "rm", "-f", nom], 60)
        except Exception:  # noqa: BLE001
            pass
        raise


def detail_image(exe: str, image: str, executer) -> str:
    try:
        r = executer([exe, "image", "inspect", "--format", "{{.Id}}", image], 60)
        return (r.stdout or "").strip()[:80] if r.returncode == 0 else ""
    except Exception:  # noqa: BLE001
        return ""
