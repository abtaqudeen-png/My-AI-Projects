# MarketMind AI

**AI-Powered Marketing Automation Platform**

MarketMind AI is an intelligent marketing automation system designed to help businesses understand market trends, analyze competitors, generate marketing content, create visual media, and manage social media publishing.

## Key Features

- **Trend Analysis:** Collects and analyzes market trends to identify marketing opportunities.
- **Competitor Analysis:** Discovers and analyzes nearby competitors using OpenStreetMap data.
- **AI Content Generation:** Generates marketing posts, captions, and campaign ideas.
- **AI Media Generation:** Creates marketing visuals using AI-powered image generation.
- **Marketing Recommendations:** Combines analytical results into actionable marketing insights.
- **Instagram Integration:** Supports content publishing through Instagram integration.
- **Management Dashboard:** Provides a centralized interface for reviewing results and managing the system.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend development |
| FastAPI | REST API |
| Groq API | AI inference |
| SQLite | Data storage |
| HTML, CSS, JavaScript | Dashboard |
| OpenStreetMap | Competitor discovery |
| Cloudflare | AI media infrastructure |
| Instagram API | Social media publishing |

## System Architecture

The platform uses specialized AI agents:

1. Trend Analysis Agent
2. Competitor Analysis Agent
3. Content Generation Agent
4. Media Generation Agent

These agents work together to support the marketing workflow and generate actionable recommendations.

## Project Structure

```text
MarketMind-AI/
├── agents/
├── database/
├── dashboard/
├── media/
│   └── generated/
├── research/
├── workflows/
├── main.py
├── requirements.txt
└── .gitignore
```

## Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/abtaqudeen-png/My-AI-Projects.git
cd My-AI-Projects/MarketMind-AI
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

### 3. Activate it

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure environment variables

Create a `.env` file and configure the required API credentials.

**Never publish API keys or secret tokens.**

### 6. Run the application

```bash
uvicorn main:app --reload
```

Dashboard:

```text
http://127.0.0.1:8000/dashboard-ui
```

API health check:

```text
http://127.0.0.1:8000/health
```

## Project Goal

To demonstrate how AI agents, data analysis, and automation can work together to build a practical marketing intelligence and automation platform.

## Developer

**Taqi Al-Deen Abdullah Mohammed Saeed**

AI Automation & Software Development

GitHub: https://github.com/abtaqudeen-png