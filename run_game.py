"""Point d'entrée du jeu Sans Battle 3D.

Lancement : python run_game.py
Place MEGALOVANIA.mp3 à côté de ce fichier pour la musique du combat.
"""

from game.engine import Engine


def main():
    engine = Engine()
    engine.run()


if __name__ == "__main__":
    main()
