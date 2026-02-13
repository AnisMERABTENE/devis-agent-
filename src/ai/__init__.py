"""
Factory pour les providers IA.

Resout le bon provider (OpenAI, Anthropic, Gemini) a partir
de la configuration et retourne une instance prete a l'emploi.
"""

from src.ai.base import AIProviderBase
from src.ai.openai_provider import OpenAIProvider
from src.ai.anthropic_provider import AnthropicProvider
from src.ai.gemini_provider import GeminiProvider

# Registre des providers disponibles
_PROVIDERS: dict[str, type[AIProviderBase]] = {
    "openai": OpenAIProvider,
    "anthropic": AnthropicProvider,
    "gemini": GeminiProvider,
}


class AIProviderFactory:
    """Factory pour creer le bon provider IA depuis la config."""

    @staticmethod
    def create(provider_name: str, api_key: str, model: str) -> AIProviderBase:
        """Instancie le provider IA correspondant au nom.

        Args:
            provider_name: Nom du provider (openai, anthropic, gemini).
            api_key: Cle API du provider.
            model: Identifiant du modele a utiliser.

        Returns:
            Instance du provider prete a l'emploi.

        Raises:
            ValueError: Si le nom du provider est inconnu.
        """
        cls = _PROVIDERS.get(provider_name.lower())
        if not cls:
            available = ", ".join(_PROVIDERS.keys())
            raise ValueError(
                f"Provider IA inconnu : '{provider_name}'. "
                f"Disponibles : {available}"
            )
        return cls(api_key=api_key, model=model)

    @staticmethod
    def available_providers() -> list[str]:
        """Liste les noms des providers disponibles."""
        return list(_PROVIDERS.keys())
