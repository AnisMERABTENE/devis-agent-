"""
Interface en ligne de commande pour Devis-Agent.

Fournit plusieurs commandes pour lancer, tester et
debugger les differents composants du bot.

Commandes :
  run           - Lance la boucle de surveillance complete
  check         - Verifie la boite mail une seule fois
  test-ai       - Teste la connexion au provider IA
  test-gmail    - Teste la connexion Gmail OAuth2
  test-whatsapp - Envoie un message test sur WhatsApp
  test-pdf      - Genere un PDF de test
"""

import argparse
import sys
from dataclasses import asdict

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from src.config import load_config
from src.utils.logger import setup_logging, get_logger

console = Console()
log = get_logger("CLI")


def cmd_run(config) -> None:
    """Lance la boucle de surveillance complete."""
    from src.agent import DevisAgent
    agent = DevisAgent(config)
    agent.run()


def cmd_check(config) -> None:
    """Verifie la boite mail une seule fois (one-shot)."""
    from src.agent import DevisAgent
    agent = DevisAgent(config)
    results = agent.check_once()

    if not results:
        console.print("[yellow]Aucun nouvel email a traiter[/yellow]")
    else:
        table = Table(title="Resultats du traitement")
        table.add_column("Email", style="cyan")
        table.add_column("Statut", style="green")
        table.add_column("Details")

        for r in results:
            table.add_row(
                r.get("email", ""),
                r.get("status", ""),
                r.get("reference", str(r.get("confidence", ""))),
            )

        console.print(table)


def cmd_test_ai(config) -> None:
    """Teste la connexion au provider IA actif."""
    from src.ai import AIProviderFactory
    from src.models.email import EmailMessage

    console.print(f"[bold]Provider IA : {config.ai_provider}[/bold]")

    key_map = {
        "openai": (config.openai_api_key, config.openai_model),
        "anthropic": (config.anthropic_api_key, config.anthropic_model),
        "gemini": (config.gemini_api_key, config.gemini_model),
    }
    api_key, model = key_map.get(config.ai_provider, ("", ""))

    if not api_key:
        console.print(f"[red]Cle API manquante pour {config.ai_provider}[/red]")
        return

    try:
        provider = AIProviderFactory.create(config.ai_provider, api_key, model)

        # Test avec un faux email de devis
        test_email = EmailMessage(
            message_id="test-001",
            thread_id="thread-001",
            from_address="client@example.com",
            from_name="Jean Dupont",
            to_address="contact@monentreprise.fr",
            subject="Demande de devis - Site e-commerce",
            body_text=(
                "Bonjour,\n\n"
                "Nous cherchons un prestataire pour la creation d'un site e-commerce "
                "pour notre boutique de vetements. Nous avons besoin d'environ 200 produits, "
                "un systeme de paiement Stripe, et une interface d'administration.\n\n"
                "Pourriez-vous nous faire un devis ?\n\n"
                "Cordialement,\nJean Dupont\nBoutique Mode SA"
            ),
        )

        console.print("[yellow]Test de detection...[/yellow]")
        detection = provider.detect_quote(test_email)
        console.print(f"  Detection : {'DEVIS' if detection.is_quote_request else 'PAS UN DEVIS'}")
        console.print(f"  Confiance : {detection.confidence:.0%}")
        console.print(f"  Raison : {detection.reasoning}")

        console.print("\n[green]Test IA reussi ![/green]")

    except Exception as e:
        console.print(f"[red]Erreur : {e}[/red]")


def cmd_test_gmail(config) -> None:
    """Teste la connexion Gmail OAuth2."""
    from src.gmail.monitor import GmailMonitor

    console.print("[yellow]Connexion a Gmail...[/yellow]")

    try:
        monitor = GmailMonitor(
            credentials_path=config.gmail_credentials_path,
            token_path=config.gmail_token_path,
        )
        monitor.authenticate()

        # Recuperer le profil pour verifier
        profile = monitor.service.users().getProfile(userId="me").execute()
        console.print(f"[green]Connecte a : {profile['emailAddress']}[/green]")
        console.print(f"Messages totaux : {profile.get('messagesTotal', 'N/A')}")

    except Exception as e:
        console.print(f"[red]Erreur : {e}[/red]")


def cmd_test_whatsapp(config) -> None:
    """Envoie un message test sur WhatsApp."""
    from src.whatsapp.notifier import WhatsAppNotifier

    console.print("[yellow]Envoi du message test WhatsApp...[/yellow]")

    try:
        notifier = WhatsAppNotifier(
            account_sid=config.twilio_account_sid,
            auth_token=config.twilio_auth_token,
            from_number=config.twilio_whatsapp_from,
            to_number=config.whatsapp_to,
        )

        if notifier.test_connection():
            console.print("[green]Message WhatsApp envoye avec succes ![/green]")
        else:
            console.print("[red]Echec de l'envoi WhatsApp[/red]")

    except Exception as e:
        console.print(f"[red]Erreur : {e}[/red]")


def cmd_test_pdf(config) -> None:
    """Genere un PDF de proposition de test."""
    from src.pdf.generator import PDFGenerator
    from src.models.proposal import Proposal, ProposalSection, PricingItem

    console.print("[yellow]Generation du PDF de test...[/yellow]")

    try:
        generator = PDFGenerator(
            templates_dir=str(config.templates_dir),
            output_dir=str(config.data_dir / "proposals"),
            company_info=asdict(config.company),
            pdf_config=asdict(config.pdf),
        )

        # Creer une proposition de test
        proposal = Proposal(
            reference=Proposal.generate_reference(),
            client_name="Jean Dupont",
            client_company="Boutique Mode SA",
            client_email="jean.dupont@example.com",
            project_title="Creation Site E-commerce Boutique Mode",
            original_email_id="test-001",
            sections=[
                ProposalSection(
                    title="Contexte et Comprehension du Besoin",
                    content="Vous souhaitez creer un site e-commerce pour votre boutique de vetements avec environ 200 produits, un systeme de paiement securise et une interface d'administration intuitive.",
                ),
                ProposalSection(
                    title="Solution Proposee",
                    content="Nous proposons une solution e-commerce sur mesure basee sur une architecture moderne (React + Node.js) avec integration Stripe pour les paiements et un back-office complet.",
                ),
                ProposalSection(
                    title="Pourquoi Nous Choisir",
                    content="Notre expertise en e-commerce, notre approche centree utilisateur et notre support post-livraison de 3 mois garantissent le succes de votre projet.",
                ),
            ],
            total_price=8500.00,
            pricing_breakdown=[
                PricingItem(item="Phase 1 : Conception UX/UI", price=2000),
                PricingItem(item="Phase 2 : Developpement Frontend", price=3000),
                PricingItem(item="Phase 3 : Backend & Integration Stripe", price=2500),
                PricingItem(item="Phase 4 : Tests & Deploiement", price=1000),
            ],
            timeline_estimate="6 a 8 semaines",
            payment_terms="30% a la signature, 70% a la livraison",
        )

        pdf_path = generator.generate(proposal)
        console.print(f"[green]PDF genere : {pdf_path}[/green]")

    except Exception as e:
        console.print(f"[red]Erreur : {e}[/red]")


# ── Registre des commandes ──
COMMANDS = {
    "run": ("Lance la boucle de surveillance", cmd_run),
    "check": ("Verifie la boite mail une seule fois", cmd_check),
    "test-ai": ("Teste la connexion au provider IA", cmd_test_ai),
    "test-gmail": ("Teste la connexion Gmail", cmd_test_gmail),
    "test-whatsapp": ("Envoie un message test WhatsApp", cmd_test_whatsapp),
    "test-pdf": ("Genere un PDF de test", cmd_test_pdf),
}


def main() -> None:
    """Point d'entree CLI."""
    parser = argparse.ArgumentParser(
        prog="devis-agent",
        description="Bot IA de reponse automatique aux devis",
    )
    parser.add_argument(
        "command",
        choices=list(COMMANDS.keys()),
        help="Commande a executer",
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Mode verbose (debug logs)",
    )

    args = parser.parse_args()

    # Charger la config et initialiser le logging
    config = load_config()
    setup_logging("debug" if args.verbose else config.log_level)

    # Afficher le header
    console.print(Panel.fit(
        "[bold blue]Devis-Agent[/bold blue] v1.0.0\n"
        f"Provider IA : [cyan]{config.ai_provider}[/cyan] | "
        f"Recherche : [cyan]{config.search_provider}[/cyan]",
        border_style="blue",
    ))

    # Executer la commande
    _, handler = COMMANDS[args.command]
    handler(config)
