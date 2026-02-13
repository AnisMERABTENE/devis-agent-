"""Modeles de donnees pour le pipeline Devis-Agent."""

from src.models.email import EmailMessage, EmailAttachment
from src.models.quote import QuoteDetection, QuoteAnalysis, MarketResearch
from src.models.proposal import Proposal, ProposalSection

__all__ = [
    "EmailMessage",
    "EmailAttachment",
    "QuoteDetection",
    "QuoteAnalysis",
    "MarketResearch",
    "Proposal",
    "ProposalSection",
]
