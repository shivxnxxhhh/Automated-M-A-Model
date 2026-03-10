import pandas as pd
from typing import Dict, Any

def export_mna_to_excel(
    acquirer_ticker: str,
    target_ticker: str,
    assumptions: Dict[str, Any],
    results: Dict[str, Any]
):
    """
    Exports the M&A Accretion/Dilution Model to a formatted Excel workbook.
    """
    filename = f"{acquirer_ticker}_{target_ticker}_MNA_Model.xlsx"
    print(f"Exporting M&A model to {filename}...")

    with pd.ExcelWriter(filename, engine='xlsxwriter', engine_kwargs={'options': {'nan_inf_to_errors': True}}) as writer:
        workbook = writer.book

        header_format = workbook.add_format({'bold': True, 'fg_color': '#DCE6F1', 'border': 1})
        title_format = workbook.add_format({'bold': True, 'font_size': 14, 'font_color': '#1F497D'})
        currency_format = workbook.add_format({'num_format': '$#,##0.00'})
        percent_format = workbook.add_format({'num_format': '0.0%'})
        number_format = workbook.add_format({'num_format': '#,##0.00'})
        
        # Color coding for Accretive vs Dilutive
        accretive_format = workbook.add_format({'bold': True, 'font_color': '#006100', 'bg_color': '#C6EFCE', 'num_format': '0.0%'})
        dilutive_format = workbook.add_format({'bold': True, 'font_color': '#9C0006', 'bg_color': '#FFC7CE', 'num_format': '0.0%'})

        ws_summary = workbook.add_worksheet('Accretion-Dilution Analysis')
        
        # --- TITLE ---
        ws_summary.write(0, 0, f"M&A Analysis: {acquirer_ticker} Acquiring {target_ticker}", title_format)
        
        # --- DEAL ASSUMPTIONS ---
        row = 2
        ws_summary.write(row, 0, "Transaction Assumptions", header_format)
        
        row += 1
        ws_summary.write(row, 0, "Offer Premium")
        ws_summary.write(row, 1, assumptions['Offer_Premium'], percent_format)
        row += 1
        ws_summary.write(row, 0, "Offer Price Per Share")
        ws_summary.write(row, 1, assumptions['Offer_Price_Per_Share'], currency_format)
        row += 1
        ws_summary.write(row, 0, "Total Purchase Equity Value")
        ws_summary.write(row, 1, assumptions['Purchase_Equity_Value'], currency_format)
        
        row += 2
        ws_summary.write(row, 0, "Financing Mix", header_format)
        ws_summary.write(row, 1, "Amount", header_format)
        ws_summary.write(row, 2, "Weight %", header_format)
        
        row += 1
        ws_summary.write(row, 0, "Cash Used")
        ws_summary.write(row, 1, assumptions['Amount_Cash'], currency_format)
        ws_summary.write(row, 2, assumptions['Mix_Cash'], percent_format)
        row += 1
        ws_summary.write(row, 0, "New Debt Issued")
        ws_summary.write(row, 1, assumptions['Amount_Debt'], currency_format)
        ws_summary.write(row, 2, assumptions['Mix_Debt'], percent_format)
        row += 1
        ws_summary.write(row, 0, "New Stock Issued")
        ws_summary.write(row, 1, assumptions['Amount_Stock'], currency_format)
        ws_summary.write(row, 2, assumptions['Mix_Stock'], percent_format)
        
        row += 2
        ws_summary.write(row, 0, "Financing Rates & Synergies", header_format)
        row += 1
        ws_summary.write(row, 0, "Foregone Interest Rate on Cash")
        ws_summary.write(row, 1, assumptions['Foregone_Interest_Rate'], percent_format)
        row += 1
        ws_summary.write(row, 0, "Interest Rate on New Debt")
        ws_summary.write(row, 1, assumptions['New_Debt_Interest_Rate'], percent_format)
        row += 1
        ws_summary.write(row, 0, "Post-Tax Operating Synergies")
        ws_summary.write(row, 1, assumptions['Post_Tax_Synergies'], currency_format)
        
        # --- PRO FORMA EPS BUILD ---
        row = 2
        col_offset = 5
        ws_summary.write(row, col_offset, "Pro Forma EPS Build", title_format)
        row += 2
        
        ws_summary.write(row, col_offset, f"{acquirer_ticker} Standalone Net Income")
        ws_summary.write(row, col_offset + 1, results['Acquirer_Standalone_NI'], currency_format)
        row += 1
        ws_summary.write(row, col_offset, f"Plus: {target_ticker} Standalone Net Income")
        ws_summary.write(row, col_offset + 1, results['Target_Standalone_NI'], currency_format)
        row += 1
        ws_summary.write(row, col_offset, "Less: Post-Tax Foregone Interest on Cash")
        ws_summary.write(row, col_offset + 1, -abs(results['Post_Tax_Foregone_Interest']), currency_format)
        row += 1
        ws_summary.write(row, col_offset, "Less: Post-Tax Interest on New Debt")
        ws_summary.write(row, col_offset + 1, -abs(results['Post_Tax_New_Interest']), currency_format)
        row += 1
        ws_summary.write(row, col_offset, "Plus: Post-Tax Synergies")
        ws_summary.write(row, col_offset + 1, assumptions['Post_Tax_Synergies'], currency_format)
        
        row += 2
        ws_summary.write(row, col_offset, "Pro Forma Net Income", header_format)
        ws_summary.write(row, col_offset + 1, results['Pro_Forma_NI'], currency_format)
        
        row += 2
        ws_summary.write(row, col_offset, f"{acquirer_ticker} Standalone Shares")
        ws_summary.write(row, col_offset + 1, results['Pro_Forma_Shares'] - results['New_Shares_Issued'], number_format)
        row += 1
        ws_summary.write(row, col_offset, "Plus: New Shares Issued")
        ws_summary.write(row, col_offset + 1, results['New_Shares_Issued'], number_format)
        
        row += 2
        ws_summary.write(row, col_offset, "Pro Forma Shares Outstanding", header_format)
        ws_summary.write(row, col_offset + 1, results['Pro_Forma_Shares'], number_format)
        
        row += 3
        ws_summary.write(row, col_offset, f"{acquirer_ticker} Standalone EPS", header_format)
        ws_summary.write(row, col_offset + 1, results['Acquirer_Standalone_EPS'], currency_format)
        
        row += 1
        ws_summary.write(row, col_offset, "Pro Forma EPS", header_format)
        ws_summary.write(row, col_offset + 1, results['Pro_Forma_EPS'], currency_format)
        
        row += 2
        ws_summary.write(row, col_offset, "Accretion / (Dilution) Amount", header_format)
        ws_summary.write(row, col_offset + 1, results['Accretion_Dilution_Dollar'], currency_format)
        
        row += 1
        ws_summary.write(row, col_offset, "Accretion / (Dilution) %", header_format)
        
        # Apply conditional formatting color
        if results['Accretion_Dilution_Pct'] > 0:
            ws_summary.write(row, col_offset + 1, results['Accretion_Dilution_Pct'], accretive_format)
        else:
            ws_summary.write(row, col_offset + 1, results['Accretion_Dilution_Pct'], dilutive_format)
            
        row += 2
        ws_summary.write(row, col_offset, "Deal Result:")
        ws_summary.write(row, col_offset + 1, results['Result_Type'], header_format)

        # Formatting
        ws_summary.set_column('A:A', 35)
        ws_summary.set_column('B:C', 15)
        ws_summary.set_column('F:F', 40)
        ws_summary.set_column('G:G', 15)
        
    print(f"Successfully generated {filename}!")
