"""Tests pour le module Gmail (parsing d'emails)."""

import pytest
from unittest.mock import MagicMock, patch
from src.gmail.monitor import GmailMonitor
from src.gmail.sender import GmailSender


class TestGmailMonitor:
    def test_mark_as_processed(self, tmp_path):
        """Verifie que les IDs traites sont sauvegardes et recharges."""
        processed_file = tmp_path / "processed.json"
        monitor = GmailMonitor(
            credentials_path="fake.json",
            token_path="fake_token.json",
            processed_file=str(processed_file),
        )

        monitor.mark_as_processed("msg-001")
        monitor.mark_as_processed("msg-002")

        assert "msg-001" in monitor._processed_ids
        assert "msg-002" in monitor._processed_ids

        # Recharger depuis le fichier
        monitor2 = GmailMonitor(
            credentials_path="fake.json",
            token_path="fake_token.json",
            processed_file=str(processed_file),
        )
        assert "msg-001" in monitor2._processed_ids
        assert "msg-002" in monitor2._processed_ids

    def test_extract_body_plain_text(self):
        """Teste l'extraction du corps texte brut."""
        monitor = GmailMonitor("fake.json", "fake_token.json")

        import base64
        text = "Bonjour, ceci est un test."
        encoded = base64.urlsafe_b64encode(text.encode()).decode()

        payload = {
            "mimeType": "text/plain",
            "body": {"data": encoded},
        }

        body_text, body_html = monitor._extract_body(payload)
        assert body_text == text
        assert body_html == ""

    def test_extract_body_multipart(self):
        """Teste l'extraction du corps depuis un email multipart."""
        monitor = GmailMonitor("fake.json", "fake_token.json")

        import base64
        text = "Version texte"
        html = "<p>Version HTML</p>"

        payload = {
            "mimeType": "multipart/alternative",
            "parts": [
                {
                    "mimeType": "text/plain",
                    "body": {"data": base64.urlsafe_b64encode(text.encode()).decode()},
                },
                {
                    "mimeType": "text/html",
                    "body": {"data": base64.urlsafe_b64encode(html.encode()).decode()},
                },
            ],
        }

        body_text, body_html = monitor._extract_body(payload)
        assert body_text == text
        assert body_html == html


class TestGmailSender:
    def test_make_reply_subject_adds_prefix(self):
        assert GmailSender._make_reply_subject("Demande de devis") == "Re: Demande de devis"

    def test_make_reply_subject_no_duplicate(self):
        assert GmailSender._make_reply_subject("Re: Demande de devis") == "Re: Demande de devis"

    def test_make_reply_subject_case_insensitive(self):
        assert GmailSender._make_reply_subject("RE: Test") == "RE: Test"
