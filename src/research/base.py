"""
Classe abstraite pour les providers de recherche web.

Definit l'interface commune pour SerpAPI et Tavily.
La methode publique research_market() est implementee ici
et appelle search() qui est abstraite.
"""

from abc import ABC, abstractmethod

from src.utils.logger import get_logger

log = get_logger("Search")


class SearchProviderBase(ABC):
    """Classe abstraite pour les providers de recherche web.

    Args:
        api_key: Cle API du service de recherche.
    """

    def __init__(self, api_key: str) -> None:
        self.api_key = api_key

    @property
    def name(self) -> str:
        """Nom du provider pour le logging."""
        return self.__class__.__name__

    @abstractmethod
    def search(self, query: str, num_results: int = 5) -> list[dict]:
        """Execute une recherche web et retourne des resultats structures.

        Args:
            query: Requete de recherche.
            num_results: Nombre de resultats souhaites.

        Returns:
            Liste de dictionnaires avec les cles :
            - title (str): Titre de la page
            - url (str): URL de la page
            - snippet (str): Extrait du contenu
        """

    def research_market(
        self,
        queries: list[str],
        num_results_per_query: int = 5,
    ) -> list[dict]:
        """Execute plusieurs recherches et agregue les resultats.

        Chaque requete cible un aspect different du marche
        (tarifs, projets similaires, tendances).

        Args:
            queries: Liste de requetes generees par l'IA.
            num_results_per_query: Resultats par requete.

        Returns:
            Tous les resultats agreg.
        """
        all_results = []
        seen_urls = set()  # Deduplication par URL

        for query in queries:
            log.info(f"[{self.name}] Recherche : {query}")
            try:
                results = self.search(query, num_results_per_query)
                for r in results:
                    url = r.get("url", "")
                    if url not in seen_urls:
                        seen_urls.add(url)
                        all_results.append(r)
            except Exception as e:
                # Un echec de recherche ne doit pas bloquer le pipeline
                log.warning(f"[{self.name}] Echec de la recherche '{query}': {e}")

        log.info(f"[{self.name}] {len(all_results)} resultats uniques trouves")
        return all_results
