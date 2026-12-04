# Retail Intelligence
### AI-Powered Retail Analytics and Demand Forecasting

Retail Intelligence is a data-driven application designed to help retailers understand sales performance, analyze historical trends, and forecast future demand using machine learning.

The project combines data analysis, predictive modeling, interactive dashboards, and an AI-powered assistant in one application.

## Key Features

- **Sales Analysis:** Explore historical sales data and identify important business trends.
- **Interactive Dashboard:** View key performance indicators and sales insights through a Streamlit interface.
- **Daily Sales Forecasting:** Predict future daily sales using historical sales patterns.
- **Product Family Demand Forecasting:** Forecast demand for 33 product families over a 30-day horizon.
- **Machine Learning:** Use LightGBM to learn patterns from historical sales and engineered time-based features.
- **AI Assistant:** Ask business-related questions through an assistant powered by Groq API.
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
| Groq API | AI-powered assistant |

## Project Structure

```text
Retail-Intelligence/
│
├── .streamlit/       # Streamlit configuration
├── assets/           # Application assets
├── dashboard/
│   ├── assets/       # Dashboard resources
│   ├── components/   # Reusable UI components
│   ├── locales/      # Language and localization files
│   ├── pages/        # Application pages
│   ├── services/     # Application services
│   ├── tests/        # Application tests
│   └── utils/        # Shared utility functions
│
├── data/             # Project datasets
├── models/           # Trained model artifacts
├── notebooks/        # Data analysis and model development
├── reports/          # Generated reports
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

## Current Project Scope

The current implementation focuses on analyzing historical retail sales and forecasting demand using the available project dataset.

It is designed as a foundation for future integration with real retail systems, including Point of Sale (POS), ERP platforms, and store databases.

Forecasting performance depends on data quality, historical coverage, and model evaluation results.

## Future Development

- Integration with real retail data sources.
- Store-specific forecasting and model customization.
- Inventory optimization and replenishment recommendations.
- Advanced demand forecasting models.
- Expanded AI assistant capabilities.
- Automated data pipelines and scheduled model retraining.

## Project Status

Under active development.

---

**Retail Intelligence — Turning Retail Data into Actionable Insights.**