"""Tests pour la couche IA (factory, parsing JSON, prompts)."""

import json
import pytest
from unittest.mock import patch, MagicMock

from src.ai import AIProviderFactory
from src.ai.base import AIProviderBase
from src.ai.openai_provider import OpenAIProvider
from src.ai.anthropic_provider import AnthropicProvider
from src.ai.gemini_provider import GeminiProvider


class TestAIProviderFactory:
    def test_create_openai(self):
        with patch("src.ai.openai_provider.OpenAI"):
            provider = AIProviderFactory.create("openai", "test-key", "gpt-4o")
            assert isinstance(provider, OpenAIProvider)

    def test_create_anthropic(self):
        with patch("src.ai.anthropic_provider.anthropic.Anthropic"):
            provider = AIProviderFactory.create("anthropic", "test-key", "claude-sonnet-4-20250514")
            assert isinstance(provider, AnthropicProvider)

    def test_create_gemini(self):
        with patch("src.ai.gemini_provider.genai.configure"):
            provider = AIProviderFactory.create("gemini", "test-key", "gemini-1.5-pro")
            assert isinstance(provider, GeminiProvider)

    def test_unknown_provider_raises(self):
        with pytest.raises(ValueError, match="Provider IA inconnu"):
            AIProviderFactory.create("unknown", "key", "model")

    def test_available_providers(self):
        providers = AIProviderFactory.available_providers()
        assert "openai" in providers
        assert "anthropic" in providers
        assert "gemini" in providers

    def test_case_insensitive(self):
        with patch("src.ai.openai_provider.OpenAI"):
            provider = AIProviderFactory.create("OpenAI", "test-key", "gpt-4o")
            assert isinstance(provider, OpenAIProvider)


class TestBaseProviderJSONParsing:
    """Teste le parsing JSON dans la classe de base."""

    def _create_mock_provider(self):
        """Cree un provider mock pour tester les methodes de base."""
        with patch("src.ai.openai_provider.OpenAI"):
            provider = OpenAIProvider(api_key="test", model="gpt-4o")
        return provider

    def test_parse_clean_json(self):
        provider = self._create_mock_provider()
        result = provider._parse_json('{"key": "value"}')
        assert result == {"key": "value"}

    def test_parse_json_with_markdown_wrapper(self):
        provider = self._create_mock_provider()
        text = '```json\n{"key": "value"}\n```'
        result = provider._parse_json(text)
        assert result == {"key": "value"}

    def test_parse_invalid_json_raises(self):
        provider = self._create_mock_provider()
        with pytest.raises(ValueError, match="JSON valide"):
            provider._parse_json("not json at all")

    def test_detect_quote_calls_api(self, sample_quote_email):
        provider = self._create_mock_provider()

        # Mock _call_api pour retourner un JSON de detection
        provider._call_api = MagicMock(return_value=json.dumps({
            "is_quote_request": True,
            "confidence": 0.95,
            "reasoning": "Le mail demande un devis"
        }))

        detection = provider.detect_quote(sample_quote_email)
        assert detection.is_quote_request is True
        assert detection.confidence == 0.95
        provider._call_api.assert_called_once()

    def test_analyze_quote_calls_api(self, sample_quote_email):
        provider = self._create_mock_provider()

        provider._call_api = MagicMock(return_value=json.dumps({
            "project_type": "e-commerce",
            "requirements": ["Site e-commerce"],
            "client_name": "Jean Dupont",
            "client_email": "jean@test.com",
            "summary": "Un site e-commerce",
            "budget_hints": "10000 EUR",
            "timeline_hints": "2 mois",
            "urgency_level": "medium",
            "technical_stack": ["Stripe"],
            "client_company": "Boutique Mode SA",
        }))

        analysis = provider.analyze_quote(sample_quote_email)
        assert analysis.project_type == "e-commerce"
        assert analysis.client_name == "Jean Dupont"
        assert len(analysis.requirements) > 0

    def test_generate_search_queries(self, sample_analysis):
        provider = self._create_mock_provider()

        provider._call_api = MagicMock(return_value=json.dumps({
            "queries": [
                "tarif site e-commerce france 2026",
                "prix creation boutique en ligne",
            ]
        }))

        queries = provider.generate_search_queries(sample_analysis)
        assert len(queries) == 2
        assert "tarif" in queries[0]
