"""TASK-142 et 143 : le téléphone en mode avion, dans un vrai navigateur (Chrome ou Chromium, taille Android).

Ce qu'OWNER a vécu le 2026-12-31 : sans réseau, chercher ne faisait rien et aucune fiche ne s'ouvrait, parce que la copie ne
s'était jamais faite, sans le dire. Données synthétiques seulement."""
from __future__ import annotations

import base64
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from tests.test_appareils import Appareil, _jeton_navigateur

WEB = Path(__file__).resolve().parents[1] / "reelcortex" / "web"
IMAGE = base64.b64decode("UklGRiQAAABXRUJQVlA4IBgAAAAwAQCdASoBAAEAAgA0JaQAA3AA/vuUAAA=")  # un point blanc


# ------------------------------------------------------------------------------- ce que l'ordinateur annonce (sans navigateur)
def _images(cerveau: Path, combien: int = 3, poids: int = 0) -> None:
    for f in cerveau.glob("0*/fiche-*.md"):
        d = f.parent / "img" / f.stem
        d.mkdir(parents=True, exist_ok=True)
        for i in range(combien):
            (d / f"image-{i}.webp").write_bytes(IMAGE + b"\0" * poids)


def test_la_liste_legere_dit_les_memes_fichiers_sans_lire_les_images(tmp_path, monkeypatch):
    from reelcortex.reseau_local import Reseau
    from tests.aide_cerveau import cerveau_factice

    cfg = cerveau_factice(tmp_path / "cerveau", n=8)
    _images(cfg.cerveau, 2)
    r = Reseau.__new__(Reseau)
    r._sha = {}
    complet = {f["chemin"]: f for f in r.manifeste(cfg)}
    lus = []
    vrai = Path.read_bytes
    monkeypatch.setattr(Path, "read_bytes", lambda self: lus.append(self) or vrai(self))
    leger = r.manifeste_leger(cfg)
    assert {f.suffix for f in lus} == {".md"} and {f["chemin"] for f in leger} == set(complet) and len(leger) == 24  # jamais les images
    assert all(f["taille"] == complet[f["chemin"]]["taille"] and f["version"] and "sha256" not in f for f in leger)
    assert sorted(f["chemin"] for f in leger if f.get("apercu")) == sorted(c for c in complet if c.endswith("image-0.webp"))
    une = next(f for f in leger if f["chemin"].endswith(".md"))
    (cfg.cerveau / une["chemin"]).write_text("changée et plus longue " * 40, encoding="utf-8")
    assert next(f for f in r.manifeste_leger(cfg) if f["chemin"] == une["chemin"])["version"] != une["version"]


def test_la_liste_legere_respecte_les_droits_et_ne_sort_pas_du_cerveau(tmp_path):
    from reelcortex.reseau_local import Reseau
    from tests.aide_cerveau import cerveau_factice

    cfg = cerveau_factice(tmp_path / "cerveau", n=8)
    _images(cfg.cerveau, 1)
    r = Reseau.__new__(Reseau)
    seules = r.manifeste_leger(cfg, lambda rel: rel.startswith("01_"))
    assert len(seules) == 4 and all(f["chemin"].startswith("01_") for f in seules)
    dehors = tmp_path / "prive"
    dehors.mkdir()
    (dehors / "secret.webp").write_bytes(IMAGE)
    f = next(cfg.cerveau.glob("02_*/fiche-*.md"))
    shutil.rmtree(f.parent / "img" / f.stem)
    try:
        (f.parent / "img" / f.stem).symlink_to(dehors, target_is_directory=True)
    except OSError:
        pytest.skip("liens symboliques non permis sur cet ordinateur")
    assert not [x for x in r.manifeste_leger(cfg) if "secret" in x["chemin"]]


def test_tout_ce_que_l_atlas_charge_est_pris_d_avance():
    """Sans réseau, un fichier oublié ici, et l'Atlas ne s'ouvre plus."""
    js = (WEB / "telephone_copie.js").read_text(encoding="utf-8")
    pris = set(re.findall(r"'([^']+)'", js.split("const ATLAS = [", 1)[1].split("]", 1)[0]))
    voulus, a_lire = set(), ["atlas_diorama.js"]
    while a_lire:
        nom = a_lire.pop()
        if nom in voulus:
            continue
        voulus.add(nom)
        code = (WEB / nom).read_text(encoding="utf-8")
        a_lire += [n for n in re.findall(r"""(?:from\s+|import\(\s*|import\s+)['"](?:\./|/web/)([\w-]+\.js)""", code)]
        voulus |= set(re.findall(r"/web/([\w-]+\.webp)", code))
    page = (WEB / "index.html").read_text(encoding="utf-8")
    assert not [n for n in voulus if n not in pris and f"/web/{n}" not in page]
    assert all((WEB / n).is_file() for n in pris)


# ------------------------------------------------------------------------------- dans le navigateur
CHROME = os.environ.get("S2B_CHROME") or next((c for c in map(shutil.which, ("google-chrome", "chromium", "chromium-browser", "chrome")) if c), None)
try:
    from playwright import sync_api
except ImportError:
    sync_api = None
navigateur_requis = pytest.mark.skipif(not (CHROME and sync_api), reason="Playwright ou Chrome absent")


@pytest.fixture(scope="module")
def navigateur():
    with sync_api.sync_playwright() as p:
        b = p.chromium.launch(executable_path=CHROME, args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-certificate-errors", "--no-sandbox"])
        yield b
        b.close()


@pytest.fixture
def mere(tmp_path, navigateur):
    a = Appareil(tmp_path / "mere", "PC-maison", n=12)
    _images(a.cerveau, 3, poids=20000)
    yield a
    for c in list(navigateur.contexts):
        c.close()
    a.fermer()


def _telephone(navigateur, mere, accueil="graphe", avant=None, largeur=412, hauteur=860):
    c = navigateur.new_context(viewport={"width": largeur, "height": hauteur}, is_mobile=True, has_touch=True, ignore_https_errors=True, locale="fr-CA", service_workers="allow")
    base = f"https://127.0.0.1:{mere.port_lan}/"
    c.add_cookies([{"name": "s2b_jeton", "value": _jeton_navigateur(mere), "url": base, "secure": True, "httpOnly": True, "sameSite": "Strict"}])
    c.add_init_script(f"try {{ localStorage.setItem('s2b-ecran-accueil', '{accueil}'); localStorage.setItem('s2b-ouverture', 'non'); }} catch {{}}")
    if avant:
        c.add_init_script(avant)
    g = c.new_page()
    g.erreurs = []
    g.on("pageerror", lambda e: g.erreurs.append(str(e)))
    g.goto(base + "?ouverture=0", wait_until="domcontentloaded")
    g.evaluate("navigator.serviceWorker.ready.then(() => 1)")
    g.reload(wait_until="domcontentloaded")  # la page est maintenant servie sous le service worker
    _attendre(g, "!!(window.S2B && window.S2B.donnees && window.S2B.donnees() && window.S2BTelephone)")
    return g


def _attendre(g, expression, secondes=40):
    for _ in range(secondes * 5):
        if g.evaluate(expression):
            return
        g.wait_for_timeout(200)
    raise AssertionError(f"jamais vrai : {expression} ; {g.evaluate('window.S2BTelephone && JSON.stringify(S2BTelephone.etat())')}")


def _gardes(g):
    return g.evaluate("""async () => { if (!await caches.has('s2b-copie-v1')) return { fiches: 0, images: 0 };
      const u = (await (await caches.open('s2b-copie-v1')).keys()).map((r) => r.url);
      return { fiches: u.filter((x) => x.includes('/api/fiche?')).length, images: u.filter((x) => x.includes('/api/image?')).length }; }""")


def _avion(g, mere):
    mere.p.kill()
    mere.p.wait(10)
    g.context.set_offline(True)
    g.goto(g.url.split("?")[0], wait_until="domcontentloaded")
    _attendre(g, "!!(window.S2B && window.S2B.donnees && window.S2B.donnees())")


@navigateur_requis
def test_rien_n_est_copie_sans_un_oui_et_la_taille_est_dite_avant(navigateur, mere):
    g = _telephone(navigateur, mere)
    g.evaluate("S2BTelephone.synchroniser(false)")
    assert _gardes(g) == {"fiches": 0, "images": 0}
    assert g.locator("#pastille-telephone").text_content().strip() == "Pas de copie"  # jamais « Copie » quand il n'y a rien
    g.locator("#pastille-telephone").click()
    _attendre(g, "document.querySelector('#copie-telephone .bouton.vert').textContent.startsWith('Copier (')")
    texte = g.inner_text("#copie-telephone")
    assert "12 fiches, 12 images" in texte and "12 fiches, 36 images" in texte and "Stockage" in texte
    leger, tout = g.evaluate("[S2BTelephone.etat().plan.leger, S2BTelephone.etat().plan.tout]")
    assert tout - leger >= 24 * 20000 and re.search(r"Copier \(\d[\d,.]* Mo\)", texte.replace("\u00a0", " ").replace("\u202f", " "))
    assert _gardes(g)["fiches"] == 0  # regarder la taille ne copie toujours rien
    g.locator("#copie-telephone .bouton.vert").click()
    _attendre(g, "S2BTelephone.complete()")
    assert _gardes(g) == {"fiches": 12, "images": 12}
    _attendre(g, "document.querySelector('#pastille-telephone').textContent.trim() === 'Copie'")
    _attendre(g, "document.querySelector('#copie-titre').textContent === '✓ Tes fiches sont sur ce téléphone'")
    fini = g.inner_text("#copie-telephone")  # TASK-146 : à la fin, la fenêtre le dit, et ne repropose pas de choisir
    assert "Tout est à jour" in fini and "mode avion" in fini and not g.locator(".copie-choix").is_visible()
    demandes = []
    g.on("request", lambda q: demandes.append(q.url))
    g.evaluate("""() => { window.__vu = []; const t = document.querySelector('#copie-telephone'); new MutationObserver(() => window.__vu.push(t.querySelector('.copie-barre').hidden ? 'calme' : 'barre')).observe(t, { subtree: true, childList: true, characterData: true, attributes: true }); }""")
    g.locator("#copie-telephone button", has_text="Vérifier les nouveautés").click()
    _attendre(g, "!S2BTelephone.etat().enCours")
    g.wait_for_timeout(300)
    assert "barre" not in g.evaluate("window.__vu") and "Tout est à jour" in g.inner_text("#copie-telephone")  # rien de neuf : pas de fausse copie
    assert not [u for u in demandes if "/api/fiche?" in u or "/api/image?" in u]
    assert not g.erreurs


@navigateur_requis
def test_mode_avion_chercher_lire_et_ouvrir_l_atlas(navigateur, mere):
    g = _telephone(navigateur, mere)
    g.evaluate("S2BTelephone.choisir('leger')")
    _attendre(g, "S2BTelephone.complete()")
    _avion(g, mere)
    _attendre(g, "document.querySelector('#pastille-telephone').textContent.trim() === 'Hors ligne'")
    champ = g.locator("#recherche")
    g.locator("#chercher-devant").click()
    champ.fill("poulet")  # une seule fiche le dit : elle s'ouvre tout de suite
    champ.press("Enter")
    _attendre(g, "document.querySelector('#panneau-fiche').classList.contains('ouvert') && /poulet/.test(document.querySelector('#panneau-fiche').textContent)")
    champ.fill("essentiel")  # écrit seulement dans le texte des fiches, pas dans leur titre
    champ.press("Enter")
    _attendre(g, "document.querySelector('#panneau-resultats').classList.contains('ouvert')")
    n = g.evaluate("fetch('/api/chercher?q=essentiel&n=50').then((r) => r.json()).then((d) => [d.hors_ligne, d.resultats.length])")
    assert n == [True, 12]
    un = g.evaluate("S2B.donnees().neurones[0]")
    g.evaluate("(c) => S2B.ouvrirFiche(c)", un["id"])
    _attendre(g, "document.querySelector('#panneau-fiche').classList.contains('ouvert') && document.querySelector('#panneau-fiche .contenu').textContent.includes('Un point.')")
    g.evaluate("S2BAtlas.ouvrir()")
    _attendre(g, "document.body.className.includes('atlas')")
    assert not g.erreurs, g.erreurs


@navigateur_requis
def test_sans_copie_en_avion_la_personne_sait_pourquoi(navigateur, mere):
    g = _telephone(navigateur, mere)
    un = g.evaluate("S2B.donnees().neurones[0].id")
    mere.p.kill()
    mere.p.wait(10)
    g.context.set_offline(True)
    g.evaluate("(c) => S2B.ouvrirFiche(c)", un)
    _attendre(g, "document.body.textContent.includes('cette fiche n’est pas copiée sur ce téléphone')")
    g.locator("#chercher-devant").click()
    g.locator("#recherche").fill("poulet")
    g.locator("#recherche").press("Enter")
    _attendre(g, "/dans les titres/.test(document.querySelector('#compteur-recherche').textContent)")


@navigateur_requis
def test_plus_de_place_s_arrete_proprement_et_le_dit(navigateur, mere):
    g = _telephone(navigateur, mere, avant="""(() => { const vrai = Cache.prototype.put; let n = 0; window.__place = 6;
      Cache.prototype.put = function (q, r) { if (String(q.url || q).includes('/api/fiche?') && ++n > window.__place) return Promise.reject(new DOMException('plein', 'QuotaExceededError')); return vrai.call(this, q, r); }; })();""")
    g.evaluate("S2BTelephone.choisir('leger')")
    _attendre(g, "!S2BTelephone.etat().enCours")
    e = g.evaluate("S2BTelephone.etat()")
    assert "Plus assez de place" in e["erreur"] and not e["complete"] and _gardes(g)["fiches"] == 6
    assert g.locator("#pastille-telephone").text_content().strip() == "Incomplète"
    g.evaluate("window.__place = 1e9")  # de la place est revenue : la copie finit, sans tout refaire
    g.evaluate("S2BTelephone.synchroniser(true)")
    _attendre(g, "S2BTelephone.complete()")
    assert _gardes(g)["fiches"] == 12


@navigateur_requis
def test_choisir_moins_rend_la_place_et_effacer_enleve_tout(navigateur, mere):
    g = _telephone(navigateur, mere)
    g.evaluate("S2BTelephone.choisir('tout')")
    _attendre(g, "S2BTelephone.complete()")
    assert _gardes(g) == {"fiches": 12, "images": 36}
    g.evaluate("S2BTelephone.choisir('leger')")
    _attendre(g, "!S2BTelephone.etat().enCours")
    assert _gardes(g) == {"fiches": 12, "images": 12}
    g.locator("#pastille-telephone").click()
    g.locator("#copie-telephone button", has_text="Changer ou effacer").click()
    assert g.locator(".copie-choix").is_visible()
    g.locator("#copie-telephone button", has_text="Effacer la copie").click()
    g.locator(".question button", has_text="Annuler").click()  # un doigt qui glisse n'efface rien
    assert _gardes(g)["fiches"] == 12
    g.locator("#copie-telephone button", has_text="Effacer la copie").click()
    g.locator(".question button", has_text="Effacer la copie").click()
    _attendre(g, "document.querySelector('#pastille-telephone').textContent.trim() === 'Pas de copie'")
    assert _gardes(g) == {"fiches": 0, "images": 0} and g.evaluate("S2BTelephone.etat().choix") == "non"
    g.evaluate("S2BTelephone.synchroniser(false)")  # et elle ne revient pas toute seule
    assert _gardes(g)["fiches"] == 0


@navigateur_requis
def test_une_fiche_changee_est_recopiee_et_le_droit_retire_efface(navigateur, mere):
    g = _telephone(navigateur, mere)
    g.evaluate("S2BTelephone.choisir('leger')")
    _attendre(g, "S2BTelephone.complete()")
    un = g.evaluate("S2B.donnees().neurones[0].id")
    f = mere.cerveau / un
    f.write_text(f.read_text(encoding="utf-8") + "- Une ligne ajoutée ensuite.\n", encoding="utf-8")
    demandes = []
    g.on("request", lambda r: demandes.append(r.url))
    g.evaluate("S2BTelephone.synchroniser(false)")  # la mise à jour automatique : seulement ce qui a changé
    _attendre(g, "!S2BTelephone.etat().enCours")
    assert len([u for u in demandes if "/api/fiche?" in u]) == 1 and not [u for u in demandes if "/api/image?" in u]
    assert "ajoutée ensuite" in g.evaluate("(c) => caches.match('/api/fiche?chemin=' + encodeURIComponent(c)).then((r) => r.json()).then((d) => d.markdown)", un)
    jum = mere.etat()["jumeles"][0]
    mere.local("POST", "/api/appareils/droits", {"id": jum["id"], "droits": dict(jum["droits"], copie=False)})
    g.evaluate("S2BTelephone.synchroniser(true)")  # même demandée à la main, juste après une copie réussie
    assert _gardes(g) == {"fiches": 0, "images": 0}


@navigateur_requis
def test_chercher_est_devant_et_ne_cache_rien(navigateur, mere):
    g = _telephone(navigateur, mere, accueil="cerveau")
    _attendre(g, "!!document.querySelector('.c3d-option') && document.querySelector('#chercher-devant').getBoundingClientRect().width > 0")
    for largeur, hauteur in ((412, 860), (390, 664), (360, 640), (320, 568), (780, 360)):
        g.set_viewport_size({"width": largeur, "height": hauteur})
        g.wait_for_timeout(1500)
        mesure = g.evaluate("""() => { const b = (e) => e.getBoundingClientRect(), c = b(document.querySelector('#chercher-devant'));
          const vus = [...document.querySelectorAll('.c3d-option svg, .bouton-plein, .barre, .bouton-menu')].filter((e) => b(e).width && getComputedStyle(e).visibility !== 'hidden').map((e) => [e.className.baseVal || e.className, b(e)]);
          for (const e of document.querySelectorAll('.c3d-option')) { const r = document.createRange(); r.selectNodeContents(e); for (const q of r.getClientRects()) if (q.width && q.width < 90) vus.push([e.textContent, q]); }  // le mot lui-même, pas sa boîte vide
          return { trop: vus.filter(([, r]) => r.left < c.right - 1 && r.right > c.left + 1 && r.top < c.bottom - 1 && r.bottom > c.top + 1).map(([n]) => n),
            haut: c.height, large: c.width, dedans: c.left >= 0 && c.right <= innerWidth && c.bottom <= innerHeight }; }""")
        assert not mesure["trop"] and mesure["dedans"] and min(mesure["haut"], mesure["large"]) >= 44, (largeur, mesure)
    g.locator("#chercher-devant").click()
    assert g.evaluate("document.activeElement.id") == "recherche"


# ------------------------------------------------------------------------------- un vrai téléphone est sévère (TASK-146)
def _severe(p, mere, dossier, reconnu):
    """Chrome sans passe-droit : le certificat de l'ordinateur est inconnu, sauf si on l'installe comme sur un téléphone."""
    maison = dossier / "maison"
    nss = maison / ".pki" / "nssdb"
    if not nss.exists():
        nss.mkdir(parents=True)
        subprocess.run(["certutil", "-d", f"sql:{nss}", "-N", "--empty-password"], check=True)
    if reconnu:
        (maison / "ac.pem").write_bytes(mere.lan("GET", "/certificat.pem", brut=True)[1])
        subprocess.run(["certutil", "-d", f"sql:{nss}", "-A", "-t", "C,,", "-n", "s2b", "-i", str(maison / "ac.pem")], check=True)
    c = p.chromium.launch_persistent_context(
        str(maison / "profil"), executable_path=CHROME, headless=True, viewport={"width": 390, "height": 800}, is_mobile=True, has_touch=True, locale="fr-CA",
        args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--no-sandbox", "--no-proxy-server"],
        env={**os.environ, "HOME": str(maison)}, ignore_default_args=["--ignore-certificate-errors"])
    c.add_init_script("try { localStorage.setItem('s2b-ecran-accueil', 'graphe'); localStorage.setItem('s2b-ouverture', 'non'); } catch {}")
    return c


@navigateur_requis
@pytest.mark.skipif(not shutil.which("certutil"), reason="certutil absent (libnss3-tools)")
def test_certificat_inconnu_l_etape_est_dite_et_une_fois_faite_tout_s_ouvre(navigateur, mere, tmp_path):
    """OWNER, 2026-12-31, sur son vrai Android : « Copie » affiché, mais aucune fiche ne s'ouvrait en mode avion et la page rouvrait blanche.
    Android refuse sw.js tant qu'il ne reconnaît pas le certificat. Les autres essais d'ici l'acceptaient d'office et ne pouvaient pas le voir."""
    p = navigateur.browser_type
    base = f"https://127.0.0.1:{mere.port_lan}/"
    jeton = {"name": "s2b_jeton", "value": _jeton_navigateur(mere), "url": base, "secure": True, "httpOnly": True, "sameSite": "Strict"}
    pret = "!!(window.S2B && window.S2B.donnees && window.S2B.donnees() && window.S2BTelephone)"

    class P:
        chromium = p
    c = _severe(P, mere, tmp_path, reconnu=False)
    try:
        c.add_cookies([jeton])
        g = c.pages[0]
        with pytest.raises(sync_api.Error, match="ERR_CERT_AUTHORITY_INVALID"):
            g.goto(base, wait_until="domcontentloaded")
        g.wait_for_timeout(800)
        g.keyboard.type("thisisunsafe", delay=40)  # « Continuer quand même »
        g.wait_for_url(base)
        _attendre(g, pret)
        _attendre(g, "S2BTelephone.etat().confiance === false")
        g.evaluate("S2BTelephone.choisir('leger')")
        assert _gardes(g)["fiches"] == 0  # une copie qui ne s'ouvrirait jamais n'est pas faite
        assert g.locator("#pastille-telephone").text_content().strip() == "À terminer"
        g.locator("#pastille-telephone").click()
        g.locator(".copie-autrement summary").click()  # sans Tailscale (TASK-147) : le certificat à la main reste possible
        texte = g.inner_text("#copie-telephone")
        assert "Une étape avant le mode avion" in texte and "certificat CA" in texte and not g.locator(".copie-choix").is_visible()
        assert g.locator(".copie-etapes a").get_attribute("href") == "/certificat.crt"
        g.locator("#copie-telephone button", has_text="Vérifier").click()
        _attendre(g, "document.querySelector('.copie-avis').textContent.startsWith('Pas encore prêt')")
    finally:
        c.close()
    c = _severe(P, mere, tmp_path, reconnu=True)
    try:
        c.add_cookies([jeton])
        g = c.pages[0]
        g.goto(base, wait_until="domcontentloaded")  # plus aucun avertissement
        _attendre(g, pret)
        _attendre(g, "S2BTelephone.etat().confiance === true")
        g.evaluate("S2BTelephone.synchroniser(false)")
        _attendre(g, "S2BTelephone.complete()")
        mere.p.kill()
        mere.p.wait(10)
        c.set_offline(True)
        g.goto(base, wait_until="domcontentloaded")  # rouvert en mode avion
        _attendre(g, pret)
        g.evaluate("S2B.ouvrirFiche(S2B.donnees().neurones[0].id)")
        _attendre(g, "document.querySelector('#panneau-fiche .contenu').textContent.includes('Un point.')")
    finally:
        c.close()
