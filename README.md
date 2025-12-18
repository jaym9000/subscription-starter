# AI Email Agent

A multi-agent AI system that reads and responds to emails from your Hotmail/Outlook mailbox. Built with OpenAI's Agents SDK and Microsoft Graph API.

## Features

- **Multi-Agent Architecture**: Specialized agents for classification, analysis, and response drafting
- **Smart Email Classification**: Automatically categorizes emails by priority (urgent/important/routine/spam) and type (inquiry/complaint/support/etc.)
- **Context-Aware Responses**: Analyzes email content and conversation history to draft appropriate responses
- **Draft Management**: Creates draft responses for review before sending - never sends without approval
- **Missing Context Handling**: When information is missing to respond fully, saves drafts with placeholders and tracks what's needed
- **User Preferences**: Learns and applies your preferred communication style

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                     COORDINATOR AGENT                            │
│         Orchestrates workflow and delegates to specialists       │
└───────────────────────────┬─────────────────────────────────────┘
                            │
            ┌───────────────┼───────────────┐
            ▼               ▼               ▼
    ┌───────────────┐ ┌───────────────┐ ┌───────────────┐
    │   CLASSIFIER  │ │   ANALYZER    │ │    WRITER     │
    │    AGENT      │ │    AGENT      │ │    AGENT      │
    │               │ │               │ │               │
    │ • Priority    │ │ • Intent      │ │ • Draft       │
    │ • Category    │ │ • Sentiment   │ │   responses   │
    │ • Response    │ │ • Context     │ │ • Handle      │
    │   needed?     │ │   needs       │ │   missing ctx │
    └───────────────┘ └───────────────┘ └───────────────┘
```

## Prerequisites

1. **Python 3.9+**
2. **OpenAI API Key** - Get from [OpenAI Platform](https://platform.openai.com/api-keys)
3. **Microsoft Azure App Registration** - For accessing Hotmail/Outlook

## Setup

### 1. Clone and Install Dependencies

```bash
# Install dependencies
pip install -r requirements.txt
```

### 2. Configure Azure App (for Hotmail/Outlook access)

1. Go to [Azure Portal](https://portal.azure.com)
2. Navigate to **Azure Active Directory** > **App registrations** > **New registration**
3. Fill in the form:
   - **Name**: "AI Email Agent" (or your choice)
   - **Supported account types**: Select "Personal Microsoft accounts only" or "Accounts in any organizational directory and personal Microsoft accounts"
   - **Redirect URI**: Select "Public client/native" and enter `http://localhost`
4. After creation, note the **Application (client) ID**
5. Go to **API permissions** > **Add a permission** > **Microsoft Graph** > **Delegated permissions**
6. Add these permissions:
   - `Mail.Read`
   - `Mail.ReadWrite`
   - `Mail.Send`
   - `User.Read`
7. Click **Grant admin consent** (if you have admin rights)

### 3. Configure Environment Variables

```bash
# Copy the example file
cp .env.example .env
```

Edit `.env` with your values:

```env
# OpenAI Configuration
OPENAI_API_KEY=sk-your-api-key-here

# Microsoft Graph API Configuration
MS_CLIENT_ID=your-azure-app-client-id
MS_TENANT_ID=common  # Use 'common' for personal accounts

# Agent Configuration
AGENT_MODEL=gpt-4o
MAX_EMAILS_TO_PROCESS=10
AUTO_SEND_RESPONSES=false
```

## Usage

### Interactive Mode (Recommended)

```bash
python main.py
```

This launches an interactive menu where you can:
1. Process unread emails
2. Process all recent emails
3. Process a specific email by ID
4. Check pending responses (drafts waiting for more context)
5. Logout from Microsoft

### Command Line Mode

```bash
# Process unread emails
python main.py process

# Process all recent emails (not just unread)
python main.py process --all --limit 20

# Process a specific email by ID
python main.py single <email_id>

# Check pending responses
python main.py pending
```

### First Run

On first run, you'll be prompted to authenticate with Microsoft:

1. The app will display a URL and a code
2. Open the URL in your browser
3. Sign in with your Hotmail/Outlook account
4. Enter the code when prompted
5. Grant the requested permissions

Your authentication token is cached locally for future sessions.

## How It Works

### Email Processing Flow

1. **Fetch**: Coordinator retrieves emails from your inbox
2. **Classify**: Classifier agent determines priority and category
3. **Analyze**: Analyzer agent extracts intent, key points, and context requirements
4. **Draft**: Writer agent creates an appropriate response

### Handling Missing Context

When the AI doesn't have enough information to respond:

1. A draft is created with placeholders: `[NEED: specific information]`
2. A note is added explaining what's missing
3. The email is tracked in "pending responses"
4. Run `pending` command later to review and update

### Example Draft with Missing Context

```
Subject: Re: Project Timeline Question

Hi John,

Thank you for your email about the project timeline.

[NEED: Current project status and milestones]

I'll follow up with more specific dates once I have [NEED: confirmation from the team].

Best regards,
[Your name]

---DRAFT NOTE: This response needs:
- Current project status
- Team availability for next phase
- Confirmed milestone dates
---
```

## Project Structure

```
email-agent/
├── agents/               # AI agents
│   ├── coordinator.py    # Main orchestrator
│   ├── email_classifier.py
│   ├── email_analyzer.py
│   └── email_writer.py
├── tools/                # Agent tools
│   ├── email_tools.py    # Email operations
│   └── context_tools.py  # Context management
├── services/             # External services
│   ├── auth.py           # Microsoft authentication
│   └── graph_client.py   # Microsoft Graph API client
├── models/               # Data models
│   └── email_models.py   # Pydantic models
├── config/               # Configuration
│   └── settings.py       # Settings from environment
├── main.py               # Entry point
├── requirements.txt      # Dependencies
├── .env.example          # Environment template
└── README.md             # This file
```

## Security Considerations

- **Drafts Only**: By default, responses are saved as drafts for human review
- **No Auto-Send**: The `--auto-send` flag exists but is disabled by default
- **Token Security**: Authentication tokens are stored locally in `token_cache.json`
- **API Keys**: Never commit your `.env` file (it's in `.gitignore`)

## Troubleshooting

### Authentication Issues

**"You can't sign in with a personal account"**
- Ensure your Azure app is configured for personal accounts
- Use `MS_TENANT_ID=common` or `MS_TENANT_ID=consumers`

**"Token expired"**
- Delete `token_cache.json` and re-authenticate
- Run the app in interactive mode to trigger new login

### API Errors

**"Insufficient permissions"**
- Verify all required permissions are added in Azure app
- Ensure admin consent is granted

**"Rate limit exceeded"**
- Reduce `MAX_EMAILS_TO_PROCESS` in `.env`
- Wait a few minutes before retrying

## Contributing

Contributions are welcome! Please feel free to submit issues and pull requests.

## License

MIT License - see LICENSE file for details.
