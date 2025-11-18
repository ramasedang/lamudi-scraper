#!/usr/bin/env python3
"""
Mortgage Calculator Script

This script calculates mortgage (KPR) payments for Indonesian properties.
"""

import sys
from pathlib import Path

# Add src to the Python path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from src.calculator import calculate_kpr

def main():
    # Example usage of the mortgage calculator
    price = 1400000000  # Property Price IDR 1,400,000,000
    down_payment_percent = None  # Not percentage-based
    down_payment_value = 0  # Assuming DP is filled with IDR 0
    fixed_interest = 5.99  # Fixed interest 5.99%
    fixed_period = 5  # Fixed period 5 years
    tenure_years = 20  # Tenure 20 years

    result = calculate_kpr(price, down_payment_percent, down_payment_value, fixed_interest, fixed_period, tenure_years)
    print(f"Total Loan: IDR {result['loan_amount']:,}")
    print(f"Monthly Installment: IDR {result['monthly_installment']:,.2f}")
    print(f"Total Payment During Fixed Period: IDR {result['total_fixed_payment']:,.2f}")

if __name__ == "__main__":
    main()