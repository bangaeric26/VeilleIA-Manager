# Test : essaie plusieurs modèles Gemini et indique lequel répond

import os
from dotenv import load_dotenv
from google import genai

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

MODELES = ["gemini-3.5-flash", "gemini-3.6-flash", "gemini-3.7-flash",
           "gemini-3.8-flash", "gemini-3.5-flash-lite", "gemini-3.1-flash-lite"]

for modele in MODELES:
    try:
        reponse = client.models.generate_content(
            model=modele,
            contents="En une phrase, qu'est-ce qu'un agent IA en entreprise ?",
        )
        print(f"✅ {modele} fonctionne :")
        print(reponse.text)
        break  # on s'arrête au premier qui répond
    except Exception as erreur:
        print(f"❌ {modele} : {str(erreur)[:60]}")  # on note l'échec et on passe au suivant