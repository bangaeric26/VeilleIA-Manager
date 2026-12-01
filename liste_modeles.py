# Affiche les modèles Gemini "flash" disponibles avec votre clé

import os
from dotenv import load_dotenv
from google import genai

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

for modele in client.models.list():
    if "flash" in modele.name:
        print(modele.name)