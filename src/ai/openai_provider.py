"""
Provider OpenAI (ChatGPT).

Utilise le SDK officiel openai pour appeler l'API Chat Completions.
Supporte GPT-4o, GPT-4-turbo et les modeles futurs.
"""

from openai import OpenAI

from src.ai.base import AIProviderBase
from src.utils.logger import get_logger

log = get_logger("OpenAI")


class OpenAIProvider(AIProviderBase):
    """Provider IA utilisant l'API OpenAI (ChatGPT).

    Args:
        api_key: Cle API OpenAI (sk-...).
        model: Modele a utiliser (defaut: gpt-4o).
    """

    def __init__(self, api_key: str, model: str = "gpt-4o") -> None:
        super().__init__(api_key, model)
        self.client = OpenAI(api_key=api_key)

    def _call_api(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.3,
    ) -> str:
        """Appelle l'API Chat Completions d'OpenAI.

        Utilise le format messages avec un message systeme
        (persona/regles) et un message utilisateur (donnees).

        Args:
            system_prompt: Instructions systeme.
            user_prompt: Donnees et format attendu.
            temperature: Creativite (0.0-1.0).

        Returns:
            Texte de reponse du modele.
        """
        log.debug(f"Appel API OpenAI ({self.model})")

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=temperature,
            # Forcer le JSON pour les modeles qui le supportent
            response_format={"type": "json_object"} if "gpt-4" in self.model else None,
        )

        text = response.choices[0].message.content
        log.debug(f"Reponse OpenAI : {len(text)} caracteres")
        return text
