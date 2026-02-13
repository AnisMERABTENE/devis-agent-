"""
Orchestrateur principal du pipeline Devis-Agent.

C'est le cerveau du systeme : il enchaine toutes les etapes
du pipeline (detection → analyse → recherche → generation →
PDF → WhatsApp → email) et gere la boucle de surveillance.
"""

import time
from dataclasses import asdict

from src.config import Config, load_config
from src.ai import AIProviderFactory
from src.ai.base import AIProviderBase
from src.gmail.monitor import GmailMonitor
from src.gmail.sender import GmailSender
from src.research.base import SearchProviderBase
from src.research.serpapi_provider import SerpAPIProvider
from src.research.tavily_provider import TavilyProvider
from src.pdf.generator import PDFGenerator
from src.whatsapp.notifier import WhatsAppNotifier
from src.whatsapp import webhook
from src.models.email import EmailMessage
from src.models.proposal import Proposal
from src.utils.logger import get_logger

log = get_logger("Agent")


class DevisAgent:
    """Orchestrateur principal du pipeline de reponse aux devis.

    Pipeline complet :
    1. Surveiller Gmail pour les nouveaux emails
    2. Demander a l'IA : "Est-ce un devis ?"
    3. Si oui : extraire les exigences avec l'IA
    4. Rechercher les prix du marche via web
    5. Generer une proposition commerciale avec l'IA
    6. Creer le PDF
    7. Envoyer sur WhatsApp pour validation
    8. Attendre la reponse "ok"
    9. Repondre a l'email original avec le PDF

    Args:
        config: Configuration complete de l'application.
    """

    def __init__(self, config: Config) -> None:
        self.config = config

        # Initialiser les composants
        self.ai = self._create_ai_provider()
        self.gmail = GmailMonitor(
            credentials_path=config.gmail_credentials_path,
            token_path=config.gmail_token_path,
        )
        self.search = self._create_search_provider()
        self.pdf = PDFGenerator(
            templates_dir=str(config.templates_dir),
            output_dir=str(config.data_dir / "proposals"),
            company_info=asdict(config.company),
            pdf_config=asdict(config.pdf),
        )
        self.whatsapp = WhatsAppNotifier(
            account_sid=config.twilio_account_sid,
            auth_token=config.twilio_auth_token,
            from_number=config.twilio_whatsapp_from,
            to_number=config.whatsapp_to,
        )

    def _create_ai_provider(self) -> AIProviderBase:
        """Instancie le provider IA depuis la config.

        Returns:
            Provider IA configure (OpenAI, Anthropic ou Gemini).
        """
        provider = self.config.ai_provider
        log.info(f"Provider IA : {provider}")

        # Recuperer la cle et le modele du provider actif
        key_map = {
            "openai": (self.config.openai_api_key, self.config.openai_model),
            "anthropic": (self.config.anthropic_api_key, self.config.anthropic_model),
            "gemini": (self.config.gemini_api_key, self.config.gemini_model),
        }

        api_key, model = key_map.get(provider, ("", ""))
        if not api_key:
            raise ValueError(
                f"Cle API manquante pour le provider '{provider}'. "
                f"Configurez-la dans .env"
            )

        return AIProviderFactory.create(provider, api_key, model)

    def _create_search_provider(self) -> SearchProviderBase:
        """Instancie le provider de recherche web.

        Returns:
            Provider de recherche (Tavily ou SerpAPI).
        """
        provider = self.config.search_provider
        log.info(f"Provider de recherche : {provider}")

        if provider == "tavily":
            if not self.config.tavily_api_key:
                raise ValueError("Cle API Tavily manquante. Configurez TAVILY_API_KEY dans .env")
            return TavilyProvider(self.config.tavily_api_key)
        elif provider == "serpapi":
            if not self.config.serpapi_key:
                raise ValueError("Cle API SerpAPI manquante. Configurez SERPAPI_KEY dans .env")
            return SerpAPIProvider(self.config.serpapi_key)
        else:
            raise ValueError(f"Provider de recherche inconnu : {provider}")

    def run(self) -> None:
        """Lance la boucle principale de surveillance.

        Demarre le webhook WhatsApp en arriere-plan puis
        boucle indefiniment en verifiant Gmail a intervalles reguliers.
        """
        log.info("=== Devis-Agent demarre ===")

        # Demarrer le webhook WhatsApp en arriere-plan
        webhook.start_webhook_server(
            host=self.config.webhook_host,
            port=self.config.webhook_port,
        )

        # Authentifier Gmail
        self.gmail.authenticate()

        log.info(
            f"Surveillance active — verification toutes les "
            f"{self.config.agent.check_interval_seconds}s"
        )

        while True:
            try:
                self.check_once()
            except KeyboardInterrupt:
                log.info("Arret demande par l'utilisateur")
                break
            except Exception as e:
                # Ne pas planter la boucle pour une erreur transitoire
                log.error(f"Erreur dans le cycle : {e}")

            time.sleep(self.config.agent.check_interval_seconds)

    def check_once(self) -> list[dict]:
        """Execute un seul cycle de verification.

        Recupere les nouveaux emails, les traite et retourne
        les resultats. Utile pour le mode "one-shot" (CLI: check).

        Returns:
            Liste des resultats de traitement.
        """
        if not self.gmail.service:
            self.gmail.authenticate()

        emails = self.gmail.fetch_new_emails(
            max_results=self.config.agent.max_emails_per_cycle,
        )

        results = []
        for email in emails:
            result = self._process_email(email)
            results.append(result)
            # Marquer comme traite meme en cas d'echec pour eviter les boucles
            self.gmail.mark_as_processed(email.message_id)

        return results

    def _process_email(self, email: EmailMessage) -> dict:
        """Traite un seul email a travers le pipeline complet.

        Args:
            email: Email a analyser.

        Returns:
            Dictionnaire avec le resultat du traitement.
        """
        log.info(f"--- Traitement : {email.summary} ---")

        # ── ETAPE 1 : Detection ──
        detection = self.ai.detect_quote(email)
        log.info(
            f"Detection : {'DEVIS' if detection.is_quote_request else 'PAS UN DEVIS'} "
            f"(confiance: {detection.confidence:.0%}) — {detection.reasoning}"
        )

        if not detection.is_quote_request:
            return {"email": email.subject, "status": "not_a_quote", "confidence": detection.confidence}

        if detection.confidence < self.config.agent.confidence_threshold:
            log.warning(f"Confiance trop basse ({detection.confidence:.0%}), on ignore")
            return {"email": email.subject, "status": "low_confidence", "confidence": detection.confidence}

        # ── ETAPE 2 : Analyse ──
        analysis = self.ai.analyze_quote(email)
        log.info(f"Analyse : {analysis.project_type} — {analysis.summary[:100]}...")

        # ── ETAPE 3 : Recherche marche ──
        search_queries = self.ai.generate_search_queries(analysis)
        raw_results = self.search.research_market(search_queries)
        research = self.ai.synthesize_market_research(analysis, raw_results)
        log.info(
            f"Marche : {research.price_range_low}-{research.price_range_high} EUR "
            f"(moyenne: {research.average_market_price} EUR)"
        )

        # ── ETAPE 4 : Generation proposition ──
        proposal = self.ai.generate_proposal(
            analysis=analysis,
            research=research,
            company_info=asdict(self.config.company),
            proposal_config=asdict(self.config.proposal),
        )
        proposal.original_email_id = email.message_id
        proposal.client_email = email.from_address
        log.info(f"Proposition generee : {proposal.reference} — {proposal.formatted_price}")

        # ── ETAPE 5 : PDF ──
        pdf_path = self.pdf.generate(proposal)
        log.info(f"PDF cree : {pdf_path}")

        # ── ETAPE 6 : WhatsApp ──
        self.whatsapp.send_proposal_notification(proposal)

        # Enregistrer dans le webhook pour attendre la validation
        webhook.register_pending(
            email_message_id=email.message_id,
            proposal=proposal,
            original_email=email,
            on_approve=lambda: self._send_reply(email, proposal),
        )

        log.info(f"En attente de validation WhatsApp pour {proposal.reference}")

        return {
            "email": email.subject,
            "status": "pending_approval",
            "reference": proposal.reference,
            "price": proposal.total_price,
        }

    def _send_reply(self, email: EmailMessage, proposal: Proposal) -> None:
        """Envoie la reponse email apres approbation WhatsApp.

        Cette methode est appelee comme callback par le webhook
        quand l'utilisateur repond "ok" sur WhatsApp.

        Args:
            email: Email original.
            proposal: Proposition approuvee.
        """
        try:
            log.info(f"Envoi de la reponse a {email.from_address}...")

            # Generer le corps de l'email
            body_html = self.ai.generate_email_reply(
                proposal=proposal,
                company_info=asdict(self.config.company),
            )

            # Envoyer via Gmail
            sender = GmailSender(self.gmail.service)
            success = sender.reply_to_email(
                original=email,
                body_html=body_html,
                pdf_path=proposal.pdf_path,
                from_name=self.config.company.name,
            )

            if success:
                # Marquer l'email original comme lu
                self.gmail.mark_as_read(email.message_id)

                # Notifier sur WhatsApp
                self.whatsapp.send_text(
                    f"Devis {proposal.reference} envoye avec succes a "
                    f"{email.from_address} !"
                )
                log.info(f"Reponse envoyee pour {proposal.reference}")
            else:
                self.whatsapp.send_text(
                    f"Erreur lors de l'envoi du devis {proposal.reference}. "
                    f"Verifiez les logs."
                )

        except Exception as e:
            log.error(f"Erreur lors de l'envoi de la reponse : {e}")
            try:
                self.whatsapp.send_text(f"Erreur : {e}")
            except Exception:
                pass  # Ne pas planter sur une erreur de notification
