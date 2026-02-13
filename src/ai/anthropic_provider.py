"""
Provider Anthropic (Claude).

Utilise le SDK officiel anthropic pour appeler l'API Messages.
Supporte Claude 3.5 Sonnet, Claude 3 Opus et les modeles futurs.
"""

import anthropic

from src.ai.base import AIProviderBase
from src.utils.logger import get_logger

log = get_logger("Anthropic")


class AnthropicProvider(AIProviderBase):
    """Provider IA utilisant l'API Anthropic (Claude).

    Args:
        api_key: Cle API Anthropic (sk-ant-...).
        model: Modele a utiliser (defaut: claude-sonnet-4-20250514).
    """

    def __init__(self, api_key: str, model: str = "claude-sonnet-4-20250514") -> None:
        super().__init__(api_key, model)
        self.client = anthropic.Anthropic(api_key=api_key)

    def _call_api(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.3,
    ) -> str:
        """Appelle l'API Messages d'Anthropic.

        L'API Anthropic separe le prompt systeme (parametre `system`)
        du message utilisateur (dans `messages`), contrairement a
        OpenAI qui met tout dans la liste des messages.

        Args:
            system_prompt: Instructions systeme.
            user_prompt: Donnees et format attendu.
            temperature: Creativite (0.0-1.0).

        Returns:
            Texte de reponse du modele.
        """
        log.debug(f"Appel API Anthropic ({self.model})")

        response = self.client.messages.create(
            model=self.model,
            max_tokens=4096,
            system=system_prompt,
            messages=[
                {"role": "user", "content": user_prompt},
            ],
            temperature=temperature,
        )

        # La reponse Anthropic est une liste de blocs de contenu
        text = response.content[0].text
        log.debug(f"Reponse Anthropic : {len(text)} caracteres")
        return text
