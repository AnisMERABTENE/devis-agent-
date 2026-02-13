"""
Envoi de reponses email via l'API Gmail.

Construit des emails MIME multipart avec pieces jointes PDF
et les envoie en reponse dans le meme thread que l'email original.
"""

import base64
import mimetypes
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email import encoders
from pathlib import Path

from googleapiclient.discovery import build

from src.models.email import EmailMessage
from src.utils.logger import get_logger

log = get_logger("GmailSender")


class GmailSender:
    """Envoie des emails de reponse via l'API Gmail.

    Reutilise le service Gmail deja authentifie par le GmailMonitor.

    Args:
        service: Service Gmail API authentifie.
    """

    def __init__(self, service) -> None:
        self.service = service

    def reply_to_email(
        self,
        original: EmailMessage,
        body_html: str,
        pdf_path: str,
        from_name: str = "",
    ) -> bool:
        """Envoie une reponse a un email avec le PDF en piece jointe.

        La reponse est envoyee dans le meme thread Gmail pour
        apparaitre comme une suite de la conversation.

        Args:
            original: Email original auquel on repond.
            body_html: Corps HTML de la reponse.
            pdf_path: Chemin vers le PDF a joindre.
            from_name: Nom d'affichage de l'expediteur.

        Returns:
            True si l'envoi a reussi, False sinon.
        """
        try:
            msg = self._build_reply(original, body_html, pdf_path, from_name)

            # Encoder en base64 URL-safe (format requis par l'API Gmail)
            raw = base64.urlsafe_b64encode(msg.as_bytes()).decode("utf-8")

            # Envoyer dans le meme thread
            self.service.users().messages().send(
                userId="me",
                body={
                    "raw": raw,
                    "threadId": original.thread_id,
                },
            ).execute()

            log.info(f"Reponse envoyee a {original.from_address} (thread: {original.thread_id})")
            return True

        except Exception as e:
            log.error(f"Echec de l'envoi de la reponse : {e}")
            return False

    def _build_reply(
        self,
        original: EmailMessage,
        body_html: str,
        pdf_path: str,
        from_name: str,
    ) -> MIMEMultipart:
        """Construit l'email MIME de reponse avec piece jointe.

        Respecte les conventions email pour que la reponse
        apparaisse dans le bon thread :
        - Header In-Reply-To pointe vers le Message-ID original
        - Header References inclut le Message-ID original
        - Subject prefixe avec "Re: " si pas deja present

        Args:
            original: Email original.
            body_html: Corps HTML.
            pdf_path: Chemin du PDF.
            from_name: Nom d'affichage.

        Returns:
            Message MIME pret a l'envoi.
        """
        msg = MIMEMultipart("mixed")

        # Headers pour le threading
        msg["To"] = original.from_address
        msg["Subject"] = self._make_reply_subject(original.subject)

        # In-Reply-To et References permettent aux clients email
        # de regrouper les messages dans le meme fil de discussion
        original_message_id = original.headers.get("Message-ID", "")
        if original_message_id:
            msg["In-Reply-To"] = original_message_id
            msg["References"] = original_message_id

        # Corps HTML
        msg.attach(MIMEText(body_html, "html", "utf-8"))

        # Piece jointe PDF
        if pdf_path and Path(pdf_path).exists():
            self._attach_pdf(msg, pdf_path)

        return msg

    def _attach_pdf(self, msg: MIMEMultipart, pdf_path: str) -> None:
        """Ajoute un fichier PDF en piece jointe.

        Args:
            msg: Message MIME en construction.
            pdf_path: Chemin vers le fichier PDF.
        """
        path = Path(pdf_path)
        mime_type = mimetypes.guess_type(str(path))[0] or "application/pdf"
        main_type, sub_type = mime_type.split("/", 1)

        with open(path, "rb") as f:
            attachment = MIMEBase(main_type, sub_type)
            attachment.set_payload(f.read())

        encoders.encode_base64(attachment)
        attachment.add_header(
            "Content-Disposition",
            "attachment",
            filename=path.name,
        )
        msg.attach(attachment)
        log.debug(f"PDF attache : {path.name} ({path.stat().st_size / 1024:.0f} Ko)")

    @staticmethod
    def _make_reply_subject(subject: str) -> str:
        """Prefixe le sujet avec 'Re:' si pas deja present.

        Args:
            subject: Sujet original.

        Returns:
            Sujet de reponse.
        """
        if subject.lower().startswith("re:"):
            return subject
        return f"Re: {subject}"
