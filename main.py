"""Lance le pipeline complet.

    python main.py            → avec le jeu d'essai local (sans internet)
    python main.py --en-ligne → avec les vraies sources RSS
"""
import sys

from veille.pipeline import executer

if __name__ == "__main__":
    bilan = executer(hors_ligne="--en-ligne" not in sys.argv)
    print("=== Bilan de l'exécution ===")
    for cle, valeur in bilan.items():
        print(f"{cle} : {valeur}")
