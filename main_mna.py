import argparse
from data_fetcher import fetch_financial_data
from valuation_engine import calculate_historical_metrics
from mna_assumptions import generate_mna_assumptions
from mna_engine import run_mna_pro_forma
from mna_exporter import export_mna_to_excel

def main():
    parser = argparse.ArgumentParser(description="Automated M&A Accretion/Dilution Model")
    parser.add_argument("acquirer", type=str, help="Ticker symbol of the Acquirer (e.g., MSFT)")
    parser.add_argument("target", type=str, help="Ticker symbol of the Target (e.g., ADBE)")
    args = parser.parse_args()
    
    acquirer = args.acquirer.upper()
    target = args.target.upper()
    
    try:
        # Step 1: Fetch Data for Both Companies
        print(f"\n[1/4] Fetching Data for Acquirer: {acquirer}...")
        acq_raw_data = fetch_financial_data(acquirer)
        acq_historicals = calculate_historical_metrics(acq_raw_data)
        
        print(f"\n[1/4] Fetching Data for Target: {target}...")
        tgt_raw_data = fetch_financial_data(target)
        tgt_historicals = calculate_historical_metrics(tgt_raw_data)
        
        # Step 2: Build the Transaction Architecture
        print(f"\n[2/4] Structuring the M&A Deal...")
        assumptions = generate_mna_assumptions(acq_raw_data, tgt_raw_data, acq_historicals, tgt_historicals)
        
        # Step 3: Run the Pro Forma Engine
        print(f"\n[3/4] Running Pro Forma EPS Analysis...")
        results = run_mna_pro_forma(acq_raw_data, tgt_raw_data, acq_historicals, tgt_historicals, assumptions)
        
        # Step 4: Export to Excel
        print(f"\n[4/4] Writing M&A model to Excel...")
        export_mna_to_excel(acquirer, target, assumptions, results)
        
        print("\n===============================")
        print("     M&A TRANSACTION SUMMARY")
        print("===============================")
        print(f"Acquirer:            {acquirer}")
        print(f"Target:              {target}")
        print(f"Purchase Equity:     ${assumptions['Purchase_Equity_Value']:,.0f}")
        print("-------------------------------")
        print(f"Standalone EPS:      ${results['Acquirer_Standalone_EPS']:.2f}")
        print(f"Pro Forma EPS:       ${results['Pro_Forma_EPS']:.2f}")
        print(f"Deal Result:         {results['Result_Type']} by {abs(results['Accretion_Dilution_Pct']):.1%}")
        print("===============================\n")

    except Exception as e:
        print(f"\n[ERROR] An error occurred while modeling M&A for {acquirer}/{target}: {e}")

if __name__ == "__main__":
    main()
