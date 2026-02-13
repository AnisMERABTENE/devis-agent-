"""
Notification WhatsApp via Twilio.

Envoie les propositions commerciales au proprietaire pour
validation avant l'envoi au client. Utilise le sandbox
WhatsApp de Twilio (gratuit pour le developpement).
"""

from twilio.rest import Client

from src.models.proposal import Proposal
from src.utils.logger import get_logger

log = get_logger("WhatsApp")


class WhatsAppNotifier:
    """Envoie des messages WhatsApp via l'API Twilio.

    Args:
        account_sid: Twilio Account SID (AC...).
        auth_token: Twilio Auth Token.
        from_number: Numero WhatsApp Twilio (whatsapp:+14155238886).
        to_number: Numero WhatsApp du destinataire (whatsapp:+33...).
    """

    def __init__(
        self,
        account_sid: str,
        auth_token: str,
        from_number: str,
        to_number: str,
    ) -> None:
        self.client = Client(account_sid, auth_token)
        self.from_number = from_number
        self.to_number = to_number

    def send_proposal_notification(self, proposal: Proposal) -> str:
        """Envoie un resume de la proposition pour validation.

        Le message inclut les infos cles (client, projet, prix)
        et demande une reponse "ok" pour approuver l'envoi.

        Args:
            proposal: Proposition commerciale generee.

        Returns:
            SID du message Twilio (pour le suivi).
        """
        # Construire le resume
        pricing_lines = "\n".join(
            f"  - {item.item}: {item.price:,.0f} EUR"
            for item in proposal.pricing_breakdown[:5]
        )

        message_body = (
            f"*Nouveau devis detecte !*\n\n"
            f"*Client :* {proposal.client_name}"
            f"{f' ({proposal.client_company})' if proposal.client_company else ''}\n"
            f"*Projet :* {proposal.project_title}\n"
            f"*Prix propose :* {proposal.formatted_price}\n"
            f"*Delai :* {proposal.timeline_estimate}\n\n"
            f"*Detail :*\n{pricing_lines}\n\n"
            f"*Ref :* {proposal.reference}\n\n"
            f"---\n"
            f"Repondez *ok* pour envoyer au client\n"
            f"Repondez *non* pour refuser"
        )

        message = self.client.messages.create(
            from_=self.from_number,
            to=self.to_number,
            body=message_body,
        )

        log.info(f"Notification WhatsApp envoyee (SID: {message.sid})")
        return message.sid

    def send_pdf(self, proposal: Proposal, pdf_url: str) -> str:
        """Envoie le PDF de la proposition via WhatsApp.

        Note : Twilio necessite une URL publique pour les medias.
        En dev local, le PDF est envoye comme message texte avec
        un lien local. En production, utiliser un stockage cloud.

        Args:
            proposal: Proposition commerciale.
            pdf_url: URL publique du PDF (ou chemin local en dev).

        Returns:
            SID du message.
        """
        message = self.client.messages.create(
            from_=self.from_number,
            to=self.to_number,
            body=f"Proposition {proposal.reference} - {proposal.project_title}",
            media_url=[pdf_url] if pdf_url.startswith("http") else [],
        )

        log.info(f"PDF envoye via WhatsApp (SID: {message.sid})")
        return message.sid

    def send_text(self, text: str) -> str:
        """Envoie un message texte simple.

        Args:
            text: Contenu du message.

        Returns:
            SID du message.
        """
        message = self.client.messages.create(
            from_=self.from_number,
            to=self.to_number,
            body=text,
        )
        return message.sid

    def test_connection(self) -> bool:
        """Envoie un message test pour verifier la connexion.

        Returns:
            True si l'envoi a reussi.
        """
        try:
            self.send_text(
                "Devis-Agent connecte avec succes !\n"
                "Vous recevrez les propositions ici pour validation."
            )
            log.info("Test WhatsApp : connexion OK")
            return True
        except Exception as e:
            log.error(f"Test WhatsApp echoue : {e}")
            return False
