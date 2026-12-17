# Retail Intelligence
### AI-Powered Retail Analytics and Demand Forecasting
🚀 **Live Demo:** https://retail-demand-ai.streamlit.app/
Retail Intelligence is a data-driven application designed to help retailers understand sales performance, analyze historical trends, and forecast future demand using machine learning.

The project combines data analysis, predictive modeling, interactive dashboards, and a Retrieval-Augmented Generation (RAG) powered AI assistant in one bilingual application.

## Key Features

- **Sales Analysis:** Explore historical sales data and identify important business trends.
- **Interactive Dashboard:** View key performance indicators and sales insights through a Streamlit interface.
- **Daily Sales Forecasting:** Predict future daily sales using historical sales patterns.
- **Product Family Demand Forecasting:** Forecast demand for 33 product families over a 30-day horizon.
- **Machine Learning:** Use LightGBM to learn patterns from historical sales and engineered time-based features.
- **AI Assistant:** Ask business-related questions through an assistant powered by Groq API.
- **Retrieval-Augmented Generation (RAG):** Retrieve relevant information from a bilingual PDF knowledge base to provide context-aware answers.
- **Semantic Search:** Use multilingual text embeddings and ChromaDB to find relevant knowledge passages.
- **Source References:** Display document filenames and page numbers for retrieved knowledge.
- **Bilingual Interface:** Support for Arabic and English.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core programming language |
| Pandas | Data processing and analysis |
| LightGBM | Machine learning and demand forecasting |
| Streamlit | Interactive web application |
| Plotly | Data visualization |
| Jupyter Notebook | Data exploration and model development |
| Groq API | AI-powered response generation |
| Sentence Transformers | Multilingual text embeddings |
| ChromaDB | Vector storage and semantic retrieval |
| PyMuPDF | PDF text extraction |

## Project Structure

```text
Retail-Intelligence/
│
├── .streamlit/              # Streamlit configuration
├── dashboard/
│   ├── assets/              # Dashboard resources
│   ├── components/          # Reusable UI components
│   ├── locales/             # Arabic and English translations
│   ├── pages/               # Application pages
│   ├── services/
│   │   ├── assistant_service.py
│   │   ├── chunking_service.py
│   │   ├── document_service.py
│   │   ├── rag_service.py
│   │   └── vector_store_service.py
│   ├── tests/               # Application tests
│   └── utils/               # Shared utility functions
│
├── data/                    # Project datasets
├── knowledge_base/
│   ├── documents/           # PDF knowledge documents
│   └── vector_store/        # Persistent vector database
│
├── models/                  # Trained model artifacts
├── notebooks/               # Data analysis and model development
├── reports/                 # Generated reports
│
├── requirements.txt
└── README.md
```

## Forecasting Approach

The project uses historical sales data to build predictive features, including:

- Calendar features such as day of the week, month, and year.
- Previous sales values (lag features).
- Rolling averages over historical periods.
- Product family information.

The family-level forecasting model uses LightGBM to learn relationships between these features and historical sales.

Model performance is evaluated using historical holdout data and metrics such as:

- MAE
- RMSE
- WAPE

The family-level forecasting workflow evaluates the model on the last 30 days of historical data before generating future forecasts.

## AI Assistant and RAG Architecture

The AI assistant combines Large Language Model (LLM) capabilities with project-specific data and a document-based knowledge retrieval system.

### Architecture Components

1. **Document Processing:** Extract text from Arabic and English PDF documents using PyMuPDF.
2. **Text Chunking:** Split extracted content into smaller overlapping passages for retrieval.
3. **Text Embeddings:** Convert text passages into multilingual vector representations using Sentence Transformers.
4. **Vector Storage:** Store and manage embeddings and document metadata using ChromaDB.
5. **Semantic Retrieval:** Retrieve relevant knowledge passages based on user questions.
6. **Response Generation:** Use Groq API with retrieved knowledge and available project context to generate responses.

### Knowledge Sources

The knowledge base supports Arabic and English PDF documents.

Retrieved passages preserve source metadata, including:

- Source document filename.
- Original PDF page number.
- Relevant text passages.

The assistant can use retrieved document knowledge alongside available project services for sales analysis, demand forecasting, product family insights, and model performance questions.

The current RAG implementation focuses on PDF-based knowledge retrieval, with support for expanding the knowledge sources in future development.

## Installation

### 1. Clone the repository

```bash
git clone <YOUR_REPOSITORY_URL>
cd Retail-Intelligence
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

### 3. Activate the environment

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

## Configuration

The AI assistant requires a Groq API key.

Create a `.env` file in the project root:

```env
GROQ_API_KEY=your_groq_api_key
```

Keep your API key private. Never commit your `.env` file or expose API credentials on GitHub.

## Run the Application

From the project root, execute:

```bash
streamlit run .\dashboard\streamlit_app.py
```

The application will open in your browser.

## Knowledge Base Setup

Place your PDF knowledge documents inside:

```text
knowledge_base/documents/
```

The vector database is stored locally in:

```text
knowledge_base/vector_store/
```

PDF documents and generated vector database files are excluded from Git tracking to avoid committing large or locally generated data.

The knowledge base must be indexed locally before document-based retrieval can be used. The corresponding vector store is generated by the project's indexing workflow.

## Current Project Scope

The current implementation focuses on analyzing historical retail sales and forecasting demand using the available project dataset.

It also integrates a bilingual AI assistant with document-based knowledge retrieval and access to available analytical and forecasting services.

The application is designed as a foundation for future integration with real retail systems, including Point of Sale (POS), ERP platforms, and store databases.

Forecasting performance depends on data quality, historical coverage, and model evaluation results. AI-generated responses also depend on the relevance and quality of retrieved knowledge and available project data.

## Future Development

- Integration with real retail data sources.
- Store-specific forecasting and model customization.
- Inventory optimization and replenishment recommendations.
- Advanced demand forecasting models.
- Improved RAG retrieval accuracy and source attribution.
- Support for additional knowledge formats beyond PDF.
- Expanded AI assistant capabilities.
- Automated data pipelines and scheduled model retraining.
- Measuring AI assistant reliability: hybrid retrieval, reranking, explicit "I don't know" behaviour when information is absent, and accuracy/source-grounding evaluation (e.g. with Ragas), with documented success and failure cases.
- Incorporating external demand factors into forecasting features, including public holidays and oil prices.
- Connecting an inventory database so forecasts can be matched against actual stock levels.

## Project Status

Under active development.

---

**Retail Intelligence — Turning Retail Data into Actionable Insights.**