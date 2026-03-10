import pandas as pd
from typing import Dict, Any

def generate_mna_assumptions(acquirer_data: Dict[str, Any], target_data: Dict[str, Any], historicals_acquirer: pd.DataFrame, historicals_target: pd.DataFrame) -> Dict[str, Any]:
    """
    Sets up the initial M&A transaction structure.
    Determines Purchase Value, Financing Mix, and expected Synergies.
    """
    
    # --- TRANSACTION ASSUMPTIONS ---
    offer_premium_pct = 0.25  # Offer a 25% premium on Target's current share price
    
    target_current_price = target_data['market_price']
    offer_price_per_share = target_current_price * (1 + offer_premium_pct)
    
    target_shares = target_data['shares_outstanding']
    purchase_equity_value = offer_price_per_share * target_shares
    
    # --- FINANCING MIX ---
    # How is the Acquirer paying for the Target?
    pct_cash = 0.20  # Cash on the Balance Sheet
    pct_debt = 0.30  # Issuing New Debt
    pct_stock = 0.50 # Issuing New Acquirer Stock
    
    amount_cash = purchase_equity_value * pct_cash
    amount_debt = purchase_equity_value * pct_debt
    amount_stock = purchase_equity_value * pct_stock
    
    # Sanity Error Check
    assert round(pct_cash + pct_debt + pct_stock, 2) == 1.0, "Financing mix must equal 100%"
    assert round(amount_cash + amount_debt + amount_stock, 2) == round(purchase_equity_value, 2), "Funding amounts must equal Purchase Equity Value"
    
    # --- FINANCING RATES ---
    foregone_interest_on_cash = 0.04  # Earning 4% interest previously, will lose this
    interest_rate_on_new_debt = 0.06  # Cost to borrow the 30% debt
    
    tax_rate = 0.25 # Corporate Tax Rate for taking the deduction on interest
    
    # --- SYNERGIES ---
    # Assume pre-tax cost synergies equal to 5% of combined revenue
    acq_rev = historicals_acquirer['Revenue'].iloc[-1]
    tgt_rev = historicals_target['Revenue'].iloc[-1]
    pre_tax_synergies = (acq_rev + tgt_rev) * 0.05
    post_tax_synergies = pre_tax_synergies * (1 - tax_rate)

    assumptions = {
        'Offer_Premium': offer_premium_pct,
        'Offer_Price_Per_Share': offer_price_per_share,
        'Purchase_Equity_Value': purchase_equity_value,
        'Mix_Cash': pct_cash,
        'Mix_Debt': pct_debt,
        'Mix_Stock': pct_stock,
        'Amount_Cash': amount_cash,
        'Amount_Debt': amount_debt,
        'Amount_Stock': amount_stock,
        'Foregone_Interest_Rate': foregone_interest_on_cash,
        'New_Debt_Interest_Rate': interest_rate_on_new_debt,
        'Tax_Rate': tax_rate,
        'Pre_Tax_Synergies': pre_tax_synergies,
        'Post_Tax_Synergies': post_tax_synergies
    }
    
    return assumptions
