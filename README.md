# Sans Battle 3D

Jeu de combat 3D inspiré du combat contre Sans dans Undertale, écrit en Python
avec **pygame-ce** (fenêtre, événements, HUD, audio) et **OpenGL 3.3** (rendu 3D).

Contrôle une âme rouge dans une arène 3D et survis **60 secondes** face aux
attaques de Sans : os volants, balayages latéraux et **Gaster Blasters**.

## Fonctionnalités

- Arène 3D détaillée : sol à damier animé par shader, murs, piliers lumineux.
- Éclairage Phong + reflet spéculaire + light rim, brouillard de profondeur.
- Post-processing : vignette, grain, aberration chromatique, teinte par phase,
  flash de dégâts, flash blanc, fondus de transition.
- Âme 3D épineuse extrudée, lévitation, inclinaison dynamique, halo pulsant,
  ombre au sol, clignotement d'invulnérabilité.
- Os 3D complets (fuseau + lobes), rotations 3D, patterns par phase.
- Gaster Blasters : anneau telegraphed au sol, colonne de charge, pilier de
  lumière avec particules.
- Particules CPU en halos additifs, poussière ambiante.
- 3 phases avec difficulté progressive (20 s / 40 s), victory après 60 s.
- HUD style Undertale : barre de HP, chronomètre, phase, messages.
- Écrans titre, victoire (« YOU WON! ») et défaite (« GAME OVER »), restart.
- Musique **MEGALOVANIA.mp3** + effets sonores **synthétisés procéduralement**
  (aucun fichier son externe requis).
- Caméra fluide avec secousses, gestion du temps indépendante des FPS.

## Prérequis

- Python 3.10+
- Une carte graphique compatible **OpenGL 3.3 core** (toute machine récente).
- Dépendances Python :

```bash
pip install -r requirements.txt
```

## Musique

Place ton fichier `MEGALOVANIA.mp3` **à la racine du projet**, à côté de
`run_game.py` :

```
sans-python-edition/
├── run_game.py
├── MEGALOVANIA.mp3   <- à ajouter
├── requirements.txt
└── game/
```

Si le fichier est absent, le jeu reste jouable en mode muet avec un message
discret dans le HUD.

## Lancement

```bash
python run_game.py
```

## Contrôles

| Action | Touches |
| --- | --- |
| Déplacer l'âme | **ZQSD** (azerty), **WASD** (qwerty) ou **flèches** |
| Recommencer après la fin | **Entrée** |
| Quitter | **Échap** |

## Structure du projet

```
run_game.py            Point d'entrée
 game/
├── config.py          Tous les paramètres de tuning (HP, phases, couleurs…)
├── math_utils.py      Helpers scalaires + matrices numpy
├── audio.py           Musique + SFX procéduraux (numpy)
├── engine.py          Fenêtre OpenGL, boucle principale, gestion des scènes
├── hud.py             HUD 2D pygame (HP, timer, messages, écrans de fin)
├── gfx/
│   ├── shader.py      Compilation/liaison des programmes GLSL
│   ├── mesh.py        VAO/VBO/EBO
│   ├── geometry.py    Géométrie procédurale (sol, boîte, sphère, cylindre, os, âme)
│   ├── camera.py      Caméra orbitale, suivi fluide, secousses
│   └── renderer.py    Shaders GLSL, FBO, post-processing, HUD texture
├── entities/
│   ├── soul.py        Âme du joueur
│   ├── bones.py       Os et patterns par phase
│   ├── gaster.py      Gaster Blasters
│   └── particles.py   Particules
└── scenes/
    ├── common.py      Dessin de l'arène
    ├── title.py       Écran titre
    └── battle.py      Combat, phases, victory/defeat, restart
```

## Personnalisation

Tout le tuning se fait dans `game/config.py` : vitesse de l'âme, HP (92 par
défaut), durée du combat, temps de phases, dégâts, rayons, couleurs, teintes.
