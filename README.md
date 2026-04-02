# Stock Market Analysis Project

## Overview

This project is focused on dissecting Earnings Per Share (EPS) of publicly traded companies and providing immediate analysis to understand a company's current financial health and potential future trends related to EPS. The data pipeline combines data from Alpha Vantage's free API with web scraping techniques to gather information, including weekly stock data, cash flow, stock splits, future earnings, and analyst predictions.

## Key Features

- Utilizes Alpha Vantage's API for financial data.
- Incorporates web scraping to gather weekly stock data, cash flow, stock splits, future earnings, and analyst predictions.
- Analyzes the EPS of popular companies like Apple, Costco, Coca-Cola, etc.
- Explores cyclical patterns and seasonal predictability in earnings.
- Considers consumer spending patterns in relation to companies' EPS numbers.
- Addresses questions related to inflation and its impact on the economy.

## Usage

1. Clone this repository to your local machine.
2. Create a virtual environment and install dependencies (use **Python 3.10+**, e.g. `python3.11`):

   ```bash
   cd stocks
   python3 -m venv .venv
   source .venv/bin/activate   # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```

   Optionally register the environment for Jupyter:

   ```bash
   python -m ipykernel install --user --name=stocks --display-name="Python (stocks)"
   ```

   Then choose that kernel when opening `Stock_Market_EPS.ipynb`.

3. Run the data pipeline to collect financial data.
4. Analyze the collected data to gain insights into EPS trends.
5. Explore the results to make informed investment decisions.

Set `ALPHA_VANTAGE_API_KEY` in your environment before running the notebook, copy `.env.example` to `.env` and add your key (loaded automatically by `configure_notebook()`), or enter the key when prompted.

## Data Sources

- Alpha Vantage API: Provides financial data.
- Web Scraping: Gathers additional data related to weekly stock performance, cash flow, stock splits, future earnings, and analyst predictions.

## Future Improvements

- Enhance data visualization for clearer insights.
- Implement machine learning models for predictive analysis.
- Explore more economic indicators and external factors affecting EPS.


