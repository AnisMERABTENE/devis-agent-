"""
Fixtures partagees pour les tests.

Fournit des objets de test reutilisables (emails, propositions, etc.)
pour eviter la duplication dans les fichiers de test.
"""

import pytest
from datetime import datetime

from src.models.email import EmailMessage, EmailAttachment
from src.models.quote import QuoteDetection, QuoteAnalysis, MarketResearch
from src.models.proposal import Proposal, ProposalSection, PricingItem


@pytest.fixture
def sample_quote_email() -> EmailMessage:
    """Email de demande de devis typique."""
    return EmailMessage(
        message_id="msg-001",
        thread_id="thread-001",
        from_address="jean.dupont@boutique-mode.fr",
        from_name="Jean Dupont",
        to_address="contact@monentreprise.fr",
        subject="Demande de devis - Site e-commerce",
        body_text=(
            "Bonjour,\n\n"
            "Nous cherchons un prestataire pour la creation d'un site e-commerce "
            "pour notre boutique de vetements. Nous avons besoin d'environ 200 produits, "
            "un systeme de paiement Stripe, et une interface d'administration.\n\n"
            "Notre budget est d'environ 10 000 EUR et nous aimerions "
            "que le site soit pret d'ici 2 mois.\n\n"
            "Pourriez-vous nous faire un devis ?\n\n"
            "Cordialement,\nJean Dupont\nBoutique Mode SA"
        ),
        received_at=datetime(2026, 2, 14, 10, 30),
    )


@pytest.fixture
def sample_spam_email() -> EmailMessage:
    """Email non-devis (newsletter)."""
    return EmailMessage(
        message_id="msg-002",
        thread_id="thread-002",
        from_address="newsletter@marketing.com",
        from_name="Marketing Corp",
        to_address="contact@monentreprise.fr",
        subject="Les meilleures offres de la semaine !",
        body_text="Decouvrez nos offres exceptionnelles...",
        received_at=datetime(2026, 2, 14, 11, 0),
    )


@pytest.fixture
def sample_analysis() -> QuoteAnalysis:
    """Analyse de devis typique."""
    return QuoteAnalysis(
        project_type="e-commerce",
        requirements=[
            "Site e-commerce avec catalogue de 200 produits",
            "Systeme de paiement Stripe",
            "Interface d'administration",
            "Design responsive",
        ],
        client_name="Jean Dupont",
        client_email="jean.dupont@boutique-mode.fr",
        client_company="Boutique Mode SA",
        budget_hints="environ 10 000 EUR",
        timeline_hints="pret d'ici 2 mois",
        urgency_level="medium",
        technical_stack=["Stripe", "e-commerce"],
        summary="Creation d'un site e-commerce pour boutique de vetements avec 200 produits.",
    )


@pytest.fixture
def sample_research() -> MarketResearch:
    """Etude de marche typique."""
    return MarketResearch(
        similar_projects=[
            {"description": "Site e-commerce basique", "price_range": "5000-8000 EUR", "source_url": "https://example.com/1"},
            {"description": "Site e-commerce premium", "price_range": "10000-15000 EUR", "source_url": "https://example.com/2"},
        ],
        average_market_price=9500,
        price_range_low=5000,
        price_range_high=15000,
        competitive_insights=[
            "Le marche francais du e-commerce est en croissance",
            "Les tarifs freelance varient de 300 a 600 EUR/jour",
        ],
        search_queries_used=["tarif site e-commerce france 2026"],
    )


@pytest.fixture
def sample_proposal() -> Proposal:
    """Proposition commerciale typique."""
    return Proposal(
        reference="DEV-2026-0214-001",
        client_name="Jean Dupont",
        client_company="Boutique Mode SA",
        client_email="jean.dupont@boutique-mode.fr",
        project_title="Creation Site E-commerce Boutique Mode",
        original_email_id="msg-001",
        sections=[
            ProposalSection(title="Contexte", content="Vous souhaitez creer un site e-commerce..."),
            ProposalSection(title="Solution", content="Nous proposons une solution sur mesure..."),
        ],
        total_price=8500.00,
        pricing_breakdown=[
            PricingItem(item="Phase 1 : Conception", price=2000),
            PricingItem(item="Phase 2 : Developpement", price=5500),
            PricingItem(item="Phase 3 : Deploiement", price=1000),
        ],
        timeline_estimate="6 a 8 semaines",
    )
