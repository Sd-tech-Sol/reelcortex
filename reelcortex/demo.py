"""Cerveau de démonstration en anglais : une soixantaine de fiches synthétiques réalistes (cuisine, camping, cybersécurité,
outils d'IA, bricolage), pour les captures de la page publique, les essais et les nouveaux venus (`s2b demo`).

Tout est inventé : aucun créateur réel, aucun lien réel (les sources pointent vers example.com). Les fiches
suivent exactement le format écrit par `fiches.ecrire` (entête JSON-YAML + Markdown + images WebP).
"""
from __future__ import annotations

import json
import random
from datetime import date, timedelta
from pathlib import Path

from .config import Config

CATEGORIES = {
    "01_COOKING_RECIPES": "recipes, cooking techniques, baking, food storage",
    "02_CAMPING_OUTDOORS": "camping, knots, tarps, fire, survival, hiking, outdoor gear",
    "03_CYBERSECURITY": "cybersecurity, privacy, passwords, networks, ethical hacking, scams",
    "04_AI_TECHNOLOGY": "artificial intelligence, AI tools, prompts, local models, automation",
    "05_DIY_HOME": "DIY, repairs, home improvement, tools, practical everyday tips",
    "99_OTHER": "everything else",
}
AUTEUR = "Demo creator (synthetic)"
# Mots-clés larges que l'IA ajoute aussi à une vraie fiche : ils relient les fiches d'une même région (synapses).
MOTS_REGION = {
    "01_COOKING_RECIPES": ["cooking", "home cooking"], "02_CAMPING_OUTDOORS": ["camping", "outdoors"],
    "03_CYBERSECURITY": ["cybersecurity", "online safety"], "04_AI_TECHNOLOGY": ["artificial intelligence", "ai tools"],
    "05_DIY_HOME": ["diy", "home repair"],
}

# (titre, type, sous-catégorie, résumé, mots-clés, synonymes, questions, contenu Markdown, à vérifier, images)
# Les « images » d'une fiche sont des légendes : une petite image WebP synthétique est dessinée pour chacune.
R, T, A, O, I = "recette", "technique", "astuce", "outil", "information"
FICHES: dict[str, list[tuple]] = {
    "01_COOKING_RECIPES": [
        ("No-knead crusty bread", R, "Bread", "A crusty loaf with 4 ingredients and almost no work: time does the kneading.",
         ["bread", "no-knead", "dutch oven", "yeast"], ["artisan bread", "easy loaf"], ["How do I make bread without kneading?"],
         "## Ingredients (1 loaf)\n- 3 cups (400 g) all-purpose flour\n- 1 ½ tsp salt\n- ¼ tsp instant yeast\n"
         "- 1 ½ cups (350 ml) warm water\n\n## Steps\n1. Mix everything into a shaggy dough. Cover.\n"
         "2. Rest 12–18 h at room temperature, until bubbly.\n{{img1}}\n3. Shape a ball on a floured counter. Rest 30 min.\n"
         "4. Bake in a preheated covered Dutch oven at 450 °F (230 °C) for 30 min, then 15 min uncovered.\n{{img2}}\n\n"
         "## Tips\n- Let it cool 1 hour before slicing: the inside is still cooking.", "", ["Shaggy dough", "Baked loaf"]),
        ("15-minute garlic soy noodles", R, "Quick meals", "Pantry noodles with a garlicky soy-butter sauce.",
         ["noodles", "garlic", "soy sauce", "quick dinner"], ["garlic noodles"], ["What can I cook in 15 minutes?"],
         "## Ingredients (2 servings)\n- 200 g noodles\n- 4 cloves garlic, minced\n- 2 tbsp butter\n- 2 tbsp soy sauce\n"
         "- 1 tsp sugar\n- ≈ 1 tsp chili flakes\n- 2 green onions\n\n## Steps\n1. Cook the noodles; keep ½ cup of water.\n"
         "2. Melt butter in a skillet, fry the garlic 1 min.\n3. Add soy sauce, sugar, chili and a splash of noodle water.\n"
         "4. Toss the noodles in the sauce, top with green onions.", "", []),
        ("Chop an onion without tears", T, "Knife skills", "Keep the root on and use a sharp knife: fewer tears, even dice.",
         ["onion", "knife", "dice", "chop"], ["dicing onions"], ["How do I cut an onion without crying?"],
         "## Steps\n1. Cut the onion in half through the root. Peel.\n{{img1}}\n2. Make horizontal then vertical slices, "
         "stopping before the root.\n3. Slice across to get an even dice.\n{{img2}}\n\n## Why it works\n"
         "- The root holds the layers together.\n- A sharp knife crushes fewer cells, so less irritating gas.",
         "", ["Halve through the root", "Even dice"]),
        ("Crispy oven-roasted potatoes", R, "Sides", "Parboil, rough up, roast hot: crunchy outside, fluffy inside.",
         ["potatoes", "oven", "roast", "crispy"], ["roast potatoes"], ["How do I get crispy roast potatoes?"],
         "## Ingredients (4 servings)\n- 1 kg potatoes, in chunks\n- 3 tbsp oil\n- 1 tsp salt\n- ≈ ½ tsp baking soda\n"
         "- Rosemary\n\n## Steps\n1. Boil 8 min in salted water with the baking soda.\n2. Drain and shake to rough up the edges.\n"
         "3. Toss with hot oil and roast at 450 °F (230 °C) for 40 min, flipping once.", "", []),
        ("One-pot lentil soup", R, "Soups", "A cheap, filling soup that tastes even better the next day.",
         ["soup", "lentils", "one pot", "meal prep"], ["lentil stew"], ["What is a cheap healthy soup?"],
         "## Ingredients (6 servings)\n- 1 onion, 2 carrots, 2 celery stalks\n- 1 ½ cups red lentils\n- 1 can diced tomatoes\n"
         "- 6 cups broth\n- 1 tsp cumin, ½ tsp smoked paprika\n- Juice of ½ lemon\n\n## Steps\n1. Soften the vegetables in oil.\n"
         "2. Add spices, lentils, tomatoes and broth. Simmer 25 min.\n3. Blend half, add lemon, season.", "", []),
        ("Fluffy weekend pancakes", R, "Breakfast", "Thick pancakes: don't overmix and let the batter rest.",
         ["pancakes", "breakfast", "batter"], ["hotcakes"], ["Why are my pancakes flat?"],
         "## Ingredients (8 pancakes)\n- 1 ½ cups flour\n- 2 tbsp sugar, 2 tsp baking powder, pinch of salt\n- 1 ¼ cups milk\n"
         "- 1 egg, 3 tbsp melted butter\n\n## Steps\n1. Whisk dry, whisk wet, then combine: lumps are fine.\n"
         "2. Rest 10 min.\n3. Cook on a medium skillet; flip when bubbles pop.", "", []),
        ("Quick pickled red onions", R, "Preserving", "Bright pink pickles in 30 minutes that keep 2 weeks in the fridge.",
         ["pickling", "onion", "vinegar", "mason jar"], ["pickled onions"], ["How long do quick pickles keep?"],
         "## Ingredients\n- 1 red onion, thinly sliced\n- ½ cup vinegar, ½ cup water\n- 1 tbsp sugar, 1 tsp salt\n\n"
         "## Steps\n1. Pack the onion into a mason jar.\n2. Heat the liquid until the sugar dissolves; pour over.\n"
         "3. Wait 30 min. Keep in the fridge up to 2 weeks.", "", []),
        ("Perfect jammy eggs", T, "Breakfast", "6 ½ minutes and an ice bath: set whites, golden jammy yolks.",
         ["eggs", "boil", "ice bath"], ["soft boiled eggs"], ["How long to boil eggs for runny yolks?"],
         "## Steps\n1. Lower cold eggs into boiling water.\n2. Boil 6 ½ minutes (7 for firmer).\n"
         "3. Move to an ice bath for 3 minutes, then peel under water.", "", []),
        ("Homemade vinaigrette ratio", A, "Sauces", "Remember 3:1 — three parts oil, one part acid, then season.",
         ["vinaigrette", "dressing", "salad", "ratio"], ["salad dressing"], ["What is the vinaigrette ratio?"],
         "## Key points\n- 3 parts oil, 1 part vinegar or lemon juice.\n- Add 1 tsp mustard to emulsify.\n"
         "- Salt, pepper, a little honey. Shake in a jar.", "", []),
        ("Freeze herbs in olive oil", A, "Preserving", "Ice-cube trays of chopped herbs in oil: ready-made flavor bombs.",
         ["herbs", "freezer", "olive oil", "leftovers"], ["herb cubes"], ["How can I keep fresh herbs longer?"],
         "## Key points\n- Chop the herbs, fill an ice-cube tray ⅔ full, cover with oil.\n"
         "- Freeze, then store the cubes in a bag for up to 6 months.\n- Drop a cube straight into a hot pan.", "", []),
        ("Sheet-pan chicken fajitas", R, "Quick meals", "Everything roasts on one pan in 25 minutes.",
         ["chicken", "fajitas", "sheet pan", "oven"], ["fajitas"], ["What is an easy weeknight dinner?"],
         "## Ingredients (4 servings)\n- 600 g chicken breast, in strips\n- 3 bell peppers, 1 onion\n"
         "- 2 tbsp oil, 2 tsp chili powder, 1 tsp cumin, ≈ 1 tsp garlic powder\n- Tortillas, lime\n\n## Steps\n"
         "1. Toss everything with oil and spices.\n2. Roast at 425 °F (220 °C) for 20–25 min.\n3. Squeeze lime and serve in tortillas.",
         "", []),
        ("Skillet beef and peppers", R, "Quick meals", "Beef strips, bell peppers and a quick pan sauce.",
         ["beef", "steak", "bell peppers", "skillet"], ["beef stir-fry"], ["How do I make a quick beef skillet?"],
         "## Ingredients\n- Beef strips, peppers, scallions\n- Soy sauce, ginger, and oil\n\n"
         "## Method\n1. Sear the beef in batches.\n{{img1}}\n2. Sauté the vegetables. Return the beef and toss with the sauce.\n{{img2}}",
         "", ["Seared beef strips", "Beef and peppers in the skillet"]),
        ("Lemon salmon and lentil bowl", R, "Quick meals", "Salmon, lemon and a lentil salad in one bowl.",
         ["salmon", "fish", "lentils", "lemon"], ["fish and lentil bowl"], ["What goes well with roasted salmon?"],
         "## Ingredients\n- Salmon, cooked lentils and spinach\n- Lemon, olive oil and dill\n\n"
         "## Method\n1. Roast the salmon separately.\n2. Dress the lentils and spinach.\n3. Serve the salmon over the lentils.\n{{img1}}",
         "", ["Lemon salmon over lentils"]),
        ("Pork and apple skillet", R, "Quick meals", "Pork medallions with sautéed apples and a light mustard sauce.",
         ["pork", "pork tenderloin", "apple", "mustard"], ["pork with apples"], ["What can I make with pork and apples?"],
         "## Ingredients\n- Pork medallions, apples and onion\n- Mustard, stock and thyme\n\n"
         "## Method\n1. Brown the pork and set it aside.\n2. Sauté the apples and onion, then finish with the pork and sauce.\n{{img1}}",
         "", ["Pork medallions and sautéed apples"]),
        ("Brown butter chocolate chip cookies", R, "Baking", "Browning the butter adds a deep toffee flavor.",
         ["cookies", "brown butter", "chocolate", "baking"], ["choc chip cookies"], ["How do I make chewy cookies?"],
         "## Ingredients (18 cookies)\n- 170 g butter, browned and cooled\n- 1 cup brown sugar, ¼ cup sugar\n- 1 egg + 1 yolk\n"
         "- 2 cups flour, 1 tsp baking soda, ½ tsp salt\n- 1 ½ cups chocolate chips\n\n## Steps\n"
         "1. Whisk butter and sugars, then eggs.\n2. Fold in the dry ingredients and chips. Chill 1 hour.\n"
         "3. Bake at 350 °F (175 °C) for 10–11 min: pull them while the centers look soft.", "", []),
    ],
    "02_CAMPING_OUTDOORS": [
        ("Bowline: the rescue loop knot", T, "Knots", "A fixed loop that won't slip and still unties after a heavy load.",
         ["bowline", "knot", "loop", "rope"], ["king of knots"], ["How do I tie a loop that doesn't slip?"],
         "## Steps\n1. Make a small overhand loop (the “rabbit hole”).\n{{img1}}\n2. The end comes up through the hole, "
         "around the tree, and back down the hole.\n3. Dress and pull tight; leave a long tail.\n{{img2}}",
         "Not a climbing tie-in knot without a backup.", ["Rabbit hole", "Finished bowline"]),
        ("Taut-line hitch for tent guylines", T, "Knots", "An adjustable knot to tighten guylines without hardware.",
         ["taut-line hitch", "guyline", "tent", "knot"], ["adjustable hitch"], ["How do I tighten a tent guyline?"],
         "## Steps\n1. Pass the line around the stake.\n2. Wrap the end twice around the standing line, inside the loop.\n"
         "3. One more wrap outside, then tighten. Slide the knot to adjust.", "", []),
        ("Tarp A-frame shelter in 5 minutes", T, "Shelters", "A ridgeline and four stakes make a rain-proof roof.",
         ["tarp", "shelter", "ridgeline", "a-frame"], ["tarp tent"], ["How do I pitch a tarp shelter?"],
         "## Steps\n1. Tie a ridgeline between two trees at chest height.\n{{img1}}\n2. Drape the tarp over it, centered.\n"
         "3. Stake the four corners at 45°, tension the sides.\n{{img2}}\n\n## Tips\n- Put the low end into the wind.",
         "", ["Ridgeline", "Staked tarp"]),
        ("Lean-to tarp against the wind", T, "Shelters", "One side to the ground, one side open to a fire.",
         ["tarp", "lean-to", "wind", "shelter"], ["tarp lean-to"], ["What is the best tarp setup for wind?"],
         "## Steps\n1. Ridgeline at waist height.\n2. Fold the tarp over, stake the back edge to the ground facing the wind.\n"
         "3. Keep the open side toward your fire.", "", []),
        ("Teepee campfire that lights first time", T, "Fire", "Tinder, kindling, fuel — and room for air.",
         ["campfire", "teepee", "tinder", "kindling", "fire"], ["fire lay"], ["How do I start a campfire?"],
         "## Steps\n1. A fist-sized bundle of dry tinder in the center.\n{{img1}}\n2. Lean pencil-thin kindling around it, "
         "leaving a door on the wind side.\n3. Light through the door, add thicker wood gradually.\n{{img2}}\n\n"
         "## Safety\n- Check local fire bans; drown, stir and feel the ashes before leaving.",
         "", ["Tinder bundle", "Teepee lit"]),
        ("Ferro rod sparks every time", A, "Fire", "Pull the rod back instead of pushing the striker forward.",
         ["ferro rod", "fire starter", "sparks"], ["firesteel"], ["How do I use a ferro rod?"],
         "## Key points\n- Hold the striker still on the tinder, pull the rod backward: you won't scatter the tinder.\n"
         "- Scrape the black coating off a new rod first.\n- Cotton balls with petroleum jelly catch easily.", "", []),
        ("Dakota fire hole", T, "Fire", "A low-smoke, wind-proof fire dug into the ground.",
         ["dakota fire hole", "fire", "stealth", "wind"], ["dakota pit"], ["How do I make a fire in strong wind?"],
         "## Steps\n1. Dig a hole 30 cm deep.\n2. Dig a second hole upwind, connected by a tunnel at the bottom.\n"
         "3. Build the fire in the first hole: the tunnel feeds it air.", "Refill the holes and restore the ground after.", []),
        ("Purify water: boil, filter or tablets", I, "Water", "Three ways to make stream water safe, and when to use each.",
         ["water", "filter", "boil", "purification"], ["safe drinking water"], ["How do I purify water when camping?"],
         "## Key points\n- **Boil**: a rolling boil for 1 minute (3 minutes above 2,000 m).\n"
         "- **Filter**: removes bacteria and protozoa; most don't stop viruses.\n"
         "- **Tablets**: light and cheap; wait the full contact time on the label.\n- Pre-filter cloudy water through a cloth.",
         "Follow your local health authority's guidance.", []),
        ("Navigate with a map and compass", T, "Navigation", "Take a bearing on the map and follow it on the ground.",
         ["compass", "map", "bearing", "navigation"], ["orienteering"], ["How do I use a compass with a map?"],
         "## Steps\n1. Put the compass edge from where you are to where you go.\n2. Turn the dial so its lines match the map's north lines.\n"
         "3. Hold it flat, turn your body until the needle sits in the arrow. Walk that way.", "", []),
        ("Baton wood to make kindling", T, "Wood", "Split small wood with a knife and a stick instead of an axe.",
         ["batoning", "knife", "wood", "kindling"], ["split wood with a knife"], ["How do I split wood without an axe?"],
         "## Steps\n1. Stand a short dry log upright on a stable base.\n2. Set a full-tang knife on top, strike its spine with a baton.\n"
         "3. Strike the tip to drive it down. Keep hands and legs out of the line.", "", []),
        ("Pack a backpack: heavy close to your back", A, "Gear", "Weight placement makes 15 kg feel like 10.",
         ["backpack", "packing", "hiking", "gear"], ["backpack loading"], ["How should I pack a hiking backpack?"],
         "## Key points\n- Sleeping bag at the bottom.\n- Heaviest items (food, water, stove) in the middle, close to your spine.\n"
         "- Rain gear and snacks on top or in pockets.\n- Hip belt carries most of the load.", "", []),
        ("Campfire bannock on a stick", R, "Camp cooking", "Four-ingredient bread you twist around a stick.",
         ["bannock", "campfire", "bread", "cook"], ["stick bread"], ["What bread can I cook over a fire?"],
         "## Ingredients (4 sticks)\n- 2 cups flour\n- 1 tbsp baking powder\n- ½ tsp salt\n- ≈ ¾ cup water\n\n"
         "## Steps\n1. Mix at home in a bag; add water at camp.\n2. Roll into ropes and twist around green sticks.\n"
         "3. Cook over embers, turning, about 10 min.", "", []),
    ],
    "03_CYBERSECURITY": [
        ("Use a password manager", A, "Passwords", "One strong master password, a unique random password everywhere else.",
         ["password manager", "passwords", "security"], ["password vault"], ["Do I need a password manager?"],
         "## Key points\n- Reused passwords are the #1 way accounts get taken over after a leak.\n"
         "- Let the manager generate long random passwords.\n- Protect the manager itself with a long passphrase and 2FA.",
         "", []),
        ("Turn on two-factor authentication", A, "Accounts", "Use an authenticator app or a passkey, not just SMS.",
         ["2fa", "authenticator", "passkey", "account security"], ["mfa"], ["Which 2FA method is safest?"],
         "## Key points\n- Best: passkeys or hardware security keys.\n- Good: an authenticator app.\n"
         "- OK: SMS codes (better than nothing, vulnerable to SIM swaps).\n- Save the recovery codes offline.", "", []),
        ("Spot a phishing email in 10 seconds", A, "Scams", "Check the sender's domain, the link target and the urgency.",
         ["phishing", "email", "scam", "links"], ["fake email"], ["How do I recognize a phishing email?"],
         "## Key points\n- Hover links: does the real domain match the company?\n- Urgency and threats are red flags.\n"
         "- Never enter a password from an email link: open the site yourself.", "", []),
        ("Secure your home Wi-Fi router", T, "Network", "Five settings that close the most common doors.",
         ["router", "wi-fi", "network", "firmware"], ["wifi security"], ["How do I secure my Wi-Fi router?"],
         "## Steps\n1. Change the default admin password.\n2. Use WPA3 (or WPA2-AES).\n3. Disable WPS and remote admin.\n"
         "4. Update the firmware.\n5. Put smart-home gadgets on a guest network.", "", []),
        ("What a VPN does and doesn't do", I, "Privacy", "A VPN hides traffic from your local network, not from the sites you use.",
         ["vpn", "privacy", "public wi-fi"], ["virtual private network"], ["Do I need a VPN?"],
         "## Key points\n- Useful on public Wi-Fi and to reach your home network.\n- It moves trust to the VPN provider.\n"
         "- It does not stop tracking cookies, malware or phishing.", "", []),
        ("The 3-2-1 backup rule", I, "Backups", "3 copies, 2 kinds of storage, 1 off-site.",
         ["backup", "3-2-1", "ransomware", "data"], ["backup strategy"], ["How should I back up my files?"],
         "## Key points\n- 3 copies of important data.\n- On 2 different kinds of storage.\n- 1 copy off-site or offline.\n"
         "- Test a restore once in a while.", "", []),
        ("Check if your email was in a breach", O, "Accounts", "Breach-notification sites tell you which passwords to change.",
         ["data breach", "leak", "email", "passwords"], ["pwned"], ["Was my password leaked?"],
         "## Key points\n- Use a reputable breach-notification service.\n- Change the password on any listed site, and anywhere you reused it.\n"
         "- Turn on breach alerts in your password manager.", "", []),
        ("Lock down your phone's lock screen", A, "Devices", "Hide notification content and use a 6-digit PIN or longer.",
         ["phone", "lock screen", "pin", "privacy"], ["mobile security"], ["How do I secure my phone?"],
         "## Key points\n- Hide message previews on the lock screen.\n- Use a 6-digit PIN or a passphrase.\n"
         "- Turn on Find My device and remote wipe.", "", []),
        ("Recognize a tech-support scam", A, "Scams", "Real companies never cold-call you about a virus.",
         ["scam", "tech support", "remote access"], ["fake support"], ["Is a pop-up saying my PC is infected real?"],
         "## Key points\n- Pop-ups with phone numbers are fake.\n- Never install remote-access tools for a stranger.\n"
         "- Close the browser; if it's stuck, restart the computer.", "", []),
        ("Keep software updated automatically", A, "Devices", "Most attacks use bugs that already have a fix.",
         ["updates", "patch", "security", "malware"], ["patching"], ["Why do updates matter?"],
         "## Key points\n- Turn on automatic updates for the OS, browser and apps.\n- Remove apps you no longer use.\n"
         "- Restart regularly so updates apply.", "", []),
        ("Linux firewall in two commands", T, "Network", "UFW makes a simple firewall on Ubuntu-like systems.",
         ["linux", "firewall", "ufw", "command"], ["ufw"], ["How do I enable a firewall on Linux?"],
         "## Steps\n1. Allow what you need first: `sudo ufw allow OpenSSH`.\n2. Enable it: `sudo ufw enable`.\n"
         "3. Check: `sudo ufw status verbose`.", "", []),
        ("Encrypt a USB drive", T, "Privacy", "Use the encryption built into your OS before carrying files around.",
         ["encryption", "usb", "bitlocker", "privacy"], ["encrypted drive"], ["How do I encrypt a USB stick?"],
         "## Steps\n1. Windows: right-click the drive → Turn on BitLocker.\n2. macOS: Disk Utility → Erase → encrypted format.\n"
         "3. Linux: the Disks app → format with LUKS.\n4. Store the recovery key in your password manager.", "", []),
    ],
    "04_AI_TECHNOLOGY": [
        ("Write better prompts: role, task, format", A, "Prompting", "Say who the AI is, what you want and how the answer should look.",
         ["prompt", "chatbot", "prompting"], ["prompt engineering"], ["How do I write a good prompt?"],
         "## Key points\n- **Context**: who it's for and why.\n- **Task**: one clear request.\n"
         "- **Format**: bullet list, table, word limit.\n- Give an example of a good answer.", "", []),
        ("Run a local model with Ollama", O, "Local AI", "Run open models on your own computer, offline and free.",
         ["ollama", "local model", "llm", "privacy"], ["local llm"], ["Can I run AI without the cloud?"],
         "## Key points\n- Install Ollama, then `ollama run <model>`.\n- 8 GB of RAM runs small models; a GPU makes it faster.\n"
         "- Nothing leaves your computer.", "Model sizes and requirements change quickly.", []),
        ("Transcribe audio locally with Whisper", O, "Local AI", "Speech-to-text that runs on your own machine.",
         ["whisper", "transcription", "speech to text"], ["voice to text"], ["How do I transcribe audio for free?"],
         "## Key points\n- Smaller models are faster, larger ones more accurate.\n- Works in many languages.\n"
         "- Good audio matters more than model size.", "", []),
        ("Ask the AI to show its steps", A, "Prompting", "Asking for step-by-step reasoning helps on multi-step problems.",
         ["prompt", "reasoning", "math"], ["step by step"], ["Why does the AI make math mistakes?"],
         "## Key points\n- Ask it to work through the problem before answering.\n- Ask it to check its own answer.\n"
         "- Verify numbers yourself for anything important.", "", []),
        ("Summarize a long PDF with AI", T, "Productivity", "Split, summarize, then summarize the summaries.",
         ["pdf", "summary", "chatbot", "documents"], ["summarize documents"], ["How do I summarize a long document?"],
         "## Steps\n1. Ask for a table of contents first.\n2. Summarize section by section.\n"
         "3. Ask for a one-page summary with page references, then spot-check them.", "", []),
        ("Coding agents: give them a rules file", A, "Agents", "A short project rules file keeps AI coding agents consistent.",
         ["agent", "coding", "rules file", "automation"], ["ai coding assistant"], ["How do I get better results from coding agents?"],
         "## Key points\n- Describe the project, commands and code style in one file at the repository root.\n"
         "- Ask for small changes and run the tests each time.\n- Review every diff before committing.", "", []),
        ("Automate a weekly report with AI", T, "Automation", "Collect, draft, review: let AI do the first draft only.",
         ["automation", "report", "spreadsheet", "workflow"], ["ai automation"], ["What can I automate with AI?"],
         "## Steps\n1. Export the week's data to a spreadsheet.\n2. Ask the AI for a draft with highlights and risks.\n"
         "3. Review and edit before sending.", "", []),
        ("AI image prompts: subject, style, light", A, "Images", "Three parts make image prompts predictable.",
         ["image generation", "prompt", "style"], ["text to image"], ["How do I write image prompts?"],
         "## Key points\n- Subject: what and where.\n- Style: photo, watercolor, 3D render…\n"
         "- Light and camera: golden hour, close-up, wide angle.", "", []),
        ("Spot an AI hallucination", I, "Reliability", "Confident-sounding answers can be invented: check sources.",
         ["hallucination", "fact-check", "llm", "sources"], ["ai errors"], ["Can I trust AI answers?"],
         "## Key points\n- Ask for sources and open them.\n- Be careful with quotes, numbers, laws and medical advice.\n"
         "- Rephrase and ask again: inconsistent answers are a warning sign.", "", []),
        ("Browser extensions that summarize pages", O, "Productivity", "Handy, but check what data they send.",
         ["browser extension", "summary", "privacy", "tool"], ["ai extension"], ["Are AI browser extensions safe?"],
         "## Key points\n- Read the permissions: “read all sites” is a lot.\n- Prefer extensions from known publishers.\n"
         "- Disable them on banking and work sites.", "", []),
        ("Voice dictation is faster than typing", A, "Productivity", "Talk your first draft, then edit.",
         ["dictation", "voice", "speech to text", "writing"], ["voice typing"], ["How can I write faster?"],
         "## Key points\n- Windows: Win + H. macOS: press the dictation key.\n- Speak punctuation: “comma”, “new line”.\n"
         "- Edit afterwards rather than while speaking.", "", []),
        ("Keep private data out of AI chats", A, "Privacy", "Treat chats like email to a stranger unless you know the policy.",
         ["privacy", "chatbot", "data", "artificial intelligence"], ["ai privacy"], ["Is it safe to paste documents into AI?"],
         "## Key points\n- Remove names, addresses and account numbers first.\n- Check whether chats are used for training and how to opt out.\n"
         "- Use a local model for sensitive documents.", "", []),
    ],
    "05_DIY_HOME": [
        ("Fix a leaky faucet cartridge", T, "Plumbing", "Most drips are a worn cartridge or O-ring: a 20-minute fix.",
         ["faucet", "leak", "plumbing", "repair"], ["dripping tap"], ["How do I fix a dripping faucet?"],
         "## Steps\n1. Shut off the water under the sink. Plug the drain.\n{{img1}}\n2. Remove the handle and the retaining nut.\n"
         "3. Pull the cartridge, take it to the store to match it.\n4. Install the new one, reassemble, open slowly.\n{{img2}}",
         "", ["Shut-off valves", "New cartridge"]),
        ("Patch a small drywall hole", T, "Walls", "Spackle, sand, prime: invisible in an afternoon.",
         ["drywall", "patch", "spackle", "paint"], ["wall repair"], ["How do I fix a hole in the wall?"],
         "## Steps\n1. Cut away loose paper around the hole.\n2. For holes over 2 cm, add a mesh patch.\n"
         "3. Apply thin coats of spackle, let dry, sand smooth.\n4. Prime, then paint.", "", []),
        ("Find a stud without a stud finder", A, "Walls", "Outlets, nails in the baseboard and knocking give it away.",
         ["stud", "wall", "measure", "hanging"], ["locate studs"], ["How do I find a stud?"],
         "## Key points\n- Studs are usually 16 in (40 cm) apart.\n- Outlet boxes are often fixed to a stud.\n"
         "- Knock: a solid sound means a stud. Confirm with a small nail.", "", []),
        ("Recaulk a bathtub", T, "Bathroom", "Remove, clean, tape, caulk: a fresh seal that stops mold.",
         ["caulk", "bathtub", "silicone", "mold"], ["bathtub sealant"], ["How do I replace bathtub caulk?"],
         "## Steps\n1. Remove all old caulk with a scraper.\n2. Clean with alcohol and let dry.\n"
         "3. Tape both edges, apply silicone, smooth with a wet finger.\n4. Pull the tape right away. Wait 24 h before showering.",
         "", []),
        ("Drill into tile without cracking it", T, "Tools", "Tape, a tile bit, no hammer mode, light pressure.",
         ["drill", "tile", "tool", "bathroom"], ["drilling tiles"], ["How do I drill into ceramic tile?"],
         "## Steps\n1. Put painter's tape on the spot.\n2. Use a tile or glass bit at low speed, hammer mode off.\n"
         "3. Keep it cool with water; switch to a masonry bit after the tile.", "", []),
        ("Unclog a drain without chemicals", A, "Plumbing", "Plunger first, then a drain snake.",
         ["drain", "clog", "plumbing", "snake"], ["blocked sink"], ["How do I unclog a sink?"],
         "## Key points\n- Remove the stopper and hair by hand first.\n- Use a cup plunger with a few cm of water.\n"
         "- A cheap plastic drain snake catches most hair clogs.", "", []),
        ("Stop a squeaky door hinge", A, "Doors", "Lift the pin, lubricate, tap it back.",
         ["hinge", "door", "squeak", "lubricant"], ["squeaky door"], ["How do I stop a door from squeaking?"],
         "## Key points\n- Tap the hinge pin up with a nail and hammer.\n- Wipe it and apply a little grease or lubricant.\n"
         "- Reinsert and swing the door a few times.", "", []),
        ("Paint a room like a pro", T, "Painting", "Cut in first, then roll in a W pattern while the edge is wet.",
         ["paint", "roller", "walls", "finish"], ["painting walls"], ["How do I paint a room without streaks?"],
         "## Steps\n1. Clean, patch and tape.\n2. Cut in edges with a brush.\n3. Roll in a W pattern, then fill in, keeping a wet edge.\n"
         "4. Two thin coats beat one thick coat.", "", []),
        ("Replace a light switch safely", T, "Electrical", "Breaker off, test, photo of the wiring, then swap.",
         ["electrical", "switch", "wiring", "breaker"], ["change a switch"], ["How do I replace a light switch?"],
         "## Steps\n1. Turn off the breaker and test with a voltage tester.\n2. Take a photo of the wiring.\n"
         "3. Move the wires one by one to the new switch.\n4. Restore power and test.",
         "Electrical codes vary: when in doubt, hire a licensed electrician.", []),
        ("Fix a running toilet", T, "Plumbing", "Usually the flapper: a cheap part and 10 minutes.",
         ["toilet", "flapper", "leak", "repair"], ["toilet keeps running"], ["Why does my toilet keep running?"],
         "## Steps\n1. Turn off the supply valve and flush.\n2. Unhook the old flapper.\n3. Fit the new one, adjust the chain slack.\n"
         "4. Turn the water back on and check.", "", []),
        ("Build a simple wall shelf", T, "Woodwork", "A plank, two brackets, four screws into studs.",
         ["shelf", "wood", "brackets", "woodwork"], ["floating shelf"], ["How do I hang a shelf?"],
         "## Steps\n1. Find and mark two studs.\n2. Level a pencil line.\n3. Screw the brackets into the studs.\n"
         "4. Fix the plank from below.", "", []),
        ("Measure twice, cut once: marking tips", A, "Woodwork", "A sharp pencil and a square avoid most mistakes.",
         ["measure", "marking", "saw", "woodwork"], ["accurate cuts"], ["How do I cut wood straight?"],
         "## Key points\n- Mark with a V, not a line: the point is the measurement.\n- Use a square for every cut line.\n"
         "- Cut on the waste side of the line.", "", []),
    ],
}


def _image(dest: Path, legende: str, couleur: tuple[int, int, int], n: int) -> None:
    """Petite illustration synthétique (dégradé + numéro d'étape), au format des images de fiche."""
    from PIL import Image, ImageDraw

    im = Image.new("RGB", (480, 270), (8, 10, 20))
    d = ImageDraw.Draw(im)
    for y in range(270):
        t = y / 269
        d.line([(0, y), (480, y)], fill=tuple(int(c * (0.25 + 0.5 * (1 - t))) for c in couleur))
    d.ellipse([190, 85, 290, 185], outline=couleur, width=6)
    d.text((232, 125), str(n), fill=(240, 240, 250))
    d.text((16, 240), legende[:60], fill=(230, 232, 240))
    dest.parent.mkdir(parents=True, exist_ok=True)
    im.save(dest, "WEBP", quality=60, method=6)


def _slug(texte: str) -> str:
    from .fiches import slug
    return slug(texte)


def creer(racine: Path, aujourd_hui: date | None = None, images: bool = True) -> Config:
    """Crée (ou complète) un cerveau de démonstration en anglais dans `racine`. Renvoie sa configuration."""
    from . import evolution, structure
    from .config import PALETTE
    from .recherche import Index

    racine = Path(racine).expanduser()
    aujourd_hui = aujourd_hui or date.today()
    cfg = Config.charger(racine)
    cfg.data["general"]["categories"] = dict(CATEGORIES)
    cfg.data["general"]["langue_fiches"] = "English"
    cfg.data["general"]["region"] = "Canada"
    cfg.sauver()
    structure.initialiser(racine, cfg.categories)
    rnd = random.Random(2026)
    toutes = [(cat, f) for cat, liste in FICHES.items() for f in liste]
    rnd.shuffle(toutes)
    jours = 70  # l'histoire du cerveau s'étale sur environ dix semaines
    for i, (cat, (titre, genre, sous, resume, mots, alias, questions, corps, verifier, legendes)) in enumerate(toutes):
        nom = _slug(titre)
        mots = list(mots) + [m for m in MOTS_REGION.get(cat, []) + [sous.lower()] if m not in mots]
        quand = aujourd_hui - timedelta(days=jours - i * jours // len(toutes))
        couleur = tuple(int(PALETTE[list(CATEGORIES).index(cat)][k:k + 2], 16) for k in (1, 3, 5))
        for n, leg in enumerate(legendes, 1):
            if images:
                _image(racine / cat / "img" / nom / f"{n:02d}.webp", leg, couleur, n)
            corps = corps.replace("{{img%d}}" % n, f"\n![{leg}](img/{nom}/{n:02d}.webp)\n*{leg}*\n" if images else "")
        entete = {
            "titre": titre, "type": genre, "categorie": cat, "sous_categorie": sous, "resume": resume,
            "tags": sorted({_slug(m) for m in mots}), "mots_cles": mots, "aliases": alias, "questions": questions,
            "quantites_estimees": "≈" in corps, "source": f"https://example.com/videos/{nom}", "auteur": AUTEUR,
            "duree_s": 25 + (i * 7) % 60, "date_ajout": quand.isoformat(),
        }
        lignes = ["---"] + [f"{k}: {json.dumps(v, ensure_ascii=False)}" for k, v in entete.items()]
        lignes += ["---", "", f"# {titre}", "", f"> {resume}", ""]
        if entete["quantites_estimees"]:
            lignes += ["> [!note] Estimated quantities",
                       "> The video did not give every quantity. Those marked ≈ were estimated by the AI.", ""]
        lignes += [corps.strip(), ""]
        if verifier:
            lignes += ["> [!warning] To verify", f"> {verifier}", ""]
        lignes += ["---", "", f"Source: {AUTEUR} · {entete['duree_s']} s", "", f"Link: <{entete['source']}>", ""]
        (racine / cat).mkdir(parents=True, exist_ok=True)
        (racine / cat / f"{nom}.md").write_text("\n".join(lignes), encoding="utf-8")
    Index(cfg.interne / "index.sqlite").reconstruire(racine)
    structure.regenerer_index(racine, cfg.categories)
    evolution.assurer(cfg)
    return cfg


def nombre_de_fiches() -> int:
    return sum(len(v) for v in FICHES.values())


def commande(args) -> None:
    """`s2b demo [DOSSIER]` : crée le cerveau de démonstration (ne remplace pas le cerveau habituel)."""
    from .langue import t

    chemin = Path(args.chemin or (Path.home() / "reelcortex-demo")).expanduser().resolve()
    if (chemin / ".s2b").exists() and any(p.suffix == ".md" for p in chemin.glob("0*/*.md")) and not args.forcer:
        raise SystemExit(t("Ce dossier contient déjà un cerveau : {0} (ajoute --forcer pour le compléter)", chemin))
    creer(chemin)
    print(t("Cerveau de démonstration prêt : {0} ({1} fiches synthétiques)", chemin, nombre_de_fiches()))
    print(t("Pour l'ouvrir :  s2b --cerveau \"{0}\" ouvrir", chemin))
