"""
Provider Google Gemini.

Utilise le SDK google-generativeai pour appeler l'API Gemini.
Supporte Gemini 1.5 Pro, Gemini 1.5 Flash et les modeles futurs.
"""

import google.generativeai as genai

from src.ai.base import AIProviderBase
from src.utils.logger import get_logger

log = get_logger("Gemini")


class GeminiProvider(AIProviderBase):
    """Provider IA utilisant l'API Google Gemini.

    Args:
        api_key: Cle API Gemini (AI...).
        model: Modele a utiliser (defaut: gemini-1.5-pro).
    """

    def __init__(self, api_key: str, model: str = "gemini-1.5-pro") -> None:
        super().__init__(api_key, model)
        # Configurer la cle API globalement (c'est comme ca que le SDK fonctionne)
        genai.configure(api_key=api_key)

    def _call_api(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.3,
    ) -> str:
        """Appelle l'API Gemini de Google.

        Gemini utilise un `system_instruction` a la creation du modele
        pour definir le comportement, puis `generate_content` pour
        envoyer le message utilisateur.

        Args:
            system_prompt: Instructions systeme.
            user_prompt: Donnees et format attendu.
            temperature: Creativite (0.0-1.0).

        Returns:
            Texte de reponse du modele.
        """
        log.debug(f"Appel API Gemini ({self.model})")

        model = genai.GenerativeModel(
            model_name=self.model,
            system_instruction=system_prompt,
            generation_config=genai.GenerationConfig(
                temperature=temperature,
                # Gemini supporte le JSON mode natif
                response_mime_type="application/json",
            ),
        )

        response = model.generate_content(user_prompt)
        text = response.text
        log.debug(f"Reponse Gemini : {len(text)} caracteres")
        return text
