import pandas as pd
from typing import Dict, Any

def run_mna_pro_forma(acquirer_data: Dict[str, Any], target_data: Dict[str, Any], historicals_acquirer: pd.DataFrame, historicals_target: pd.DataFrame, assumptions: Dict[str, Any]) -> Dict[str, Any]:
    """
    Runs the Accretion / Dilution analysis based on historical Net Income.
    """
    # 1. STANDALONE METRICS
    # We use LTM (Last Twelve Months) Net Income
    def get_ni(hist_df):
        if 'Net_Income' in hist_df.columns:
            return hist_df['Net_Income'].iloc[-1]
        else:
            ebit = hist_df['EBIT'].iloc[-1] if 'EBIT' in hist_df.columns else 0
            # Try to grab taxes
            taxes = hist_df['Taxes'].iloc[-1] if 'Taxes' in hist_df.columns else 0
            return ebit - taxes
            
    acq_net_income = get_ni(historicals_acquirer)
    tgt_net_income = get_ni(historicals_target)
    
    # If the companies have preferred dividends or something yfinance misses, we'd need to subtract. 
    # For automation, EBIAT is a close proxy if Net Income column is malformed.
    if pd.isna(acq_net_income) or acq_net_income == 0:
        acq_net_income = historicals_acquirer['EBIT'].iloc[-1] * (1 - assumptions['Tax_Rate'])
    if pd.isna(tgt_net_income) or tgt_net_income == 0:
        tgt_net_income = historicals_target['EBIT'].iloc[-1] * (1 - assumptions['Tax_Rate'])
        
    acq_shares = acquirer_data['shares_outstanding']
    tgt_shares = target_data['shares_outstanding']
    
    acq_standalone_eps = acq_net_income / acq_shares if acq_shares > 0 else 0
    tgt_standalone_eps = tgt_net_income / tgt_shares if tgt_shares > 0 else 0
    
    # 2. FINANCING ADJUSTMENTS (Tax Affected)
    tax_rate = assumptions['Tax_Rate']
    
    # A. Foregone Interest on Cash
    pre_tax_foregone_interest = assumptions['Amount_Cash'] * assumptions['Foregone_Interest_Rate']
    post_tax_foregone_interest = pre_tax_foregone_interest * (1 - tax_rate)
    
    # B. Interest on New Debt
    pre_tax_new_interest = assumptions['Amount_Debt'] * assumptions['New_Debt_Interest_Rate']
    post_tax_new_interest = pre_tax_new_interest * (1 - tax_rate)
    
    # C. Total Financing Cost to Net Income
    total_financing_adjustments = -(post_tax_foregone_interest + post_tax_new_interest)
    
    # 3. SHARE ISSUANCE
    acq_current_price = acquirer_data['market_price']
    new_shares_issued = assumptions['Amount_Stock'] / acq_current_price if acq_current_price > 0 else 0
    pro_forma_shares = acq_shares + new_shares_issued
    
    # 4. PRO FORMA NET INCOME
    post_tax_synergies = assumptions['Post_Tax_Synergies']
    
    pro_forma_net_income = acq_net_income + tgt_net_income + total_financing_adjustments + post_tax_synergies
    
    # 5. ACCRETION / DILUTION CALCULATION
    pro_forma_eps = pro_forma_net_income / pro_forma_shares if pro_forma_shares > 0 else 0
    
    accretion_dilution_dollar = pro_forma_eps - acq_standalone_eps
    accretion_dilution_pct = (accretion_dilution_dollar / acq_standalone_eps) if acq_standalone_eps > 0 else 0
    
    result_type = "Accretive" if accretion_dilution_dollar > 0 else "Dilutive"
    
    return {
        'Acquirer_Standalone_NI': acq_net_income,
        'Target_Standalone_NI': tgt_net_income,
        'Acquirer_Standalone_EPS': acq_standalone_eps,
        'Target_Standalone_EPS': tgt_standalone_eps,
        'Post_Tax_Foregone_Interest': post_tax_foregone_interest,
        'Post_Tax_New_Interest': post_tax_new_interest,
        'Total_Financing_Adjustments': total_financing_adjustments,
        'New_Shares_Issued': new_shares_issued,
        'Pro_Forma_Shares': pro_forma_shares,
        'Pro_Forma_NI': pro_forma_net_income,
        'Pro_Forma_EPS': pro_forma_eps,
        'Accretion_Dilution_Dollar': accretion_dilution_dollar,
        'Accretion_Dilution_Pct': accretion_dilution_pct,
        'Result_Type': result_type
    }
