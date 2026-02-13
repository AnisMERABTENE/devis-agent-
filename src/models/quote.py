"""
Modeles de donnees pour l'analyse des devis.

Represente les resultats structures de l'analyse IA :
detection, analyse detaillee et etude de marche.
"""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class QuoteDetection:
    """Resultat de la detection : est-ce un devis ?

    L'IA analyse l'email et determine avec un score de confiance
    si c'est une demande de devis ou un email ordinaire.

    Attributes:
        is_quote_request: True si l'IA considere que c'est un devis.
        confidence: Score de confiance entre 0.0 et 1.0.
        reasoning: Explication de la decision (pour le debug/audit).
    """
    is_quote_request: bool
    confidence: float
    reasoning: str


@dataclass
class QuoteAnalysis:
    """Analyse detaillee d'une demande de devis.

    Extraction structuree des besoins du client, du type de projet,
    des contraintes et des informations de contact.

    Attributes:
        project_type: Type de projet (site-vitrine, e-commerce, app mobile, etc.).
        requirements: Liste des exigences specifiques du client.
        budget_hints: Indices sur le budget mentionne (ou None).
        timeline_hints: Indices sur les delais (ou None).
        client_name: Nom du contact client.
        client_company: Nom de l'entreprise (ou None).
        client_email: Email du client.
        urgency_level: Niveau d'urgence (low, medium, high).
        technical_stack: Technologies mentionnees ou detectees.
        summary: Resume en un paragraphe du besoin client.
    """
    project_type: str
    requirements: list[str]
    client_name: str
    client_email: str
    summary: str
    budget_hints: Optional[str] = None
    timeline_hints: Optional[str] = None
    client_company: Optional[str] = None
    urgency_level: str = "medium"
    technical_stack: list[str] = field(default_factory=list)


@dataclass
class MarketResearch:
    """Resultats de l'etude de marche.

    L'agent IA genere des requetes de recherche, les execute
    via SerpAPI/Tavily, puis synthetise les resultats pour
    obtenir des fourchettes de prix et des insights competitifs.

    Attributes:
        similar_projects: Projets similaires trouves avec prix.
        average_market_price: Prix moyen du marche (ou None).
        price_range_low: Fourchette basse.
        price_range_high: Fourchette haute.
        competitive_insights: Insights strategiques pour le positionnement.
        search_queries_used: Requetes utilisees (pour l'audit).
        raw_results: Resultats bruts des recherches.
    """
    similar_projects: list[dict] = field(default_factory=list)
    average_market_price: Optional[float] = None
    price_range_low: Optional[float] = None
    price_range_high: Optional[float] = None
    competitive_insights: list[str] = field(default_factory=list)
    search_queries_used: list[str] = field(default_factory=list)
    raw_results: list[dict] = field(default_factory=list)
