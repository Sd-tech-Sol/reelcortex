"""Essai manuel TASK-091 (hors pytest : demande Playwright et Chromium) : un téléphone Android simulé (Chromium mobile)
jumelé à une mère de démonstration garde sa copie, la lit mère éteinte (graphe, fiche, recherche), garde les liens
envoyés et partagés, les envoie au retour, puis efface sa copie quand la mère retire le droit de copie.
Lancer : python tests/manuel_telephone_hors_ligne.py  (S2B_PY = interpréteur qui a les dépendances de reelcortex).
Données synthétiques seulement; captures dans le dossier temporaire affiché."""
import json, os, socket, ssl, subprocess, sys, time, urllib.request, urllib.parse, asyncio, shutil, tempfile
from pathlib import Path
from playwright.async_api import async_playwright
DEPOT = Path(__file__).resolve().parents[1]; PY = os.environ.get("S2B_PY", sys.executable)
TMP = Path(tempfile.mkdtemp(prefix="s2b-tel-")); R = TMP / "mere"; R.mkdir()
print("captures et journal :", TMP)
def port():
    with socket.socket() as s: s.bind(("127.0.0.1", 0)); return s.getsockname()[1]
P, PL = port(), port()
env = dict(os.environ, PYTHONUNBUFFERED="1", RACINE=str(R), PORT=str(P), PORT_LAN=str(PL), NOM="PC-maison", ACTIF="1", N="12", S2B_LANGUE="fr")
def lancer():
    p = subprocess.Popen([PY, str(DEPOT / "tests/aide_appareils.py")], env=env, cwd=DEPOT, stdout=open(TMP / "mere.log", "a"), stderr=subprocess.STDOUT)
    for _ in range(200):
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{P}/api/appareils", timeout=2); 
            ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
            urllib.request.urlopen(f"https://127.0.0.1:{PL}/api/appareil", context=ctx, timeout=2); return p
        except Exception as e: derniere = repr(e)[:200]; time.sleep(0.15)
    raise SystemExit("mère pas prête : " + str(p.poll()) + " " + derniere)
def local(m, chemin, corps=None):
    req = urllib.request.Request(f"http://127.0.0.1:{P}{chemin}", data=json.dumps(corps or {}).encode() if m == "POST" else None, method=m,
                                 headers={"X-S2B": "1", "Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=20).read() or b"{}")
mere = lancer()
code = local("POST", "/api/appareils/code")["code"]
ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
req = urllib.request.Request(f"https://127.0.0.1:{PL}/api/jumeler", data=json.dumps({"code": code, "nom": "Android test"}).encode(), method="POST",
                             headers={"X-S2B": "1", "Content-Type": "application/json"})
with urllib.request.urlopen(req, context=ctx) as r:
    jeton = r.headers["set-cookie"].split("s2b_jeton=")[1].split(";")[0]
nb_fiches = len(local("GET", "/api/graphe")["neurones"])
print("mère prête, fiches :", nb_fiches)

async def attendre(pg, expr, delai=60):
    for _ in range(int(delai * 4)):
        if await pg.evaluate(expr): return
        await asyncio.sleep(0.25)
    raise SystemExit("délai dépassé : " + expr)

async def main():
    global mere
    res = {}
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=["--ignore-certificate-errors", "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
        c = await b.new_context(ignore_https_errors=True, viewport={"width": 412, "height": 860}, is_mobile=True, has_touch=True, device_scale_factor=2, locale="fr-CA")
        await c.add_cookies([{"name": "s2b_jeton", "value": jeton, "domain": "127.0.0.1", "path": "/", "secure": True, "httpOnly": True}])
        pg = await c.new_page(); erreurs = []
        pg.on("pageerror", lambda e: erreurs.append(str(e)[:200]))
        base = f"https://127.0.0.1:{PL}/"
        await pg.goto(base, wait_until="domcontentloaded")
        await pg.evaluate("navigator.serviceWorker.ready.then(() => 1)")
        await pg.reload(wait_until="domcontentloaded")  # page maintenant servie sous le service worker
        await pg.evaluate("S2BTelephone.choisir('leger')")  # depuis TASK-142, rien n'est copié sans un oui
        await attendre(pg, "S2BTelephone.complete()")
        res["copie"] = await pg.evaluate("""async () => { const k = await caches.open('s2b-copie-v1'); const cles = await k.keys();
            return { fiches: cles.filter(r => r.url.includes('/api/fiche?')).length, graphe: cles.some(r => r.url.endsWith('/api/graphe')),
                     pastille: document.querySelector('#pastille-telephone span').textContent }; }""")
        await pg.screenshot(path=str(TMP) + "/1_en_ligne.jpg", type="jpeg", quality=80)
        # --- la mère s'éteint
        mere.kill(); mere.wait(10); print("mère éteinte", flush=True)
        await pg.reload(wait_until="domcontentloaded")
        await pg.wait_for_timeout(9000)
        g = await pg.evaluate("fetch('/api/graphe').then(r => r.json()).then(d => d.neurones.map(n => n.id))")
        un = g[0]
        res["hors_ligne"] = await pg.evaluate("""async (un) => {
            const f = await fetch('/api/fiche?chemin=' + encodeURIComponent(un)).then(r => r.json());
            const mot = (f.entete.titre || '').split(/\\s+/).find(m => m.length > 4) || 'a';
            const s = await fetch('/api/chercher?q=' + encodeURIComponent(mot)).then(r => r.json());
            const e = await window.S2BTelephone.envoyerLien('https://www.tiktok.com/@demo/video/7000000000000000042');
            return { fiche: !!f.markdown, mot, recherche: s.resultats.length, hors: !!s.hors_ligne, envoi: e,
                     pastille: document.querySelector('#pastille-telephone span').textContent }; }""", un)
        res["graphe_hors_ligne"] = len(g)
        await pg.screenshot(path=str(TMP) + "/2_hors_ligne.jpg", type="jpeg", quality=80)
        await pg.click("#pastille-telephone"); await pg.wait_for_timeout(500)
        await pg.screenshot(path=str(TMP) + "/3_panneau.jpg", type="jpeg", quality=80)
        await pg.locator("#copie-telephone button", has_text="Fermer").click()
        # --- partage Android hors ligne
        await pg.goto(base + "partager?url=" + urllib.parse.quote("https://www.tiktok.com/@demo/video/7000000000000000043"), wait_until="domcontentloaded")
        await pg.wait_for_timeout(3000)
        res["partage"] = await pg.evaluate("({ msg: document.querySelector('#msg').textContent, attente: JSON.parse(localStorage.getItem('s2b-liens-attente')).length })")
        await pg.screenshot(path=str(TMP) + "/4_partage.jpg", type="jpeg", quality=80)
        # --- la mère revient, avec une fiche de plus
        print("relance", flush=True); mere = lancer(); print("relancée", flush=True)
        await pg.goto(base, wait_until="domcontentloaded")
        await attendre(pg, "JSON.parse(localStorage.getItem('s2b-liens-attente') || '[]').length === 0")
        await pg.wait_for_timeout(2000)
        file = local("GET", "/api/file")
        res["retour"] = {"file": [e["source"] for e in file.get("elements", [])], "pastille": await pg.evaluate("document.querySelector('#pastille-telephone span').textContent")}
        await pg.screenshot(path=str(TMP) + "/5_retour.jpg", type="jpeg", quality=80)
        # --- la mère retire le droit de copie à ce téléphone : la copie s'efface
        jum = [j for j in local("GET", "/api/appareils")["jumeles"] if j.get("nom") == "Android test"][0]
        d = dict(jum.get("droits") or {"categories": "toutes", "envoyer": True, "copie": True, "internet": False}); d["copie"] = False
        local("POST", "/api/appareils/droits", {"id": jum["id"], "droits": d})
        await pg.evaluate("window.S2BTelephone.synchroniser(true)")
        res["copie_retiree"] = await pg.evaluate("caches.has('s2b-copie-v1').then(h => ({ cache: h, sha: localStorage.getItem('s2b-copie-sha') }))")
        res["erreurs"] = erreurs
        await b.close()
    print(json.dumps(res, ensure_ascii=False, indent=1))
try:
    asyncio.run(main())
finally:
    mere.terminate()
