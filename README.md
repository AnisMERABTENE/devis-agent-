# Devis-Agent

Bot IA de reponse automatique aux demandes de devis. Surveille Gmail, detecte les demandes de devis avec l'IA, effectue une etude de marche, genere une proposition commerciale PDF professionnelle, et gere le flux de validation via WhatsApp avant de repondre au client.

## Flow complet

```
Email recu → IA detecte si c'est un devis → IA analyse le projet
→ Recherche marche (web) → IA genere proposition commerciale
→ PDF professionnel → WhatsApp pour validation → "ok" → Reponse email avec PDF
```

## Architecture

```
src/
├── ai/                  # 3 providers IA (OpenAI, Claude, Gemini)
│   ├── base.py          # Strategy Pattern - logique commune
│   ├── prompts.py       # Tous les prompts (detection, analyse, generation)
│   ├── openai_provider  # ChatGPT (GPT-4o)
│   ├── anthropic_provider # Claude
│   └── gemini_provider  # Google Gemini
│
├── gmail/               # Gmail API (OAuth2)
│   ├── monitor.py       # Surveillance inbox
│   └── sender.py        # Envoi de reponses avec PDF
│
├── research/            # Etude de marche
│   ├── serpapi_provider # Google Search via SerpAPI
│   └── tavily_provider  # Tavily (optimise IA)
│
├── pdf/                 # Generation PDF (WeasyPrint + Jinja2)
├── whatsapp/            # Notification + webhook validation
├── models/              # Dataclasses (Email, Quote, Proposal)
├── agent.py             # Orchestrateur principal
└── cli.py               # Interface en ligne de commande
```

## Installation

```bash
git clone git@github.com:AnisMERABTENE/devis-agent.git
cd devis-agent

# Environnement virtuel (recommande)
python -m venv venv
source venv/bin/activate  # macOS/Linux

# Installer les dependances
pip install -r requirements.txt

# Configuration
cp .env.example .env
chmod 600 .env
# Editer .env avec vos cles API (voir section Configuration)
```

## Configuration

### 1. Provider IA (choisir UN)

| Provider | Variable | Comment obtenir la cle |
|----------|----------|----------------------|
| **OpenAI** | `OPENAI_API_KEY` | [platform.openai.com/api-keys](https://platform.openai.com/api-keys) |
| **Anthropic** | `ANTHROPIC_API_KEY` | [console.anthropic.com/settings/keys](https://console.anthropic.com/settings/keys) |
| **Gemini** | `GEMINI_API_KEY` | [aistudio.google.com/app/apikey](https://aistudio.google.com/app/apikey) |

Mettre `AI_PROVIDER=openai` (ou `anthropic` ou `gemini`) dans `.env`.

### 2. Gmail API (OAuth2)

1. Aller sur [console.cloud.google.com](https://console.cloud.google.com/)
2. Creer un projet (ou en selectionner un)
3. Activer l'**API Gmail** : APIs & Services > Enable APIs > Gmail API
4. Creer des identifiants OAuth2 :
   - APIs & Services > Credentials > Create Credentials > **OAuth client ID**
   - Type d'application : **Desktop App**
   - Telecharger le fichier JSON
5. Renommer le fichier en `credentials.json`
6. Le placer dans le dossier `credentials/`
7. Au premier lancement, une fenetre s'ouvrira pour autoriser l'acces

### 3. Recherche Web (choisir UN)

| Provider | Variable | Comment obtenir la cle |
|----------|----------|----------------------|
| **Tavily** (recommande) | `TAVILY_API_KEY` | [app.tavily.com](https://app.tavily.com/home) - Gratuit : 1000 req/mois |
| **SerpAPI** | `SERPAPI_KEY` | [serpapi.com](https://serpapi.com/manage-api-key) - Gratuit : 100 req/mois |

### 4. WhatsApp via Twilio

1. S'inscrire sur [twilio.com](https://www.twilio.com) (gratuit)
2. Dans la Console > Account Info : copier **Account SID** et **Auth Token**
3. Activer le sandbox WhatsApp :
   - Messaging > Try it out > Send a WhatsApp message
   - Envoyer `join <mot-cle>` au numero Twilio depuis votre WhatsApp
4. Configurer le webhook (pour les reponses) :
   - Dans le sandbox, mettre votre URL : `https://votre-url.com/webhook/whatsapp`
   - Pour le dev local : `ngrok http 5000` puis utiliser l'URL ngrok

### 5. Infos entreprise

Editer `config.yaml` avec vos informations (nom, adresse, SIRET, etc.). Ces infos apparaissent sur les PDF generes.

## Utilisation

```bash
# Lancer la boucle de surveillance (mode production)
python -m src run

# Verifier la boite mail une seule fois
python -m src check

# Tester la connexion IA
python -m src test-ai

# Tester la connexion Gmail
python -m src test-gmail

# Envoyer un message test WhatsApp
python -m src test-whatsapp

# Generer un PDF de test
python -m src test-pdf

# Mode verbose (debug)
python -m src run -v
```

### Commandes WhatsApp

Quand un devis est detecte et la proposition generee, vous recevez un message WhatsApp. Repondez :

| Commande | Action |
|----------|--------|
| **ok** / **oui** | Approuver → le devis est envoye au client par email |
| **non** | Refuser → l'email n'est pas envoye |

## Tests

```bash
pytest tests/ -v
```

## Design Patterns

| Pattern | Utilisation |
|---------|-------------|
| **Strategy** | Providers IA et recherche interchangeables |
| **Template Method** | Logique commune dans base.py, seul _call_api() est abstrait |
| **Factory** | Creation du bon provider depuis la config |
| **Pipeline** | Detection → Analyse → Recherche → Generation → PDF → WhatsApp → Email |
| **Observer** | Webhook WhatsApp declenche l'envoi email via callback |

## Securite

- **OAuth2** pour Gmail (pas de mot de passe stocke)
- **Cles API dans .env** (jamais en dur), permissions 600
- **Validation signature Twilio** sur le webhook
- **Autoescape Jinja2** dans le template PDF (anti-injection HTML)
- **Timeouts** sur toutes les requetes API
- **Fichier .env verifie** au demarrage (alerte si permissions trop ouvertes)

## Stack technique

- **Python 3.11+** avec type hints
- **OpenAI / Anthropic / Gemini** — analyse et generation IA
- **Gmail API** (OAuth2) — lecture et envoi d'emails
- **Tavily / SerpAPI** — recherche web pour l'etude de marche
- **WeasyPrint + Jinja2** — generation PDF professionnelle
- **Twilio** — notifications WhatsApp
- **Flask** — webhook pour les reponses WhatsApp
- **Rich** — interface CLI coloree
