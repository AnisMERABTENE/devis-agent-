"""
Webhook Flask pour recevoir les reponses WhatsApp.

Twilio envoie un POST HTTP a cette URL chaque fois que
l'utilisateur repond sur WhatsApp. Le webhook analyse
la reponse ("ok" = approuver, "non" = refuser) et
declenche l'action correspondante via un callback.
"""

import os
import threading
from datetime import datetime
from typing import Callable, Optional

from flask import Flask, request
from twilio.request_validator import RequestValidator
from twilio.twiml.messaging_response import MessagingResponse

from src.models.proposal import Proposal
from src.models.email import EmailMessage
from src.utils.logger import get_logger

log = get_logger("Webhook")

app = Flask(__name__)

# ── Stockage thread-safe des approbations en attente ──
_lock = threading.Lock()
_pending: dict[str, dict] = {}
_approval_callbacks: dict[str, Callable] = {}

# Mots-cles reconnus pour l'approbation/rejet
APPROVAL_KEYWORDS = {"ok", "oui", "envoyer", "send", "valider", "approuver", "go"}
REJECTION_KEYWORDS = {"non", "refuser", "annuler", "cancel", "stop"}


def register_pending(
    email_message_id: str,
    proposal: Proposal,
    original_email: EmailMessage,
    on_approve: Callable,
) -> None:
    """Enregistre une proposition en attente de validation.

    Args:
        email_message_id: ID de l'email d'origine (cle unique).
        proposal: Proposition generee.
        original_email: Email original (pour la reponse).
        on_approve: Callback a appeler si approuve.
    """
    with _lock:
        _pending[email_message_id] = {
            "proposal": proposal,
            "original_email": original_email,
            "status": "pending",
            "registered_at": datetime.now().isoformat(),
        }
        _approval_callbacks[email_message_id] = on_approve

    log.info(f"Proposition {proposal.reference} en attente de validation WhatsApp")


def get_pending_count() -> int:
    """Retourne le nombre de propositions en attente."""
    with _lock:
        return sum(1 for v in _pending.values() if v["status"] == "pending")


@app.route("/webhook/whatsapp", methods=["POST"])
def whatsapp_incoming():
    """Recoit les messages WhatsApp entrants via Twilio.

    Twilio envoie un POST avec :
    - Body : texte du message
    - From : numero de l'expediteur
    - To : numero Twilio

    La reponse est un TwiML qui envoie un message retour.
    """
    # Valider la signature Twilio (securite : empeche les requetes falsifiees)
    auth_token = os.getenv("TWILIO_AUTH_TOKEN", "")
    if auth_token:
        validator = RequestValidator(auth_token)
        # En production, utiliser l'URL publique complete
        url = request.url
        signature = request.headers.get("X-Twilio-Signature", "")
        if not validator.validate(url, request.form, signature):
            log.warning("Signature Twilio invalide — requete rejetee")
            return "Forbidden", 403

    body = request.form.get("Body", "").strip().lower()
    from_number = request.form.get("From", "")

    log.info(f"Message WhatsApp recu de {from_number}: '{body}'")

    resp = MessagingResponse()

    # Trouver la proposition en attente la plus recente
    with _lock:
        pending_ids = [
            k for k, v in _pending.items()
            if v["status"] == "pending"
        ]

    if not pending_ids:
        resp.message("Aucun devis en attente de validation.")
        return str(resp)

    # Traiter le dernier devis en attente (LIFO)
    latest_id = pending_ids[-1]

    if body in APPROVAL_KEYWORDS:
        with _lock:
            _pending[latest_id]["status"] = "approved"

        log.info(f"Proposition approuvee pour email {latest_id}")

        # Declencher le callback d'approbation dans un thread separe
        # pour ne pas bloquer la reponse HTTP a Twilio
        callback = _approval_callbacks.get(latest_id)
        if callback:
            threading.Thread(target=callback, daemon=True).start()

        resp.message("Devis approuve ! Envoi au client en cours...")
        return str(resp)

    elif body in REJECTION_KEYWORDS:
        with _lock:
            _pending[latest_id]["status"] = "rejected"

        log.info(f"Proposition rejetee pour email {latest_id}")
        resp.message("Devis refuse. L'email ne sera pas envoye.")
        return str(resp)

    else:
        # Message non reconnu — afficher l'aide
        resp.message(
            "Commandes disponibles :\n"
            "- *ok* ou *oui* : approuver et envoyer le devis\n"
            "- *non* : refuser l'envoi\n\n"
            f"Devis en attente : {len(pending_ids)}"
        )
        return str(resp)


def start_webhook_server(host: str = "0.0.0.0", port: int = 5000) -> threading.Thread:
    """Demarre le serveur Flask dans un thread daemon.

    Le thread daemon s'arrete automatiquement quand le
    programme principal se termine.

    Args:
        host: Adresse d'ecoute.
        port: Port d'ecoute.

    Returns:
        Thread du serveur (pour reference).
    """
    thread = threading.Thread(
        target=lambda: app.run(host=host, port=port, debug=False, use_reloader=False),
        daemon=True,
        name="webhook-server",
    )
    thread.start()
    log.info(f"Webhook WhatsApp demarre sur http://{host}:{port}/webhook/whatsapp")
    return thread
