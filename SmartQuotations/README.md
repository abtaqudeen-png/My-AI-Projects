# SmartQuotations AI

**AI-Powered Smart Quotation Management Platform**

SmartQuotations AI is a multi-company quotation management platform that uses Generative AI to transform customer requests into structured quotation items, match them with company products, and simplify the quotation creation process.

**Live Demo:** [Open SmartQuotations AI](https://smartquotations.abtaqudeen.workers.dev/)

## Screenshots

![SmartQuotations Screenshot 1](docs/screenshots/sq1.png)

![SmartQuotations Screenshot 2](docs/screenshots/sq2.png)

![SmartQuotations Screenshot 3](docs/screenshots/sq3.png)

## Key Features

- **AI-Powered Extraction:** Convert natural-language customer requests into structured quotation items.
- **Intelligent Product Matching:** Match extracted items against the company's product catalog.
- **Multi-Company Support:** Manage quotations and products across different companies.
- **Role-Based Access:** Support for owners, administrators, and members.
- **Quotation Management:** Create, review, save, and manage quotations.
- **Automated PDF Generation:** Generate professional quotation documents.
- **Multi-Currency Support:** SAR, YER, and USD.
- **Quotation Calculations:** Support for tax, discounts, and totals.
- **Human Review:** Review extracted items before approving quotations.

## Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | React 19, Vite 8, JavaScript |
| UI | CSS, Lucide React |
| Backend | Python, FastAPI |
| Database | Supabase |
| Authentication | Supabase Auth |
| AI Integration | Groq API |
| AI Model | GPT-OSS-20B |
| PDF Generation | html2pdf.js |
| Deployment | Cloudflare Workers |

## Architecture

```text
React Frontend
      |
      v
Supabase Authentication
      |
      v
FastAPI Backend
      |
      +---- Supabase Database
      |
      +---- Groq AI
      |
      v
Structured Quotation Items
      |
      v
Review and Approval
      |
      v
Quotation PDF
```

## Local Installation

### Requirements

- Node.js and npm
- Python 3.13+
- Supabase project
- Groq API key

### 1. Clone the repository

```bash
git clone https://github.com/abtaqudeen-png/My-AI-Projects.git
cd My-AI-Projects/SmartQuotations
```

### 2. Install frontend dependencies

```bash
npm install
```

### 3. Configure environment variables

Create a `.env` file in the project root:

```env
VITE_SUPABASE_URL=your_supabase_url
VITE_SUPABASE_PUBLISHABLE_KEY=your_supabase_publishable_key
VITE_API_BASE_URL=http://127.0.0.1:8000

SUPABASE_URL=your_supabase_url
SUPABASE_PUBLISHABLE_KEY=your_supabase_publishable_key

GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-20b
```

Never commit `.env` or expose private API keys.

### 4. Start the frontend

```bash
npm run dev
```

Frontend address:

```text
http://localhost:5173
```

### 5. Set up the backend

Open another terminal:

```bash
cd backend

python -m venv .venv

.venv\Scripts\activate

pip install -r requirements-local.txt
```

Start FastAPI:

```bash
uvicorn main:app --reload --port 8000
```

Backend address:

```text
http://127.0.0.1:8000
```

API documentation:

```text
http://127.0.0.1:8000/docs
```

## Project Structure

```text
SmartQuotations/
|
+-- backend/
|   +-- routers/
|   +-- services/
|   +-- main.py
|   +-- config.py
|
+-- src/
|   +-- components/
|   +-- pages/
|   +-- services/
|   +-- hooks/
|   +-- layouts/
|   +-- lib/
|
+-- public/
+-- docs/
|   +-- screenshots/
|
+-- package.json
+-- index.html
+-- README.md
+-- README_AR.md
```

## AI Workflow

1. The user submits a customer request.
2. The backend validates the authenticated user.
3. Company membership and permissions are verified.
4. Active company products are retrieved.
5. Groq AI extracts quotation items and matches products.
6. The system validates the AI response and pricing data.
7. The user reviews and approves the quotation.
8. The quotation is saved and a PDF document is generated.

## Security

- Supabase authentication.
- Company membership verification.
- Role-based authorization.
- Environment-based API credentials.
- No private API keys stored in frontend source code.

## Developer

**Taqi Al-Deen Abdullah Mohammed Saeed**

AI Automation Engineer | AI Application Developer

GitHub: [abtaqudeen-png](https://github.com/abtaqudeen-png)

---

*SmartQuotations AI — Turning customer requests into professional quotations with AI.*