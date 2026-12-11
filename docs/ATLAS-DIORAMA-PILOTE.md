# Atlas immersif (branche lab/atlas-diorama-recettes)

La branche de travail et les lanceurs Windows sont indépendants de la copie habituelle et de la démo publique. Le graphe et la recherche ne changent pas. BrainCraft reste accessible avec **Explorer dans BrainCraft**.

- **Lancer-Atlas-pilote.cmd** : ouvre l’application de test sur la planète des repas rapides d’un cerveau fictif.
- **Lancer-Demo-Atlas.cmd** : ouvre la démo web compilée sur le guide des cinq mondes, en lecture seule.
- Une balise ambrée mène du globe à la surface. Le visiteur peut entrer et regarder autour en glissant la souris ou le doigt. Flèches, WASD/ZQSD et boutons visibles permettent de se déplacer.
- Les repères et le menu **Choisir un poste** filtrent les fiches, jamais l’inverse. **Toutes les fiches** et les liens en orbite permettent d’aller au contenu sans prendre le temps de visiter.
- En veille, la caméra visite le diorama sans ouvrir les fiches. Échap ferme la visite ou la veille. Les essais sur écran unique ne prouvent pas le comportement sur plusieurs écrans.
- Les planètes, miniatures et pavillons sont générés localement avec le moteur 3D du projet, sans service d’images. Les fiches et les images de l’exemple sont fictives.

Pour reconstruire la démo : `python outils/demo_en_ligne/construire.py --site site --sortie .pilote/demo-web`.

Le bouton **Lancer le parcours guidé** utilise le vrai moteur de la démo : approche du globe, descente, entrée dans la pièce et arrêt devant un poste qui contient une fiche. **Prendre la main** interrompt le trajet. Si le système demande moins de mouvements, le guide ouvre la scène sans déplacement automatique. Le parcours guidé n’est pas le mode veille et n’ouvre aucune fiche seul.

Après avoir fermé une fiche, **Reprendre la visite** ramène au même point de vue dans la pièce (dans cette session, sur la même planète).

L’accueil réutilise la charte et le logo du site. En surface, le ciel suit la palette de l’Atlas courant, tandis que les matières et objets gardent les couleurs de leur monde. L’ambre reste le repère à suivre, pas la couleur de tous les contrôles.
