"""
Surveillance de la boite Gmail via l'API Google.

Gere l'authentification OAuth2 (premiere connexion via navigateur,
puis token refresh automatique) et la recuperation des nouveaux
emails non lus. Maintient un fichier local pour eviter de
retraiter les emails deja vus.
"""

import base64
import json
from datetime import datetime
from email.utils import parseaddr
from pathlib import Path
from typing import Optional

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from src.models.email import EmailMessage, EmailAttachment
from src.utils.logger import get_logger

log = get_logger("Gmail")

# Scopes requis : lecture + envoi + modification (pour marquer comme lu)
SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.send",
    "https://www.googleapis.com/auth/gmail.modify",
]


class GmailMonitor:
    """Surveille la boite Gmail pour les nouveaux emails.

    Gere l'authentification OAuth2 et maintient un historique
    des emails deja traites pour eviter les doublons.

    Args:
        credentials_path: Chemin vers credentials.json (OAuth2 client).
        token_path: Chemin vers token.json (token de session).
        processed_file: Chemin vers le fichier de suivi des emails traites.
    """

    def __init__(
        self,
        credentials_path: str,
        token_path: str,
        processed_file: str = "data/processed_emails.json",
    ) -> None:
        self.credentials_path = Path(credentials_path)
        self.token_path = Path(token_path)
        self.processed_file = Path(processed_file)
        self.service = None
        self._processed_ids: set[str] = set()
        self._load_processed()

    def _load_processed(self) -> None:
        """Charge la liste des emails deja traites depuis le fichier JSON."""
        if self.processed_file.exists():
            with open(self.processed_file, "r") as f:
                data = json.load(f)
                self._processed_ids = set(data.get("processed_ids", []))
            log.debug(f"{len(self._processed_ids)} emails deja traites en memoire")

    def _save_processed(self) -> None:
        """Sauvegarde la liste des emails traites."""
        self.processed_file.parent.mkdir(parents=True, exist_ok=True)
        with open(self.processed_file, "w") as f:
            json.dump({"processed_ids": list(self._processed_ids)}, f, indent=2)

    def mark_as_processed(self, message_id: str) -> None:
        """Marque un email comme traite pour ne pas le retraiter.

        Args:
            message_id: ID Gmail du message.
        """
        self._processed_ids.add(message_id)
        self._save_processed()

    def authenticate(self) -> None:
        """Authentification OAuth2 avec Google.

        Premiere connexion : ouvre le navigateur pour autoriser l'acces.
        Connexions suivantes : utilise le token refresh automatiquement.

        Raises:
            FileNotFoundError: Si credentials.json est introuvable.
        """
        creds = None

        # Tenter de charger un token existant
        if self.token_path.exists():
            creds = Credentials.from_authorized_user_file(
                str(self.token_path), SCOPES
            )

        # Si pas de token valide, lancer le flow OAuth2
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                log.info("Refresh du token Gmail...")
                creds.refresh(Request())
            else:
                if not self.credentials_path.exists():
                    raise FileNotFoundError(
                        f"Fichier OAuth2 introuvable : {self.credentials_path}\n"
                        "Suivez les instructions dans .env.example pour le creer."
                    )

                log.info("Premiere connexion — ouverture du navigateur pour autorisation...")
                flow = InstalledAppFlow.from_client_secrets_file(
                    str(self.credentials_path), SCOPES
                )
                creds = flow.run_local_server(port=0)

            # Sauvegarder le token pour les prochaines fois
            self.token_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.token_path, "w") as f:
                f.write(creds.to_json())
            log.info("Token Gmail sauvegarde")

        self.service = build("gmail", "v1", credentials=creds)
        log.info("Connecte a Gmail avec succes")

    def fetch_new_emails(self, max_results: int = 10) -> list[EmailMessage]:
        """Recupere les nouveaux emails non lus de la boite de reception.

        Filtre les emails deja traites grace au fichier de suivi.

        Args:
            max_results: Nombre maximum d'emails a recuperer.

        Returns:
            Liste des nouveaux emails non traites.
        """
        if not self.service:
            self.authenticate()

        # Chercher les emails non lus dans la boite de reception
        results = self.service.users().messages().list(
            userId="me",
            q="is:unread in:inbox",
            maxResults=max_results,
        ).execute()

        messages = results.get("messages", [])
        if not messages:
            log.debug("Aucun nouvel email non lu")
            return []

        new_emails = []
        for msg_ref in messages:
            msg_id = msg_ref["id"]

            # Ignorer les emails deja traites
            if msg_id in self._processed_ids:
                continue

            email = self._fetch_full_message(msg_id)
            if email:
                new_emails.append(email)

        log.info(f"{len(new_emails)} nouveaux emails a traiter")
        return new_emails

    def _fetch_full_message(self, message_id: str) -> Optional[EmailMessage]:
        """Recupere le contenu complet d'un email par son ID.

        Parse les headers, le corps (texte + HTML) et les pieces jointes.

        Args:
            message_id: ID Gmail du message.

        Returns:
            EmailMessage structure ou None en cas d'erreur.
        """
        try:
            msg = self.service.users().messages().get(
                userId="me",
                id=message_id,
                format="full",
            ).execute()

            headers = {
                h["name"]: h["value"]
                for h in msg["payload"].get("headers", [])
            }

            # Parser l'expediteur
            from_raw = headers.get("From", "")
            from_name, from_address = parseaddr(from_raw)
            if not from_name:
                from_name = from_address.split("@")[0]

            # Extraire le corps du message
            body_text, body_html = self._extract_body(msg["payload"])

            # Extraire les pieces jointes
            attachments = self._extract_attachments(msg["payload"], message_id)

            # Parser la date
            received_at = None
            date_str = headers.get("Date", "")
            if date_str:
                try:
                    from email.utils import parsedate_to_datetime
                    received_at = parsedate_to_datetime(date_str)
                except (ValueError, TypeError):
                    received_at = datetime.now()

            return EmailMessage(
                message_id=message_id,
                thread_id=msg.get("threadId", ""),
                from_address=from_address,
                from_name=from_name,
                to_address=headers.get("To", ""),
                subject=headers.get("Subject", "(Sans objet)"),
                body_text=body_text,
                body_html=body_html,
                received_at=received_at,
                attachments=attachments,
                headers=headers,
            )

        except Exception as e:
            log.error(f"Erreur lors de la recuperation du message {message_id}: {e}")
            return None

    def _extract_body(self, payload: dict) -> tuple[str, str]:
        """Extrait le corps texte et HTML d'un payload Gmail.

        Gmail structure le corps differemment selon que l'email
        est simple, multipart/alternative ou multipart/mixed.
        On parcourt recursivement pour trouver les deux versions.

        Args:
            payload: Payload Gmail (structure recursive).

        Returns:
            Tuple (texte_brut, html).
        """
        text = ""
        html = ""

        if "parts" in payload:
            for part in payload["parts"]:
                t, h = self._extract_body(part)
                if t:
                    text += t
                if h:
                    html += h
        else:
            mime_type = payload.get("mimeType", "")
            data = payload.get("body", {}).get("data", "")

            if data:
                decoded = base64.urlsafe_b64decode(data).decode("utf-8", errors="replace")
                if mime_type == "text/plain":
                    text = decoded
                elif mime_type == "text/html":
                    html = decoded

        return text, html

    def _extract_attachments(
        self, payload: dict, message_id: str
    ) -> list[EmailAttachment]:
        """Extrait les pieces jointes d'un email.

        Args:
            payload: Payload Gmail.
            message_id: ID du message (pour telecharger les gros fichiers).

        Returns:
            Liste des pieces jointes avec leur contenu.
        """
        attachments = []

        if "parts" not in payload:
            return attachments

        for part in payload["parts"]:
            filename = part.get("filename", "")
            if not filename:
                continue

            # Les petites pieces jointes sont inline, les grosses ont un attachmentId
            body = part.get("body", {})
            data = body.get("data", "")

            if not data and body.get("attachmentId"):
                # Telecharger la piece jointe separement
                att = self.service.users().messages().attachments().get(
                    userId="me",
                    messageId=message_id,
                    id=body["attachmentId"],
                ).execute()
                data = att.get("data", "")

            if data:
                raw = base64.urlsafe_b64decode(data)
                attachments.append(EmailAttachment(
                    filename=filename,
                    mime_type=part.get("mimeType", "application/octet-stream"),
                    data=raw,
                    size=len(raw),
                ))

        return attachments

    def mark_as_read(self, message_id: str) -> None:
        """Marque un email comme lu dans Gmail.

        Args:
            message_id: ID Gmail du message.
        """
        try:
            self.service.users().messages().modify(
                userId="me",
                id=message_id,
                body={"removeLabelIds": ["UNREAD"]},
            ).execute()
            log.debug(f"Email {message_id} marque comme lu")
        except Exception as e:
            log.error(f"Impossible de marquer l'email comme lu : {e}")
