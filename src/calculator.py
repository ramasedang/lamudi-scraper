def calculate_kpr(price, down_payment_percent, down_payment_value, fixed_interest, fixed_period, tenure_years):
    """
    Calculate mortgage (KPR) payments for Indonesian property.
    
    Args:
        price: Total property price in IDR
        down_payment_percent: Down payment percentage (if applicable)
        down_payment_value: Down payment value in IDR (if percentage is not used)
        fixed_interest: Annual fixed interest rate percentage
        fixed_period: Fixed interest period in years
        tenure_years: Total loan tenure in years
    
    Returns:
        Dictionary with loan details
    """
    # Calculate down payment in IDR if based on percentage
    if down_payment_percent:
        down_payment_value = (down_payment_percent / 100) * price

    # Calculate remaining loan amount after down payment
    loan_amount = price - down_payment_value

    # Calculate fixed annual interest rate
    fixed_interest_rate = fixed_interest / 100

    # Calculate monthly installment based on fixed interest for fixed_period
    monthly_interest_rate = fixed_interest_rate / 12
    months = tenure_years * 12
    fixed_period_months = fixed_period * 12

    # Annuity formula for monthly installment calculation
    monthly_installment = loan_amount * (monthly_interest_rate * (1 + monthly_interest_rate) ** fixed_period_months) / ((1 + monthly_interest_rate) ** fixed_period_months - 1)

    # Simulate installment payments for fixed period
    total_fixed_payment = monthly_installment * fixed_period_months

    return {
        "loan_amount": loan_amount,
        "monthly_installment": monthly_installment,
        "total_fixed_payment": total_fixed_payment
    }

def main():
    # Example usage of the function
    price = 1400000000  # Property Price IDR 1,400,000,000
    down_payment_percent = None  # Not percentage-based
    down_payment_value = 0  # Assuming DP is filled with IDR 0
    fixed_interest = 5.99  # Fixed interest 5.99%
    fixed_period = 5  # Fixed period 5 years
    tenure_years = 20  # Tenure 20 years

    result = calculate_kpr(price, down_payment_percent, down_payment_value, fixed_interest, fixed_period, tenure_years)
    print(f"Total Loan: IDR {result['loan_amount']}")
    print(f"Monthly Installment: IDR {result['monthly_installment']:.2f}")
    print(f"Total Payment During Fixed Period: IDR {result['total_fixed_payment']:.2f}")

if __name__ == "__main__":
    main()
