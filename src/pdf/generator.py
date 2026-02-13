"""
Generateur de PDF pour les propositions commerciales.

Utilise Jinja2 pour le templating HTML et WeasyPrint pour
la conversion HTML -> PDF. Le template est configurable
et supporte le branding personnalise (couleurs, logo).
"""

from pathlib import Path

from jinja2 import Environment, FileSystemLoader
from weasyprint import HTML

from src.models.proposal import Proposal
from src.utils.logger import get_logger

log = get_logger("PDF")


class PDFGenerator:
    """Genere des PDF professionnels a partir des propositions.

    Charge le template HTML depuis le dossier templates/ et
    le remplit avec les donnees de la proposition avant de
    convertir en PDF via WeasyPrint.

    Args:
        templates_dir: Chemin vers le dossier des templates.
        output_dir: Chemin vers le dossier de sortie des PDF.
        company_info: Informations entreprise pour le template.
        pdf_config: Configuration PDF (couleurs, marges, etc.).
    """

    def __init__(
        self,
        templates_dir: str,
        output_dir: str,
        company_info: dict,
        pdf_config: dict,
    ) -> None:
        self.templates_dir = Path(templates_dir)
        self.output_dir = Path(output_dir)
        self.company_info = company_info
        self.pdf_config = pdf_config

        # Creer le dossier de sortie si necessaire
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # Configurer Jinja2
        self.env = Environment(
            loader=FileSystemLoader(str(self.templates_dir)),
            autoescape=True,  # Protege contre l'injection HTML
        )

    def generate(self, proposal: Proposal) -> str:
        """Genere un PDF a partir d'une proposition.

        1. Charge le template HTML
        2. Injecte les donnees de la proposition
        3. Convertit en PDF via WeasyPrint

        Args:
            proposal: Proposition commerciale complete.

        Returns:
            Chemin absolu vers le PDF genere.
        """
        log.info(f"Generation du PDF pour : {proposal.reference}")

        # Charger et remplir le template
        template = self.env.get_template("proposal.html")
        html_content = template.render(
            proposal=proposal,
            company=self.company_info,
            pdf=self.pdf_config,
        )

        # Generer le PDF
        output_path = self.output_dir / f"{proposal.reference}.pdf"
        HTML(string=html_content).write_pdf(str(output_path))

        # Mettre a jour la proposition avec le chemin du PDF
        proposal.pdf_path = str(output_path)

        file_size = output_path.stat().st_size / 1024
        log.info(f"PDF genere : {output_path} ({file_size:.0f} Ko)")
        return str(output_path)
