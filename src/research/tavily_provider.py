"""
Provider de recherche Tavily.

Tavily est un moteur de recherche optimise pour les agents IA :
il retourne directement du contenu structure et pertinent,
sans le bruit des resultats Google classiques.
Plan gratuit : 1000 recherches/mois.
"""

from tavily import TavilyClient

from src.research.base import SearchProviderBase
from src.utils.logger import get_logger

log = get_logger("Tavily")


class TavilyProvider(SearchProviderBase):
    """Recherche web via Tavily (optimise pour les agents IA).

    Args:
        api_key: Cle API Tavily.
    """

    def __init__(self, api_key: str) -> None:
        super().__init__(api_key)
        self.client = TavilyClient(api_key=api_key)

    def search(self, query: str, num_results: int = 5) -> list[dict]:
        """Execute une recherche via l'API Tavily.

        Tavily retourne des resultats avec du contenu deja
        extrait et resume, ce qui est ideal pour l'analyse IA.

        Args:
            query: Requete de recherche.
            num_results: Nombre de resultats.

        Returns:
            Liste de resultats structures.
        """
        response = self.client.search(
            query=query,
            max_results=num_results,
            search_depth="advanced",  # Resultats plus detailles
            include_answer=False,     # On veut les sources, pas un resume
        )

        results = response.get("results", [])

        return [
            {
                "title": r.get("title", ""),
                "url": r.get("url", ""),
                "snippet": r.get("content", ""),
            }
            for r in results[:num_results]
        ]
