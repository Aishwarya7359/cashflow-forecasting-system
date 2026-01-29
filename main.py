"""
Automated Cash Flow Forecasting & Risk Monitoring System

Purpose:
- Analyze historical cash flows
- Estimate burn rate and cash runway
- Detect early financial risk signals
- Generate short-term cash forecasts

Note:
Sample data is used in main() for demonstration.
"""




import os
import json
import pandas as pd

# =========================
# PATHS
# =========================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DATA_DIR = os.path.join(BASE_DIR, "data")  # will add later
CONFIG_DIR = os.path.join(BASE_DIR, "config")

FIXED_COSTS_FILE = os.path.join(CONFIG_DIR, "fixed_costs.json")
FORECAST_RULES_FILE = os.path.join(CONFIG_DIR, "forecast_rules.json")

# =========================
# LOADERS
# =========================
def load_json(path):
    with open(path, "r") as f:
        return json.load(f)

def load_bank_data(df):
    df["date"] = pd.to_datetime(df["date"])
    df["amount"] = pd.to_numeric(df["amount"])
    df["month"] = df["date"].dt.to_period("M").astype(str)
    return df

# =========================
# MONTHLY CASHFLOW ENGINE
# =========================
def compute_monthly_cashflow(df):
    inflow = (
        df[df["amount"] > 0]
        .groupby("month")["amount"]
        .sum()
    )

    outflow = (
        df[df["amount"] < 0]
        .assign(amount=lambda x: x["amount"].abs())
        .groupby("month")["amount"]
        .sum()
    )

    monthly = pd.concat([inflow, outflow], axis=1)
    monthly.columns = ["inflow", "outflow"]
    monthly = monthly.fillna(0)
    monthly["net_cash"] = monthly["inflow"] - monthly["outflow"]

    return monthly.reset_index()

# =========================
# BURN RATE & RUNWAY
# =========================
def calculate_burn_rate(monthly_df, window=3):
    """
    Average monthly outflow over the last N months
    """
    recent = monthly_df.tail(window)
    return recent["outflow"].mean()


def calculate_cash_runway(current_cash, burn_rate):
    """
    How many months the business can survive at current burn rate
    """
    if burn_rate <= 0:
        return float("inf")
    return current_cash / burn_rate

# =========================
# RISK SIGNALS
# =========================
def detect_expense_growth_risk(monthly_df):
    if len(monthly_df) < 2:
        return False

    last = monthly_df.iloc[-1]
    prev = monthly_df.iloc[-2]

    if prev["outflow"] == 0:
        return False

    expense_growth = last["outflow"] / prev["outflow"]
    income_growth = (
        last["inflow"] / prev["inflow"] if prev["inflow"] > 0 else 0
    )

    return expense_growth > income_growth


def detect_burn_acceleration(monthly_df, threshold=1.25):
    avg_burn = monthly_df["outflow"].mean()
    last_burn = monthly_df.iloc[-1]["outflow"]

    return last_burn > threshold * avg_burn


def detect_volatility_risk(monthly_df, threshold=0.30):
    mean_cash = monthly_df["net_cash"].mean()
    std_cash = monthly_df["net_cash"].std()

    if mean_cash == 0:
        return False

    volatility = abs(std_cash / mean_cash)
    return volatility > threshold

# =========================
# CASH FLOW FORECAST
# =========================
def forecast_cashflow(monthly_df, current_cash, months=3):
    avg_net_cash = monthly_df["net_cash"].mean()

    forecast = []
    cash = current_cash

    for i in range(1, months + 1):
        cash += avg_net_cash
        forecast.append({
            "month_ahead": i,
            "forecasted_cash": round(cash, 2)
        })

    return pd.DataFrame(forecast)


# =========================
# MAIN (TEMP TEST)
# =========================
def main():
    # NOTE: Sample data used for demo.
    # Replace with real bank transaction data in production.

    # Sample bank transaction data (temporary)
    data = {
        "date": [
            "2025-01-05", "2025-01-10", "2025-01-20",
            "2025-02-03", "2025-02-12", "2025-02-25",
            "2025-03-05", "2025-03-15", "2025-03-28"
        ],
        "amount": [
            200000, -30000, -120000,
            220000, -40000, -140000,
            210000, -50000, -130000
        ]
    }

    df = pd.DataFrame(data)
    df = load_bank_data(df)

    monthly = compute_monthly_cashflow(df)

    print("\n📊 Monthly Cashflow Summary:")
    print(monthly)

    # Assume current cash balance
    current_cash = 300000

    burn_rate = calculate_burn_rate(monthly)
    runway = calculate_cash_runway(current_cash, burn_rate)

    print("\n🔥 Burn Rate Analysis:")
    print(f"Average monthly burn rate: ₹{burn_rate:,.0f}")
    print(f"Estimated cash runway: {runway:.2f} months")
    print("\n⚠️ Risk Signals:")

    if detect_expense_growth_risk(monthly):
        print("- Expenses are growing faster than income.")
    else:
        print("- Expense growth is under control.")

    if detect_burn_acceleration(monthly):
        print("- Burn rate is accelerating.")
    else:
        print("- Burn rate is stable.")

    if detect_volatility_risk(monthly):
        print("- Cashflow volatility is high.")
    else:
        print("- Cashflow volatility is within acceptable range.")

    forecast_df = forecast_cashflow(monthly, current_cash)

    print("\n📈 3-Month Cash Flow Forecast:")
    print(forecast_df)


if __name__ == "__main__":
    main()
