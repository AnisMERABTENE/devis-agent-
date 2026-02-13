"""
Modeles de donnees pour les propositions commerciales.

Represente une proposition complete avec ses sections,
sa tarification et ses conditions, prete a etre rendue en PDF.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Optional


@dataclass
class ProposalSection:
    """Section individuelle d'une proposition commerciale.

    Chaque section a un titre et un contenu en markdown/HTML
    qui sera rendu dans le template PDF.

    Attributes:
        title: Titre de la section (ex: "Solution Proposee").
        content: Contenu detaille (supporte le markdown).
    """
    title: str
    content: str


@dataclass
class PricingItem:
    """Ligne de tarification dans le devis.

    Attributes:
        item: Description du poste (ex: "Phase 1 : Conception UX/UI").
        price: Prix en euros.
    """
    item: str
    price: float


@dataclass
class Proposal:
    """Proposition commerciale complete.

    Contient toutes les informations necessaires pour generer
    le PDF et envoyer la reponse par email.

    Attributes:
        reference: Numero de reference unique (ex: "DEV-2026-0214-001").
        client_name: Nom du contact client.
        client_company: Entreprise du client.
        client_email: Email du client.
        project_title: Titre du projet propose.
        date: Date de creation.
        validity_date: Date de fin de validite.
        sections: Sections detaillees de la proposition.
        total_price: Prix total TTC.
        currency: Devise (defaut: EUR).
        payment_terms: Conditions de paiement.
        timeline_estimate: Estimation du delai (ex: "6 a 8 semaines").
        pricing_breakdown: Detail des postes de tarification.
        original_email_id: ID Gmail de l'email d'origine (pour la reponse).
        pdf_path: Chemin vers le PDF genere (rempli apres generation).
    """
    reference: str
    client_name: str
    project_title: str
    original_email_id: str
    sections: list[ProposalSection] = field(default_factory=list)
    total_price: float = 0.0
    pricing_breakdown: list[PricingItem] = field(default_factory=list)
    timeline_estimate: str = ""
    client_company: Optional[str] = None
    client_email: str = ""
    currency: str = "EUR"
    payment_terms: str = "30% a la signature, 70% a la livraison"
    date: datetime = field(default_factory=datetime.now)
    validity_date: Optional[datetime] = None
    pdf_path: Optional[str] = None

    def __post_init__(self) -> None:
        """Calcule la date de validite si non fournie."""
        if self.validity_date is None:
            self.validity_date = self.date + timedelta(days=30)

    @property
    def formatted_price(self) -> str:
        """Prix formate pour l'affichage (ex: '4 500,00 EUR')."""
        return f"{self.total_price:,.2f} {self.currency}".replace(",", " ").replace(".", ",")

    @staticmethod
    def generate_reference() -> str:
        """Genere un numero de reference unique base sur la date.

        Format: DEV-AAAA-MMJJ-XXX (XXX = compteur journalier).
        """
        now = datetime.now()
        # Utilise le timestamp pour un identifiant unique dans la journee
        counter = int(now.timestamp()) % 1000
        return f"DEV-{now.year}-{now.month:02d}{now.day:02d}-{counter:03d}"
