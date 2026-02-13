"""
Classe abstraite pour les providers IA.

Implemente le Template Method pattern : la logique commune
(formatage des prompts, parsing JSON, gestion d'erreurs)
est dans la classe de base. Les sous-classes n'implementent
que _call_api() pour leur API specifique.
"""

import json
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Optional

from src.models.email import EmailMessage
from src.models.quote import QuoteDetection, QuoteAnalysis, MarketResearch
from src.models.proposal import Proposal, ProposalSection, PricingItem
from src.ai import prompts
from src.utils.logger import get_logger

log = get_logger("AI")


class AIProviderBase(ABC):
    """Classe abstraite pour les providers IA (OpenAI, Anthropic, Gemini).

    Les methodes publiques (detect_quote, analyze_quote, etc.) sont
    implementees ici avec la logique de prompt + parsing. Seule la
    methode _call_api() est abstraite et doit etre implementee par
    chaque provider concret.

    Args:
        api_key: Cle API du provider.
        model: Identifiant du modele (ex: "gpt-4o", "claude-sonnet-4-20250514").
    """

    def __init__(self, api_key: str, model: str) -> None:
        self.api_key = api_key
        self.model = model

    @property
    def name(self) -> str:
        """Nom du provider pour le logging."""
        return self.__class__.__name__

    @abstractmethod
    def _call_api(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.3,
    ) -> str:
        """Envoie un prompt a l'API et retourne la reponse brute.

        C'est la seule methode que les sous-classes doivent implementer.

        Args:
            system_prompt: Instructions systeme (persona, regles).
            user_prompt: Donnees utilisateur (email, contexte).
            temperature: Creativite (0.0 = deterministe, 1.0 = creatif).

        Returns:
            Texte de reponse brut du modele.
        """

    def _parse_json(self, text: str) -> dict:
        """Parse la reponse JSON du modele avec nettoyage.

        Les modeles ajoutent parfois des backticks markdown autour
        du JSON. On les retire avant de parser.

        Args:
            text: Texte brut de la reponse.

        Returns:
            Dictionnaire Python parse.

        Raises:
            ValueError: Si le JSON est invalide.
        """
        cleaned = text.strip()
        # Retirer les blocs markdown ```json ... ```
        if cleaned.startswith("```"):
            lines = cleaned.split("\n")
            # Enlever la premiere ligne (```json) et la derniere (```)
            lines = [l for l in lines if not l.strip().startswith("```")]
            cleaned = "\n".join(lines)

        try:
            return json.loads(cleaned)
        except json.JSONDecodeError as e:
            log.error(f"Echec du parsing JSON : {e}\nReponse brute : {text[:500]}")
            raise ValueError(f"La reponse de l'IA n'est pas du JSON valide : {e}")

    # ── ETAPE 1 : Detection ────────────────────────────────────

    def detect_quote(self, email: EmailMessage) -> QuoteDetection:
        """Analyse si un email est une demande de devis.

        Utilise un prompt de classification binaire avec score
        de confiance pour filtrer les faux positifs.

        Args:
            email: Email a analyser.

        Returns:
            QuoteDetection avec le resultat et le score.
        """
        log.info(f"[{self.name}] Detection de devis pour : {email.subject}")

        user_prompt = prompts.DETECTION_USER.format(
            from_name=email.from_name,
            from_address=email.from_address,
            subject=email.subject,
            received_at=email.received_at or "Non disponible",
            body_text=email.body_text[:3000],  # Limiter pour les emails longs
        )

        response = self._call_api(
            system_prompt=prompts.DETECTION_SYSTEM,
            user_prompt=user_prompt,
            temperature=0.1,  # Bas pour maximiser la precision
        )

        data = self._parse_json(response)
        return QuoteDetection(
            is_quote_request=data.get("is_quote_request", False),
            confidence=float(data.get("confidence", 0.0)),
            reasoning=data.get("reasoning", ""),
        )

    # ── ETAPE 2 : Analyse ─────────────────────────────────────

    def analyze_quote(self, email: EmailMessage) -> QuoteAnalysis:
        """Extrait les exigences structurees d'un email de devis.

        Args:
            email: Email confirme comme demande de devis.

        Returns:
            QuoteAnalysis avec le type de projet, les exigences, etc.
        """
        log.info(f"[{self.name}] Analyse du devis : {email.subject}")

        # Note sur les pieces jointes pour enrichir l'analyse
        attachments_note = ""
        if email.has_attachments:
            names = ", ".join(a.filename for a in email.attachments)
            attachments_note = f"Pièces jointes : {names}"

        user_prompt = prompts.ANALYSIS_USER.format(
            from_name=email.from_name,
            from_address=email.from_address,
            subject=email.subject,
            body_text=email.body_text[:5000],
            attachments_note=attachments_note,
        )

        response = self._call_api(
            system_prompt=prompts.ANALYSIS_SYSTEM,
            user_prompt=user_prompt,
            temperature=0.2,
        )

        data = self._parse_json(response)
        return QuoteAnalysis(
            project_type=data.get("project_type", "inconnu"),
            requirements=data.get("requirements", []),
            budget_hints=data.get("budget_hints"),
            timeline_hints=data.get("timeline_hints"),
            client_name=data.get("client_name", email.from_name),
            client_company=data.get("client_company"),
            client_email=data.get("client_email", email.from_address),
            urgency_level=data.get("urgency_level", "medium"),
            technical_stack=data.get("technical_stack", []),
            summary=data.get("summary", ""),
        )

    # ── ETAPE 3 : Requetes de recherche ───────────────────────

    def generate_search_queries(self, analysis: QuoteAnalysis) -> list[str]:
        """Genere des requetes de recherche web pour l'etude de marche.

        L'IA cree des requetes ciblees en francais pour trouver
        les prix du marche pour des projets similaires.

        Args:
            analysis: Analyse du devis.

        Returns:
            Liste de 3 a 5 requetes de recherche.
        """
        log.info(f"[{self.name}] Generation des requetes de recherche")

        user_prompt = prompts.SEARCH_QUERIES_USER.format(
            project_type=analysis.project_type,
            requirements=", ".join(analysis.requirements[:10]),
            technical_stack=", ".join(analysis.technical_stack),
            summary=analysis.summary,
        )

        response = self._call_api(
            system_prompt=prompts.SEARCH_QUERIES_SYSTEM,
            user_prompt=user_prompt,
            temperature=0.3,
        )

        data = self._parse_json(response)
        queries = data.get("queries", [])
        log.info(f"[{self.name}] {len(queries)} requetes generees")
        return queries

    # ── ETAPE 4 : Synthese marche ─────────────────────────────

    def synthesize_market_research(
        self,
        analysis: QuoteAnalysis,
        search_results: list[dict],
    ) -> MarketResearch:
        """Synthetise les resultats de recherche en intelligence tarifaire.

        Args:
            analysis: Analyse du devis.
            search_results: Resultats bruts des recherches web.

        Returns:
            MarketResearch avec fourchettes de prix et insights.
        """
        log.info(f"[{self.name}] Synthese de l'etude de marche")

        # Formater les resultats de recherche pour le prompt
        formatted = "\n".join(
            f"- {r.get('title', 'N/A')} : {r.get('snippet', 'N/A')} (source: {r.get('url', 'N/A')})"
            for r in search_results[:20]  # Limiter a 20 resultats
        )

        user_prompt = prompts.MARKET_SYNTHESIS_USER.format(
            project_type=analysis.project_type,
            search_results=formatted or "Aucun résultat trouvé",
            requirements_summary=analysis.summary,
        )

        response = self._call_api(
            system_prompt=prompts.MARKET_SYNTHESIS_SYSTEM,
            user_prompt=user_prompt,
            temperature=0.3,
        )

        data = self._parse_json(response)
        return MarketResearch(
            similar_projects=data.get("similar_projects", []),
            average_market_price=data.get("average_market_price"),
            price_range_low=data.get("price_range_low"),
            price_range_high=data.get("price_range_high"),
            competitive_insights=data.get("competitive_insights", []),
            raw_results=search_results,
        )

    # ── ETAPE 5 : Generation de la proposition ────────────────

    def generate_proposal(
        self,
        analysis: QuoteAnalysis,
        research: MarketResearch,
        company_info: dict,
        proposal_config: dict,
    ) -> Proposal:
        """Genere une proposition commerciale complete.

        Utilise l'analyse du devis, l'etude de marche et les infos
        entreprise pour creer une proposition persuasive et taillee
        sur mesure pour le client.

        Args:
            analysis: Analyse structuree du devis.
            research: Resultats de l'etude de marche.
            company_info: Infos entreprise depuis config.yaml.
            proposal_config: Parametres de proposition (marge, validite, etc.).

        Returns:
            Proposal complete prete pour la generation PDF.
        """
        log.info(f"[{self.name}] Generation de la proposition commerciale")

        user_prompt = prompts.PROPOSAL_USER.format(
            client_name=analysis.client_name,
            client_company=analysis.client_company or "Non spécifié",
            project_type=analysis.project_type,
            requirements_list="\n".join(f"- {r}" for r in analysis.requirements),
            budget_hints=analysis.budget_hints or "Non mentionné",
            timeline_hints=analysis.timeline_hints or "Non mentionné",
            urgency_level=analysis.urgency_level,
            average_market_price=research.average_market_price or "Non disponible",
            price_range_low=research.price_range_low or "N/A",
            price_range_high=research.price_range_high or "N/A",
            similar_projects=json.dumps(research.similar_projects[:5], ensure_ascii=False),
            competitive_insights="\n".join(f"- {i}" for i in research.competitive_insights),
            company_name=company_info.get("name", ""),
            company_tagline=company_info.get("tagline", ""),
            margin_percent=proposal_config.get("default_margin_percent", 35),
            payment_terms=proposal_config.get("payment_terms", ""),
            validity_days=proposal_config.get("validity_days", 30),
        )

        response = self._call_api(
            system_prompt=prompts.PROPOSAL_SYSTEM,
            user_prompt=user_prompt,
            temperature=0.7,  # Plus creatif pour la redaction commerciale
        )

        data = self._parse_json(response)

        # Construire les sections
        sections = [
            ProposalSection(title=s["title"], content=s["content"])
            for s in data.get("sections", [])
        ]

        # Construire les lignes de tarification
        pricing = [
            PricingItem(item=p["item"], price=float(p["price"]))
            for p in data.get("pricing_breakdown", [])
        ]

        return Proposal(
            reference=Proposal.generate_reference(),
            client_name=analysis.client_name,
            client_company=analysis.client_company,
            client_email=analysis.client_email,
            project_title=data.get("project_title", f"Projet {analysis.project_type}"),
            sections=sections,
            total_price=float(data.get("total_price", 0)),
            pricing_breakdown=pricing,
            timeline_estimate=data.get("timeline_estimate", ""),
            payment_terms=proposal_config.get("payment_terms", ""),
            original_email_id="",  # Sera rempli par l'agent
        )

    # ── ETAPE 6 : Corps email de reponse ──────────────────────

    def generate_email_reply(
        self,
        proposal: Proposal,
        company_info: dict,
    ) -> str:
        """Genere le corps HTML de l'email de reponse.

        Args:
            proposal: Proposition commerciale generee.
            company_info: Infos entreprise.

        Returns:
            Corps HTML de l'email.
        """
        log.info(f"[{self.name}] Generation du corps de l'email de reponse")

        user_prompt = prompts.EMAIL_REPLY_USER.format(
            client_name=proposal.client_name,
            project_title=proposal.project_title,
            total_price=f"{proposal.total_price:,.0f}",
            company_name=company_info.get("name", ""),
            company_email=company_info.get("email", ""),
            company_phone=company_info.get("phone", ""),
        )

        return self._call_api(
            system_prompt=prompts.EMAIL_REPLY_SYSTEM,
            user_prompt=user_prompt,
            temperature=0.5,
        )
