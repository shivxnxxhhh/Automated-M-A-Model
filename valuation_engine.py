import pandas as pd
import numpy as np
from typing import Dict, Any, Tuple

def calculate_historical_metrics(data: Dict[str, Any]) -> pd.DataFrame:
    """
    Computes historical margin, growth, and cash flow items from the raw data.
    Returns a DataFrame of historical financials.
    """
    inc_stmt = data['income_statement']
    bal_sheet = data['balance_sheet']
    cf_stmt = data['cash_flow']

    # We need to map standard yfinance columns to our model
    # Note: Column names vary widely in yfinance depending on the company. 
    # We will try to map common names safely.

    historicals = pd.DataFrame()
    
    # Revenue
    rev_col = 'Total Revenue' if 'Total Revenue' in inc_stmt.columns else inc_stmt.columns[0]
    historicals['Revenue'] = inc_stmt[rev_col]

    # EBIT (Operating Income)
    ebit_col = 'Operating Income' if 'Operating Income' in inc_stmt.columns else ('EBIT' if 'EBIT' in inc_stmt.columns else inc_stmt.columns[1])
    historicals['EBIT'] = inc_stmt[ebit_col]

    # Taxes
    tax_col = 'Tax Provision' if 'Tax Provision' in inc_stmt.columns else ('Income Tax Expense' if 'Income Tax Expense' in inc_stmt.columns else None)
    historicals['Taxes'] = inc_stmt[tax_col] if tax_col else inc_stmt.get('Tax Provision', 0)

    # D&A 
    dna_col = 'Depreciation And Amortization' if 'Depreciation And Amortization' in cf_stmt.columns else None
    if dna_col is None:
        historicals['D&A'] = inc_stmt.get('Reconciled Depreciation', 0)
    else:
        historicals['D&A'] = cf_stmt[dna_col]

    # CapEx
    capex_col = 'Capital Expenditure' if 'Capital Expenditure' in cf_stmt.columns else None
    historicals['CapEx'] = cf_stmt[capex_col] if capex_col else 0
    # CapEx is usually negative in CF statements, make it positive for our math later or keep sign consistent
    if historicals['CapEx'].mean() < 0:
        historicals['CapEx'] = historicals['CapEx'].abs()

    # Net Working Capital (NWC) - approximation
    # NWC = Current Assets - Current Liabilities
    ca_col = 'Total Current Assets' if 'Total Current Assets' in bal_sheet.columns else None
    cl_col = 'Total Current Liabilities' if 'Total Current Liabilities' in bal_sheet.columns else None
    if ca_col and cl_col:
        historicals['NWC'] = bal_sheet[ca_col] - bal_sheet[cl_col]
        # Change in NWC (Delta NWC) - Positive means cash outflow (increase in NWC)
        historicals['Change_in_NWC'] = historicals['NWC'].diff()
    else:
        historicals['NWC'] = 0
        historicals['Change_in_NWC'] = 0 # Fallback

    # Calculate key ratios
    historicals['Revenue_Growth'] = historicals['Revenue'].pct_change()
    historicals['EBIT_Margin'] = historicals['EBIT'] / historicals['Revenue']
    historicals['Tax_Rate'] = historicals['Taxes'] / inc_stmt.get('Pretax Income', historicals['EBIT'])
    historicals['Tax_Rate'] = historicals['Tax_Rate'].clip(0, 0.4) # Reasonable bounds
    
    # Ensure no NaNs from early rows
    historicals = historicals.fillna(0)
    
    return historicals

def project_financials(historicals: pd.DataFrame, years: int = 5) -> Tuple[pd.DataFrame, Dict[str, float]]:
    """
    Projects financials out 'years' into the future based on historical averages.
    Returns the projected DataFrame and the assumptions dictionary used.
    """
    # Exclude year 0 (which has no growth calc) when taking average
    # We take recent 2 years or 3 years avg if available
    recent_growth = historicals['Revenue_Growth'].replace(0, np.nan).dropna().mean()
    if pd.isna(recent_growth): recent_growth = 0.05
    recent_ebit_margin = historicals['EBIT_Margin'].replace(0, np.nan).dropna().mean()
    if pd.isna(recent_ebit_margin): recent_ebit_margin = 0.15
    recent_tax_rate = historicals['Tax_Rate'].replace(0, np.nan).dropna().mean()
    if pd.isna(recent_tax_rate): recent_tax_rate = 0.21

    # D&A and CapEx as % of Revenue
    dna_pct_rev = (historicals['D&A'] / historicals['Revenue']).mean()
    capex_pct_rev = (historicals['CapEx'] / historicals['Revenue']).mean()
    
    # NWC as % of Revenue
    nwc_pct_rev = (historicals['NWC'] / historicals['Revenue']).mean()

    assumptions = {
        'Revenue_Growth_Rate': recent_growth,
        'EBIT_Margin': recent_ebit_margin,
        'Tax_Rate': recent_tax_rate,
        'Depreciation_PCT_Rev': dna_pct_rev,
        'CapEx_PCT_Rev': capex_pct_rev,
        'NWC_PCT_Rev': nwc_pct_rev
    }

    # Generate projection years
    last_year = historicals.index[-1]
    
    projections = []
    prev_rev = historicals['Revenue'].iloc[-1]
    prev_nwc = historicals['NWC'].iloc[-1]

    for i in range(1, years + 1):
        # We assume future year is simply +1 year. Handling exact timestamp indexing can be tricky, 
        # so we'll just label them Year_1, Year_2, etc.
        idx = f"Year_{i}"
        
        rev = prev_rev * (1 + assumptions['Revenue_Growth_Rate'])
        ebit = rev * assumptions['EBIT_Margin']
        taxes = ebit * assumptions['Tax_Rate']
        ebiat = ebit - taxes
        
        dna = rev * assumptions['Depreciation_PCT_Rev']
        capex = rev * assumptions['CapEx_PCT_Rev']
        
        nwc = rev * assumptions['NWC_PCT_Rev']
        change_nwc = nwc - prev_nwc
        
        # Unlevered Free Cash Flow (UFCF)
        # UFCF = EBIT*(1-t) + D&A - CapEx - Change in NWC
        ufcf = ebiat + dna - capex - change_nwc
        
        projections.append({
            'Revenue': rev,
            'EBIT': ebit,
            'Taxes': taxes,
            'EBIAT': ebiat,
            'D&A': dna,
            'CapEx': capex,
            'NWC': nwc,
            'Change_in_NWC': change_nwc,
            'UFCF': ufcf
        })
        
        prev_rev = rev
        prev_nwc = nwc

    proj_df = pd.DataFrame(projections, index=[f"Year_{i}" for i in range(1, years + 1)])
    return proj_df, assumptions

def calculate_wacc(data: Dict[str, Any], market_risk_premium: float = 0.055) -> Dict[str, float]:
    """
    Calculates the Weighted Average Cost of Capital (WACC).
    """
    bal_sheet = data['balance_sheet']
    inc_stmt = data['income_statement']
    
    # Cost of Equity (CAPM) = Risk Free Rate + Beta * Market Risk Premium
    risk_free_rate = data['risk_free_rate']
    beta = data['beta']
    cost_of_equity = risk_free_rate + beta * market_risk_premium

    # Debt and Equity Weights
    market_cap = data['market_price'] * data['shares_outstanding']
    
    # Try finding Total Debt
    total_debt = 0
    if 'Total Debt' in bal_sheet.columns:
        total_debt = bal_sheet['Total Debt'].iloc[-1]
    elif 'Long Term Debt' in bal_sheet.columns:
        total_debt += bal_sheet['Long Term Debt'].iloc[-1]
    
    total_capital = market_cap + total_debt
    
    weight_equity = market_cap / total_capital if total_capital > 0 else 1.0
    weight_debt = total_debt / total_capital if total_capital > 0 else 0.0

    # Cost of Debt (Interest Expense / Total Debt) - rough approx
    try:
        if 'Interest Expense' in inc_stmt.columns:
            # Dropna and get last valid item
            valid_interest = inc_stmt['Interest Expense'].dropna()
            int_exp = abs(valid_interest.iloc[-1]) if not valid_interest.empty else 0
        else:
            int_exp = 0
    except Exception:
        int_exp = 0
        
    cost_of_debt = (int_exp / total_debt) if total_debt > 0 else 0.05 # fallback 5%

    # Tax Rate
    tax_provision = inc_stmt.get('Tax Provision', pd.Series([0])).iloc[-1]
    pretax_income = inc_stmt.get('Pretax Income', pd.Series([0])).iloc[-1]
    tax_rate = (tax_provision / pretax_income) if pretax_income > 0 else 0.21
    tax_rate = min(max(tax_rate, 0), 0.4) # bound between 0% and 40%

    # WACC = (E/V * Ke) + (D/V * Kd * (1-t))
    wacc = (weight_equity * cost_of_equity) + (weight_debt * cost_of_debt * (1 - tax_rate))

    return {
        'Cost_of_Equity': cost_of_equity,
        'Cost_of_Debt': cost_of_debt,
        'Weight_Equity': weight_equity,
        'Weight_Debt': weight_debt,
        'Tax_Rate': tax_rate,
        'WACC': wacc,
        'Total_Debt': total_debt
    }

def perform_valuation(data: Dict[str, Any], proj_df: pd.DataFrame, wacc_data: Dict[str, float], terminal_growth_rate: float = 0.02) -> Dict[str, float]:
    """
    Discounts cash flows, calculates Terminal Value, and arrives at Implied Share Price.
    """
    wacc = wacc_data['WACC']
    
    # Calculate NPV of explicitly forecasted Free Cash Flows
    npv_fcfs = 0
    discount_factors = []
    discounted_fcfs = []
    
    for i, year in enumerate(proj_df.index, start=1):
        # Discount Factor = (1 + WACC)^t
        df = (1 + wacc) ** i
        discount_factors.append(df)
        
        dfcf = proj_df.loc[year, 'UFCF'] / df
        discounted_fcfs.append(dfcf)
        npv_fcfs += dfcf
        
    proj_df['Discount_Factor'] = discount_factors
    proj_df['Discounted_UFCF'] = discounted_fcfs

    # Terminal Value (Perpetuity Growth Method)
    # TV = Final Year FCF * (1 + g) / (WACC - g)
    final_year_fcf = proj_df['UFCF'].iloc[-1]
    
    # Check if WACC is greater than growth rate otherwise math breaks
    if wacc <= terminal_growth_rate:
        print("Warning: WACC is less than or equal to terminal growth. Adjusting WACC to 2% + TGR.")
        wacc = terminal_growth_rate + 0.02
        
    terminal_value = (final_year_fcf * (1 + terminal_growth_rate)) / (wacc - terminal_growth_rate)
    
    # Discount TV to PV
    discount_factor_tv = (1 + wacc) ** len(proj_df)
    pv_terminal_value = terminal_value / discount_factor_tv

    # Enterprise Value
    enterprise_value = npv_fcfs + pv_terminal_value

    # Bridge to Equity Value
    # Equity Value = Enterprise Value + Cash - Debt
    total_debt = wacc_data['Total_Debt']
    
    bal_sheet = data['balance_sheet']
    cash_col = 'Cash And Cash Equivalents' if 'Cash And Cash Equivalents' in bal_sheet.columns else ('Total Cash' if 'Total Cash' in bal_sheet.columns else None)
    total_cash = bal_sheet[cash_col].iloc[-1] if cash_col else 0
    
    equity_value = enterprise_value + total_cash - total_debt
    
    # Implied Share Price
    shares_out = data['shares_outstanding']
    implied_share_price = equity_value / shares_out if shares_out > 0 else 0

    return {
        'NPV_of_FCFs': npv_fcfs,
        'Terminal_Value': terminal_value,
        'PV_of_Terminal_Value': pv_terminal_value,
        'Enterprise_Value': enterprise_value,
        'Total_Cash': total_cash,
        'Total_Debt': total_debt,
        'Equity_Value': equity_value,
        'Shares_Outstanding': shares_out,
        'Implied_Share_Price': implied_share_price,
        'Current_Share_Price': data['market_price']
    }

if __name__ == "__main__":
    from data_fetcher import fetch_financial_data
    # Test block
    print("Running Valuation Engine test...")
    d = fetch_financial_data("MSFT")
    hist = calculate_historical_metrics(d)
    proj, assump = project_financials(hist)
    wacc_d = calculate_wacc(d)
    val = perform_valuation(d, proj, wacc_d)
    
    print("\n--- Valuation Summary ---")
    print(f"WACC: {wacc_d['WACC']:.2%}")
    print(f"Implied Share Price: ${val['Implied_Share_Price']:.2f}")
    print(f"Current Share Price: ${val['Current_Share_Price']:.2f}")
