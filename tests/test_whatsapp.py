"""Tests pour le module WhatsApp (webhook)."""

import pytest
from unittest.mock import MagicMock

from src.whatsapp.webhook import (
    app,
    register_pending,
    get_pending_count,
    _pending,
    _approval_callbacks,
    _lock,
    APPROVAL_KEYWORDS,
    REJECTION_KEYWORDS,
)
from src.models.proposal import Proposal
from src.models.email import EmailMessage


@pytest.fixture(autouse=True)
def clear_pending():
    """Nettoie l'etat du webhook entre chaque test."""
    with _lock:
        _pending.clear()
        _approval_callbacks.clear()
    yield
    with _lock:
        _pending.clear()
        _approval_callbacks.clear()


@pytest.fixture
def client():
    """Client de test Flask."""
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


class TestWebhookApproval:
    def test_register_pending(self, sample_proposal, sample_quote_email):
        callback = MagicMock()
        register_pending("msg-001", sample_proposal, sample_quote_email, callback)

        assert get_pending_count() == 1
        assert "msg-001" in _pending

    def test_approve_via_webhook(self, client, sample_proposal, sample_quote_email):
        callback = MagicMock()
        register_pending("msg-001", sample_proposal, sample_quote_email, callback)

        response = client.post("/webhook/whatsapp", data={
            "Body": "ok",
            "From": "whatsapp:+33612345678",
        })

        assert response.status_code == 200
        assert b"approuv" in response.data.lower()
        assert _pending["msg-001"]["status"] == "approved"

    def test_reject_via_webhook(self, client, sample_proposal, sample_quote_email):
        callback = MagicMock()
        register_pending("msg-001", sample_proposal, sample_quote_email, callback)

        response = client.post("/webhook/whatsapp", data={
            "Body": "non",
            "From": "whatsapp:+33612345678",
        })

        assert response.status_code == 200
        assert b"refus" in response.data.lower()
        assert _pending["msg-001"]["status"] == "rejected"

    def test_unknown_command_shows_help(self, client, sample_proposal, sample_quote_email):
        callback = MagicMock()
        register_pending("msg-001", sample_proposal, sample_quote_email, callback)

        response = client.post("/webhook/whatsapp", data={
            "Body": "hello",
            "From": "whatsapp:+33612345678",
        })

        assert response.status_code == 200
        assert b"Commandes" in response.data

    def test_no_pending_proposals(self, client):
        response = client.post("/webhook/whatsapp", data={
            "Body": "ok",
            "From": "whatsapp:+33612345678",
        })

        assert response.status_code == 200
        assert b"Aucun" in response.data


class TestKeywords:
    def test_approval_keywords_are_lowercase(self):
        for keyword in APPROVAL_KEYWORDS:
            assert keyword == keyword.lower()

    def test_rejection_keywords_are_lowercase(self):
        for keyword in REJECTION_KEYWORDS:
            assert keyword == keyword.lower()

    def test_no_overlap_between_approval_and_rejection(self):
        overlap = APPROVAL_KEYWORDS & REJECTION_KEYWORDS
        assert len(overlap) == 0, f"Mots-cles en commun : {overlap}"
