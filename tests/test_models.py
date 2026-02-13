"""Tests des modeles de donnees."""

from datetime import datetime, timedelta
from src.models.email import EmailMessage, EmailAttachment
from src.models.quote import QuoteDetection, QuoteAnalysis
from src.models.proposal import Proposal, ProposalSection, PricingItem


class TestEmailMessage:
    def test_summary_property(self, sample_quote_email):
        assert "Jean Dupont" in sample_quote_email.summary
        assert "jean.dupont@boutique-mode.fr" in sample_quote_email.summary

    def test_has_attachments_false(self, sample_quote_email):
        assert sample_quote_email.has_attachments is False

    def test_has_attachments_true(self, sample_quote_email):
        sample_quote_email.attachments = [
            EmailAttachment(filename="doc.pdf", mime_type="application/pdf", data=b"", size=0)
        ]
        assert sample_quote_email.has_attachments is True


class TestQuoteDetection:
    def test_positive_detection(self):
        detection = QuoteDetection(is_quote_request=True, confidence=0.95, reasoning="test")
        assert detection.is_quote_request is True
        assert detection.confidence == 0.95

    def test_negative_detection(self):
        detection = QuoteDetection(is_quote_request=False, confidence=0.1, reasoning="spam")
        assert detection.is_quote_request is False


class TestQuoteAnalysis:
    def test_default_values(self):
        analysis = QuoteAnalysis(
            project_type="site-web",
            requirements=["Responsive"],
            client_name="Test",
            client_email="test@test.com",
            summary="Un site web.",
        )
        assert analysis.urgency_level == "medium"
        assert analysis.technical_stack == []
        assert analysis.budget_hints is None


class TestProposal:
    def test_generate_reference(self):
        ref = Proposal.generate_reference()
        assert ref.startswith("DEV-")
        assert str(datetime.now().year) in ref

    def test_formatted_price(self, sample_proposal):
        # 8500.00 EUR -> devrait contenir "8" et "EUR"
        assert "EUR" in sample_proposal.formatted_price
        assert "8" in sample_proposal.formatted_price

    def test_validity_date_auto_calculated(self):
        proposal = Proposal(
            reference="TEST-001",
            client_name="Test",
            project_title="Test",
            original_email_id="test",
        )
        # La date de validite doit etre 30 jours apres la creation
        expected = proposal.date + timedelta(days=30)
        assert proposal.validity_date.date() == expected.date()

    def test_pricing_breakdown(self, sample_proposal):
        total = sum(item.price for item in sample_proposal.pricing_breakdown)
        assert total == 8500.0
