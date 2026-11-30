"""Lance le pipeline complet.

    python main.py             → collecte les sources RSS configurées
    python main.py --hors-ligne → ne lance aucune collecte réseau
"""
import sys

from veille.pipeline import executer

if __name__ == "__main__":
    bilan = executer(hors_ligne="--hors-ligne" in sys.argv)
    print("=== Bilan de l'exécution ===")
    for cle, valeur in bilan.items():
        print(f"{cle} : {valeur}")
