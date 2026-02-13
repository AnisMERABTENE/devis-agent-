"""
Modeles de donnees pour les emails Gmail.

Represente un email entrant avec ses metadonnees,
son contenu et ses pieces jointes de facon structuree.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class EmailAttachment:
    """Piece jointe d'un email.

    Attributes:
        filename: Nom du fichier (ex: "cahier-des-charges.pdf").
        mime_type: Type MIME (ex: "application/pdf").
        data: Contenu binaire du fichier.
        size: Taille en octets.
    """
    filename: str
    mime_type: str
    data: bytes
    size: int


@dataclass
class EmailMessage:
    """Email Gmail avec metadonnees pour le pipeline.

    Contient toutes les informations necessaires pour :
    - Analyser le contenu (subject, body_text)
    - Repondre dans le bon thread (thread_id, message_id, headers)
    - Identifier l'expediteur (from_address, from_name)

    Attributes:
        message_id: ID unique Gmail du message.
        thread_id: ID du thread Gmail (pour repondre dans le meme fil).
        from_address: Adresse email de l'expediteur.
        from_name: Nom affiche de l'expediteur.
        to_address: Adresse email du destinataire.
        subject: Objet de l'email.
        body_text: Corps en texte brut (pour l'analyse IA).
        body_html: Corps en HTML (pour reference).
        received_at: Date/heure de reception.
        attachments: Liste des pieces jointes.
        headers: Headers bruts pour construire la reponse.
    """
    message_id: str
    thread_id: str
    from_address: str
    from_name: str
    to_address: str
    subject: str
    body_text: str
    body_html: str = ""
    received_at: Optional[datetime] = None
    attachments: list[EmailAttachment] = field(default_factory=list)
    headers: dict[str, str] = field(default_factory=dict)

    @property
    def has_attachments(self) -> bool:
        """Verifie si l'email a des pieces jointes."""
        return len(self.attachments) > 0

    @property
    def summary(self) -> str:
        """Resume court pour le logging."""
        return f"De: {self.from_name} <{self.from_address}> | Sujet: {self.subject}"
