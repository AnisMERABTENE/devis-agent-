"""
Provider de recherche SerpAPI (Google Search).

Utilise l'API SerpAPI pour effectuer des recherches Google
et extraire les resultats organiques. Plan gratuit : 100 req/mois.
"""

from serpapi import GoogleSearch

from src.research.base import SearchProviderBase
from src.utils.logger import get_logger

log = get_logger("SerpAPI")


class SerpAPIProvider(SearchProviderBase):
    """Recherche web via SerpAPI (Google Search).

    Args:
        api_key: Cle API SerpAPI.
    """

    def search(self, query: str, num_results: int = 5) -> list[dict]:
        """Execute une recherche Google via SerpAPI.

        Cible le marche francais (gl=fr, hl=fr) pour obtenir
        des resultats pertinents en francais.

        Args:
            query: Requete de recherche.
            num_results: Nombre de resultats.

        Returns:
            Liste de resultats structures.
        """
        search = GoogleSearch({
            "q": query,
            "api_key": self.api_key,
            "num": num_results,
            "gl": "fr",        # Pays : France
            "hl": "fr",        # Langue : francais
            "google_domain": "google.fr",
        })

        results = search.get_dict()
        organic = results.get("organic_results", [])

        return [
            {
                "title": r.get("title", ""),
                "url": r.get("link", ""),
                "snippet": r.get("snippet", ""),
            }
            for r in organic[:num_results]
        ]
