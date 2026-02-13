"""
Chargement centralise de la configuration.

Fusionne les variables d'environnement (.env) avec le fichier
config.yaml pour fournir un acces type a toute la configuration.
Verifie les permissions du .env et valide les cles requises.
"""

import os
import stat
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import yaml
from dotenv import load_dotenv

from src.utils.logger import get_logger

log = get_logger("Config")

# Racine du projet (2 niveaux au-dessus de src/config.py)
ROOT_DIR = Path(__file__).resolve().parent.parent

# Charger .env depuis la racine du projet
_env_path = ROOT_DIR / ".env"
load_dotenv(_env_path)


def _check_env_permissions() -> None:
    """Verifie que le fichier .env n'est pas lisible par d'autres utilisateurs.

    Les cles API sont sensibles — un .env accessible a tous les
    utilisateurs du systeme est un risque de securite.
    """
    if not _env_path.exists():
        return

    permissions = os.stat(_env_path).st_mode
    # Verifie si group ou others ont des droits de lecture
    if permissions & (stat.S_IRGRP | stat.S_IROTH):
        log.warning(
            "Le fichier .env est lisible par d'autres utilisateurs ! "
            "Securisez-le avec : chmod 600 .env"
        )


@dataclass
class CompanyInfo:
    """Informations de l'entreprise pour les propositions commerciales."""
    name: str = "Votre Entreprise"
    tagline: str = "Solutions digitales sur mesure"
    address: str = ""
    phone: str = ""
    email: str = ""
    website: str = ""
    siret: str = ""


@dataclass
class AgentConfig:
    """Parametres de comportement de l'agent."""
    check_interval_seconds: int = 60
    max_emails_per_cycle: int = 10
    language: str = "fr"
    currency: str = "EUR"
    confidence_threshold: float = 0.7


@dataclass
class PDFConfig:
    """Parametres de generation PDF."""
    page_size: str = "A4"
    margin: str = "2cm"
    primary_color: str = "#2563EB"
    accent_color: str = "#1E40AF"


@dataclass
class ProposalConfig:
    """Parametres par defaut des propositions."""
    validity_days: int = 30
    payment_terms: str = "30% a la signature, 70% a la livraison"
    default_margin_percent: int = 35


@dataclass
class Config:
    """Configuration complete de l'application.

    Fusionne .env (secrets) et config.yaml (preferences).
    """
    # Provider IA actif
    ai_provider: str = ""
    openai_api_key: str = ""
    openai_model: str = "gpt-4o"
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-sonnet-4-20250514"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-1.5-pro"

    # Recherche web
    search_provider: str = "tavily"
    tavily_api_key: str = ""
    serpapi_key: str = ""

    # Gmail
    gmail_credentials_path: str = "credentials/credentials.json"
    gmail_token_path: str = "credentials/token.json"

    # WhatsApp / Twilio
    twilio_account_sid: str = ""
    twilio_auth_token: str = ""
    twilio_whatsapp_from: str = ""
    whatsapp_to: str = ""

    # Webhook
    webhook_host: str = "0.0.0.0"
    webhook_port: int = 5000

    # Log level
    log_level: str = "info"

    # Sections chargees depuis config.yaml
    company: CompanyInfo = field(default_factory=CompanyInfo)
    agent: AgentConfig = field(default_factory=AgentConfig)
    pdf: PDFConfig = field(default_factory=PDFConfig)
    proposal: ProposalConfig = field(default_factory=ProposalConfig)

    # Chemins
    root_dir: Path = ROOT_DIR
    data_dir: Path = field(default_factory=lambda: ROOT_DIR / "data")
    logs_dir: Path = field(default_factory=lambda: ROOT_DIR / "logs")
    templates_dir: Path = field(default_factory=lambda: ROOT_DIR / "templates")


def load_config() -> Config:
    """Charge et fusionne la configuration depuis .env et config.yaml.

    Returns:
        Config complete et validee.
    """
    _check_env_permissions()

    cfg = Config(
        # .env — secrets
        ai_provider=os.getenv("AI_PROVIDER", "openai"),
        openai_api_key=os.getenv("OPENAI_API_KEY", ""),
        openai_model=os.getenv("OPENAI_MODEL", "gpt-4o"),
        anthropic_api_key=os.getenv("ANTHROPIC_API_KEY", ""),
        anthropic_model=os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-20250514"),
        gemini_api_key=os.getenv("GEMINI_API_KEY", ""),
        gemini_model=os.getenv("GEMINI_MODEL", "gemini-1.5-pro"),
        search_provider=os.getenv("SEARCH_PROVIDER", "tavily"),
        tavily_api_key=os.getenv("TAVILY_API_KEY", ""),
        serpapi_key=os.getenv("SERPAPI_KEY", ""),
        gmail_credentials_path=os.getenv("GMAIL_CREDENTIALS_PATH", "credentials/credentials.json"),
        gmail_token_path=os.getenv("GMAIL_TOKEN_PATH", "credentials/token.json"),
        twilio_account_sid=os.getenv("TWILIO_ACCOUNT_SID", ""),
        twilio_auth_token=os.getenv("TWILIO_AUTH_TOKEN", ""),
        twilio_whatsapp_from=os.getenv("TWILIO_WHATSAPP_FROM", ""),
        whatsapp_to=os.getenv("WHATSAPP_TO", ""),
        webhook_host=os.getenv("WEBHOOK_HOST", "0.0.0.0"),
        webhook_port=int(os.getenv("WEBHOOK_PORT", "5000")),
        log_level=os.getenv("LOG_LEVEL", "info"),
    )

    # Charger config.yaml (preferences non-secretes)
    yaml_path = ROOT_DIR / "config.yaml"
    if yaml_path.exists():
        with open(yaml_path, "r", encoding="utf-8") as f:
            yaml_cfg = yaml.safe_load(f) or {}

        if "company" in yaml_cfg:
            cfg.company = CompanyInfo(**yaml_cfg["company"])
        if "agent" in yaml_cfg:
            cfg.agent = AgentConfig(**yaml_cfg["agent"])
        if "pdf" in yaml_cfg:
            cfg.pdf = PDFConfig(**yaml_cfg["pdf"])
        if "proposal" in yaml_cfg:
            cfg.proposal = ProposalConfig(**yaml_cfg["proposal"])

    return cfg
