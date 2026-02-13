"""
Logging structure avec Rich pour un affichage lisible en console
et sauvegarde fichier pour le debugging.

Rich fournit un formatage colore et des tracebacks lisibles,
ce qui facilite le suivi du pipeline en temps reel.
"""

import logging
import os
from pathlib import Path

from rich.console import Console
from rich.logging import RichHandler

# Console partagee pour toute l'application
console = Console()

# Repertoire des logs (a cote du dossier src/)
LOG_DIR = Path(__file__).resolve().parent.parent.parent / "logs"
LOG_DIR.mkdir(exist_ok=True)


def setup_logging(level: str = "info") -> None:
    """Configure le logging avec Rich (console) + fichier rotatif.

    Args:
        level: Niveau de log (debug, info, warning, error).
    """
    log_level = getattr(logging, level.upper(), logging.INFO)

    # Handler console avec Rich (colore, lisible)
    rich_handler = RichHandler(
        console=console,
        show_time=True,
        show_path=False,
        markup=True,
        rich_tracebacks=True,
    )
    rich_handler.setLevel(log_level)

    # Handler fichier pour l'historique complet
    log_file = LOG_DIR / "devis-agent.log"
    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)  # Tout en fichier, meme le debug
    file_handler.setFormatter(
        logging.Formatter("%(asctime)s [%(name)s] %(levelname)s: %(message)s")
    )

    # Securiser les permissions du fichier log (lisible seulement par le user)
    if log_file.exists():
        os.chmod(log_file, 0o600)

    # Configuration racine
    logging.basicConfig(
        level=log_level,
        handlers=[rich_handler, file_handler],
        force=True,
    )


def get_logger(name: str) -> logging.Logger:
    """Cree un logger nomme pour un module specifique.

    Args:
        name: Nom du module (ex: "Gmail", "AI", "PDF").

    Returns:
        Logger configure avec les handlers Rich + fichier.
    """
    return logging.getLogger(name)
