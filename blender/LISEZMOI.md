# Rendus Blender de La Mangeoire

Ce dossier sert à calculer les rendus photo-réalistes du restaurant avec Blender (Cycles), sur le Mac.

- `la-mangeoire.glb` : la 3D du restaurant (version soir), exportée depuis la maquette web, avec ses textures.
- `render_blender.py` : le script qui importe la 3D, règle les matières, les lampes et les caméras, puis calcule les images.
- `realisme.py` : le passage « photo » (matières, chaises, nappes, vaisselle, bougies, appareil photo), appliqué par défaut. `--simple` le désactive.
- `rendus/` : les images produites (pas envoyées sur GitHub).
- `la-mangeoire.blend` : le fichier Blender produit, à ouvrir pour retoucher à la main (pas envoyé sur GitHub).

## Lancer un rendu

Test rapide (petite image, peu d'échantillons) :

```bash
/Applications/Blender.app/Contents/MacOS/Blender -b -P blender/render_blender.py -- --views bar --samples 64 --width 1200 --height 750
```

Rendus définitifs :

```bash
/Applications/Blender.app/Contents/MacOS/Blender -b -P blender/render_blender.py -- --views bar,banquettes,fond,entree1 --samples 256
```

Vues disponibles : `bar`, `barman`, `entree1`, `entree2`, `fond` (coin piano), `banquettes` (allée centrale), `facade`, `wc`, `wcCave`, `table` (gros plan sur une table dressée).

Avant un rendu long : `git pull`, pour partir de la dernière 3D du site.

Réglages utiles : `--exposure 1.0` (plus clair, 0.6 par défaut), `--lamp 120` (appliques plus fortes, 80 par défaut), `--emit 1.5` (LED et étagères lumineuses plus fortes).

## Consigne à coller dans la session Claude Code du Mac

> Dans ce dépôt (la-mangeoire-3d), lance le rendu Blender décrit dans `blender/LISEZMOI.md`.
> Blender est installé dans /Applications/Blender.app.
> Commence par le test rapide de la vue `bar`, regarde l'image produite dans `blender/rendus/`, et corrige le script `blender/render_blender.py` s'il plante ou si l'image est trop sombre ou trop claire (exposition, puissance des lampes, LED).
> Quand le test est bon, calcule les vues bar, banquettes, fond et entree1 en 256 échantillons, montre-moi les images, puis envoie les corrections du script sur GitHub (pas les images ni le .blend).
