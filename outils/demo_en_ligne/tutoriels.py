"""Build the public, bilingual video gallery from the reviewed release ZIP."""
from pathlib import Path
import argparse, hashlib, html, json, re, shutil, zipfile

PUBLIC = 'https://sd-tech-sol.github.io/reelcortex/'
DOWNLOADS = {2: 'https://github.com/Sd-tech-Sol/reelcortex/releases/download/tutorials-v2/ReelCortex-Tutoriels.zip',
             4: 'https://github.com/Sd-tech-Sol/reelcortex/releases/download/tutorials-v2/ReelCortex-Tutoriels-v4.zip'}
# v4 (TASK-092) : 18 guides filmés en mouvement sur l'accueil du cerveau 3D; remplace la v2 (22 guides, ancien accueil).
# TASK-099 : numérotés 01 à 18 dans l'ordre du parcours (OWNER : « pourquoi c'est pas en ordre… 01, 18, 02, 04 »)
COURSE_V4 = (
    ('start','Start here','Pour commencer','The brain, your first note and how to find it again.','Le cerveau, ta première fiche et comment la retrouver.', (
        (1,'Meet the brain','Découvrir le cerveau'), (2,'Get started','Premiers pas'),
        (3,'From a link to a note','Du lien à la fiche'), (4,'Browse and find your notes','Parcourir et retrouver tes fiches'))),
    ('learn','Learn from your videos','Apprendre de tes vidéos','Sort big lists, run the queue day and night, and keep useful prompts.','Trie les grandes listes, fais tourner la file jour et nuit, garde les prompts utiles.', (
        (5,'Sort videos before learning','Trier les vidéos avant d’apprendre'), (6,'The learning queue, day and night','La file d’apprentissage, jour et nuit'),
        (7,'Fix input errors and avoid duplicates','Corriger les erreurs et éviter les doublons'), (8,'Use the AI toolbox','Utiliser la boîte à outils IA'),
        (9,'Let ReelCortex learn a topic','Faire apprendre un sujet à ReelCortex'))),
    ('brain','Make the brain yours','Ton cerveau à ta façon','Organize, change the look, watch it move and explore it as stars.','Organise, change l’apparence, regarde-le bouger et explore-le en étoiles.', (
        (10,'Organize notes and topics','Organiser les fiches et les sujets'), (11,'Change the look','Changer l’apparence'),
        (12,'Screensaver and music','La veille et la musique'), (13,'Explore the Atlas','Explorer l’Atlas'),
        (14,'Preview and undo a mutation','Prévisualiser et annuler une mutation'))),
    ('devices','Your computers, phone and files','Tes ordis, ton téléphone et tes fichiers','Use the same brain everywhere, and keep your notes as your own files.','Le même cerveau partout, et tes fiches comme de vrais fichiers à toi.', (
        (15,'Use the same brain on a second computer','Le même cerveau sur un 2e ordinateur'), (16,'Your phone, even offline','Ton téléphone, même hors ligne'),
        (17,'Your notes are files you own','Tes fiches sont des fichiers à toi'), (18,'Start a new brain or project','Créer un nouveau cerveau ou projet'))),
)
# archive v4 d'avant TASK-099 (sans « numerotation ») : mêmes guides, numéros de tournage
TOURNAGE = (1, 18, 2, 4, 3, 5, 10, 14, 15, 6, 7, 8, 9, 17, 11, 12, 13, 16)
COURSE_V4_TOURNAGE = tuple((a, b, c, d, f, tuple((TOURNAGE[n - 1], t1, t2) for n, t1, t2 in g)) for a, b, c, d, f, g in COURSE_V4)
COURSE = (
    ('start','Start here','Pour commencer','Install later or follow the workflow right now.','Commence par un exemple ou découvre l’installation.', (
        (1,'From a link to a note','Du lien à la fiche'), (2,'Sort videos quickly','Trier rapidement les vidéos'),
        (3,'Browse your notes and open one','Parcourir tes fiches et en ouvrir une'), (4,'Get started on Windows','Premiers pas sous Windows'),
        (5,'Manage the learning queue','Gérer la file d’apprentissage'))),
    ('graph','Explore and customize the graph','Explorer et personnaliser le graphe','Find your way around, organize your notes and make the graph yours.','Repère-toi, organise tes fiches et personnalise le graphe.', (
        (6,'Navigate the 2D graph','Naviguer dans le graphe 2D'), (7,'Navigate the 3D graph','Naviguer dans le graphe 3D'),
        (8,'Organize notes and categories','Organiser les fiches et les catégories'), (9,'Find a saved note','Retrouver une fiche'),
        (10,'Change the look','Changer le style'), (11,'Shapes and links','Formes des neurones et liens'),
        (12,'Use the full-screen screensaver','Utiliser la veille plein écran'), (13,'Make the graph react to sound','Faire réagir le graphe au son'))),
    ('worlds','Atlas and landscapes','Atlas et paysages','See the same notes as stars, planets and explorable worlds.','Retrouve tes fiches parmi les étoiles, les planètes et les mondes.',(
        (14,'Explore the Atlas','Explorer l’Atlas'),(15,'Land on a planet','Se poser sur une planète'))),
    ('workflow','Use ReelCortex every day','Utiliser ReelCortex au quotidien','Fix an import, pair a phone or organize local Markdown files.','Corrige un import, jumelle ton téléphone ou organise tes fichiers Markdown.',(
        (16,'Fix input errors and avoid duplicates','Corriger les erreurs et éviter les doublons'),(17,'Pair and use a phone','Jumeler et utiliser un téléphone'),
        (18,'Local Markdown and lobes','Markdown local et lobes'))),
    ('advanced','Go further','Aller plus loin','Explore the AI toolbox, topic learning, project templates and visual changes.','Découvre la boîte à outils IA, l’apprentissage par sujet, les modèles et les mutations visuelles.',(
        (19,'Use the AI toolbox','Utiliser la boîte à outils IA'),(20,'Let ReelCortex learn a topic','Faire apprendre un sujet à ReelCortex'),
        (21,'Start a new project','Créer un nouveau projet'),(22,'Preview and undo a mutation','Prévisualiser et annuler une mutation'))),
)
BASE={'trailer',*(f'{n:02d}' for n in range(1,23))}  # v2 : 22 guides, ancien accueil
V4={'trailer',*(f'{n:02d}' for n in range(1,19))}  # v4 : 18 guides filmés en mouvement
SAFE_TEXT=re.compile(r'[/\\]Users[/\\]|[/\\]home[/\\]|[A-Za-z]:\\|(?:github_pat_|ghp_|sk-ant-)[A-Za-z0-9_-]{12,}',re.I)
STAMP=re.compile(r'(?m)^(\d\d:\d\d:\d\d),(\d\d\d)( --> \d\d:\d\d:\d\d),(\d\d\d)(?: *$)')
def e(s): return html.escape(str(s),quote=True)
def length(s):
    n=int(round(float(s)))
    return f'{n//60}:{n%60:02d}'

def build(archive,out,digest):
    with archive.open('rb') as f:actual=hashlib.file_digest(f,'sha256').hexdigest()
    if actual != digest:raise ValueError('The tutorial archive is not the reviewed version')
    media=out/'media'
    media.mkdir(parents=True,exist_ok=True)
    fr=out/'fr'
    fr.mkdir(exist_ok=True)
    with zipfile.ZipFile(archive) as z:
        m=json.loads(z.read('manifest.json'))
        IDS=set(m.get('videos',{}))
        if m.get('schema')!=1 or IDS not in (BASE,V4):raise ValueError('Tutorial manifest mismatch')
        expected={'manifest.json','credits.txt','poster.webp','README.txt'}
        expected|={f'videos/{i}.mp4' for i in IDS}
        expected|={f'subtitles/{i}.{l}.srt' for i in IDS for l in ('fr','en')}
        names=z.namelist()
        if set(names)!=expected or len(names)!=len(expected):raise ValueError('Unexpected media bundle contents')
        for i,entry in m['videos'].items():
            src=f'videos/{i}.mp4'
            if z.getinfo(src).file_size!=entry['bytes'] or not 100_000<entry['bytes']<60_000_000:
                raise ValueError(f'Unexpected size: {i}')
            h=hashlib.sha256()
            with z.open(src) as video,(media/f'{i}.mp4').open('wb') as f:
                while b:=video.read(2**20): h.update(b);f.write(b)
            if h.hexdigest()!=entry['sha256']:raise ValueError(f'Corrupt video: {i}')
            if not 20<float(entry['duration'])<240:raise ValueError(f'Unexpected runtime: {i}')
            for lang in ('en','fr'):
                s=z.read(f'subtitles/{i}.{lang}.srt').decode('utf-8-sig').replace('\r','').strip()
                if SAFE_TEXT.search(s):raise ValueError(f'Sensitive caption metadata: {i}')
                vtt,total=STAMP.subn(r'\1.\2\3.\4',s)
                if not 2<=total<=300:raise ValueError(f'Invalid timecodes: {i}')
                (media/f'{i}.{lang}.vtt').write_text('WEBVTT\n\n'+vtt+'\n',encoding='utf8')
        for f in ('poster.webp','credits.txt'):
            (out/f).write_bytes(z.read(f))
    parcours=m.get('numerotation')=='parcours'
    (out/'index.html').write_text(render(m['videos'],'en',parcours),encoding='utf8')
    (fr/'index.html').write_text(render(m['videos'],'fr',parcours),encoding='utf8')
    print(f'Published-ready gallery: {len(m["videos"])} videos, {2 * len(m["videos"])} caption tracks, English and French.')

def render(videos,lang,parcours=True):
    fr=lang=='fr'; tr=lambda a,b:b if fr else a
    prefix='../' if fr else ''
    root=prefix+'../'
    github='https://github.com/Sd-tech-Sol/reelcortex'
    page=tr('Tutorials','Tutoriels')
    subtitle=tr('Watch in your browser','À regarder dans ton navigateur')
    v4=set(videos)==V4; n=len(videos)-1; DOWNLOAD=DOWNLOADS[4 if v4 else 2]; course=(COURSE_V4 if parcours else COURSE_V4_TOURNAGE) if v4 else COURSE
    intro=tr(f'{n} short guides to turn saved videos into notes and make ReelCortex your own. No installation or account needed.',
        f'{n} guides pour transformer tes vidéos en fiches et personnaliser ReelCortex. Rien à installer et aucun compte requis.')
    secs=round(float(videos['trailer']['duration']))
    version=e(str(videos['trailer'].get('sha256',''))[:10])  # nouvelle image et nouvelle vidéo : le navigateur ne garde pas l'ancienne
    movie=tr(f'ReelCortex in {secs} seconds',f'ReelCortex en {secs} secondes') if secs<75 else tr('Everything ReelCortex can do','Tout ce que ReelCortex peut faire')
    about=tr('English audio · English and French subtitles','Narration anglaise · Sous-titres anglais et français')
    date=length(videos['trailer']['duration'])
    toc=[]; sections=[]; bande=[f'<li><button type="button" class="strip-item" data-strip="trailer"><span class="guide-number">▶</span><span class="strip-name">{movie}</span><small>{date}</small></button></li>']
    for slug,en,fr_title,en_copy,fr_copy,entries in course:
        group=tr(en,fr_title)
        toc.append(f'<a href="#{slug}">{e(group)}</a>')
        cards=[]
        for n,e_title,f_title in entries:
            i=f'{n:02d}'; name=tr(e_title,f_title); dur=length(videos[i]['duration']); vv=e(str(videos[i].get('sha256',''))[:10])  # Python 3.11 : pas de mêmes guillemets dans un f-string
            bande.append(f'<li><button type="button" class="strip-item" data-strip="{i}"><span class="guide-number">{i}</span><span class="strip-name">{e(name)}</span><small>{dur}</small></button></li>')
            cards.append(f'<li><a class="guide-card" id="ep-{i}" href="{prefix}media/{i}.mp4?v={vv}" data-v="{vv}" data-episode="{i}" data-title="{e(name)}" data-time="{dur}">'
                         f'<span class="guide-number">{i}</span><span class="guide-name">{e(name)}</span>'
                         f'<span class="guide-time">{dur}</span></a></li>')
        sections.append(f'<section class="guide-group" id="{slug}" aria-labelledby="{slug}-h">'
          f'<h2 id="{slug}-h">{e(group)}</h2><p>{e(tr(en_copy,fr_copy))}</p><ul class="guide-grid">{"".join(cards)}</ul></section>')
    url=PUBLIC+'tutorials/'+('fr/' if fr else '')
    return f'''<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="default-src 'self'; img-src 'self'; media-src 'self'; script-src 'self'; style-src 'self'; connect-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none'">
<meta name="description" content="{e(intro)}">
<title>{page} · ReelCortex</title>
<link rel="canonical" href="{url}">
<link rel="alternate" hreflang="en" href="{PUBLIC}tutorials/">
<link rel="alternate" hreflang="fr" href="{PUBLIC}tutorials/fr/">
<link rel="icon" href="{root}favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="{root}style.css">
<link rel="stylesheet" href="{prefix}tutorials.css">
<script src="{prefix}viewer.js" defer></script>
</head>
<body class="tutoriels">
<a class="evitement" href="#contenu">{tr('Skip to content','Aller au contenu')}</a>
<header class="entete">
<a class="marque" href="{root}{'?lang=fr' if fr else ''}"><img class="cellule" src="{root}favicon.svg" alt="" width="28" height="28">ReelCortex</a>
<nav aria-label="{tr('Main navigation','Menu principal')}">
<a href="{root}demo/?lang={lang}">{tr('Live demo','Démo')}</a>
<a href="{url}" aria-current="page">{page}</a>
<a href="{tr('fr/','../')}" lang="{tr('fr','en')}" hreflang="{tr('fr','en')}">{tr('FR','EN')}</a>
</nav>
</header>
<main class="guides-main" id="contenu">
<section class="guides-hero">
<div>
<p class="guide-kicker">{e(subtitle)}</p>
<h1>{page}</h1>
<p class="lead">{e(intro)}</p>
<div class="guide-actions"><a class="bouton principal" id="read-trailer" href="{prefix}media/trailer.mp4?v={version}" data-v="{version}" data-episode="trailer" data-title="{movie}" data-time="{date}" aria-current="true">{tr('Play the trailer','Voir la bande-annonce')}</a>
<button class="bouton" type="button" id="watch-all">{tr('Watch all videos','Tout regarder')}</button>
<a class="bouton discret" href="{DOWNLOAD}">{tr('Download all videos','Tout télécharger')}</a></div>
<p class="guide-meta">{e(about)}</p>
</div>
<div class="guide-player" id="lecture">
<div class="guide-ecran">
<div class="guide-transition" id="guide-transition" hidden aria-live="polite"><small id="transition-suite">{tr('Next','Ensuite')}</small><b id="transition-numero"></b><strong id="transition-titre"></strong></div>
<video id="guide-video" data-prefix="{prefix}" data-v="{version}" src="{prefix}media/trailer.mp4?v={version}" poster="{prefix}poster.webp?v={version}" controls playsinline preload="none" tabindex="0" aria-labelledby="selected-title">
<track kind="subtitles" srclang="en" label="English" src="{prefix}media/trailer.en.vtt?v={version}">
<track kind="subtitles" srclang="fr" label="Français" src="{prefix}media/trailer.fr.vtt?v={version}"{' default' if fr else ''}>
<a href="{prefix}media/trailer.mp4">{tr('Open the trailer MP4','Ouvrir la bande-annonce MP4')}</a>
</video>
</div>
<div class="guide-player-detail" aria-live="polite"><h2 id="selected-title">{movie}</h2><small id="selected-time">{date}</small><button type="button" class="guide-reduire" id="guide-reduire" hidden>{tr('Back to the list','Revenir à la liste')}</button></div>
<small>{tr('Use the subtitle menu in the player to switch languages.','Utilise le menu des sous-titres du lecteur pour changer de langue.')}</small>
<p class="guide-error" id="guide-error" hidden>{tr('Playback failed. Try opening the video link in a new tab.','La lecture a échoué. Essaie d’ouvrir le lien vidéo dans un nouvel onglet.')}</p>
<ol class="guide-strip" id="guide-strip" hidden aria-label="{tr('All videos','Toutes les vidéos')}">{''.join(bande)}</ol>
</div>
</section>
<nav class="guide-toc" aria-label="{tr('Tutorial categories','Catégories de tutoriels')}">{''.join(toc)}</nav>
{''.join(sections)}
<footer class="guide-footer">
<a href="{prefix}credits.txt">{tr('Credits and sources','Crédits et sources')}</a>
<a href="{github}">{tr('ReelCortex on GitHub','ReelCortex sur GitHub')}</a>
</footer>
</main>
</body>
</html>
'''

def main():
    p=argparse.ArgumentParser()
    p.add_argument('archive',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--sha256',required=True)
    a=p.parse_args()
    if not re.fullmatch('[a-f0-9]{64}',a.sha256):p.error('Invalid SHA-256')
    build(a.archive,a.output,a.sha256)

if __name__=='__main__':main()
