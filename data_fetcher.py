import yfinance as yf
import pandas as pd
import numpy as np
from typing import Dict, Any, Tuple

def fetch_financial_data(ticker_symbol: str) -> Dict[str, Any]:
    """
    Fetches required financial data for a given ticker using yfinance.
    Returns a dictionary containing historical financials and current market data.
    """
    print(f"Fetching data for {ticker_symbol}...")
    ticker = yf.Ticker(ticker_symbol)
    
    # Financial statements (Annual)
    try:
        income_stmt = ticker.financials
        balance_sheet = ticker.balance_sheet
        cash_flow = ticker.cashflow
    except Exception as e:
        raise Exception(f"Failed to fetch financial statements for {ticker_symbol}: {e}")

    # Transpose to have dates as index (rows) and accounts as columns
    inc_stmt = income_stmt.T
    bal_sheet = balance_sheet.T
    cf_stmt = cash_flow.T
    
    # Sort index to ensure chronological order (oldest to newest)
    inc_stmt = inc_stmt.sort_index()
    bal_sheet = bal_sheet.sort_index()
    cf_stmt = cf_stmt.sort_index()

    # Get market data
    info = ticker.info
    market_price = info.get('currentPrice', info.get('previousClose', 0))
    shares_outstanding = info.get('sharesOutstanding', 0)
    beta = info.get('beta', 1.0) # default to 1.0 if not found
    
    # Fetch Risk-Free Rate (10-Year Treasury Yield: ^TNX)
    print("Fetching Risk-Free Rate (^TNX)...")
    try:
        tnx = yf.Ticker("^TNX")
        # getting the latest closing price
        hist = tnx.history(period="1d")
        risk_free_rate = hist['Close'].iloc[-1] / 100.0 if not hist.empty else 0.04  # Default 4%
    except Exception as e:
        print(f"Failed to fetch ^TNX, defaulting to 4.0%. Error: {e}")
        risk_free_rate = 0.04

    data = {
        'ticker': ticker_symbol,
        'income_statement': inc_stmt,
        'balance_sheet': bal_sheet,
        'cash_flow': cf_stmt,
        'market_price': market_price,
        'shares_outstanding': shares_outstanding,
        'beta': beta,
        'risk_free_rate': risk_free_rate,
        'info': info
    }
    
    print(f"Data fetching complete for {ticker_symbol}.")
    return data

if __name__ == "__main__":
    # Test block
    data = fetch_financial_data("AAPL")
    print("\n--- Market Data ---")
    print(f"Price: ${data['market_price']}")
    print(f"Shares Out: {data['shares_outstanding']:,.0f}")
    print(f"Beta: {data['beta']}")
    print(f"Risk Free Rate: {data['risk_free_rate']:.2%}")
    print("\n--- Income Statement Snippet ---")
    print(data['income_statement'].head())
