from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from calculations import calculate_kwh

print("Welcome to the Energy Audit Program!")
print("Daily energy consumption by appliance:\n")

csv_path = Path(__file__).resolve().parent / "data" / "appliances.csv"
data = pd.read_csv(csv_path)
print(data)

# Convert watts to kilowatts, then multiply by daily usage hours.
data["Daily_kWh_per_unit"] = data.apply(
    lambda appliance: calculate_kwh(
        appliance["Power_W"], appliance["Hours_per_day"]
    ),
    axis=1,
)
data["Daily_kWh_total"] = data.apply(
    lambda appliance: calculate_kwh(
        appliance["Power_W"],
        appliance["Hours_per_day"],
        quantity=appliance["Quantity"],
    ),
    axis=1,
)

print(
    data[
        ["Appliance", "Quantity", "Daily_kWh_per_unit", "Daily_kWh_total"]
    ].round(2).to_string(index=False)
)

total_daily_kwh = data["Daily_kWh_total"].sum()
print(f"\nHousehold total: {total_daily_kwh:.2f} kWh per day")
days_in_month = 30

data["Monthly_kWh_per_unit"] = data.apply(
    lambda appliance: calculate_kwh(
        appliance["Power_W"],
        appliance["Hours_per_day"],
        days=days_in_month,
    ),
    axis=1,
)
data["monthly_total_kWh"] = data.apply(
    lambda appliance: calculate_kwh(
        appliance["Power_W"],
        appliance["Hours_per_day"],
        quantity=appliance["Quantity"],
        days=days_in_month,
    ),
    axis=1,
)

print("\nMonthly energy consumption per appliance:")
print(
    data[
        ["Appliance", "Quantity", "Monthly_kWh_per_unit", "monthly_total_kWh"]
    ].round(2).to_string(index=False)
)

monthly_total_kwh = data["monthly_total_kWh"].sum()
print(f"\nHousehold total: {monthly_total_kwh:.2f} kWh per 30-day month")

# Electricity billing using the tariff assumptions below.
# Kenya Power's official customer-support page provides bill queries and
# bill simulation; verify current rates and adjustments there before relying
# on the estimated KSh savings: https://www.kplc.co.ke/customer-support

if monthly_total_kwh <= 30:
    base_rate = 12.14
    tariff_category = "DC1 Lifeline"

elif monthly_total_kwh <= 100:
    base_rate = 16.50
    tariff_category = "DC2 Ordinary"

else:
    base_rate = 18.57
    tariff_category = "DC3 Ordinary"

# December 2026 adjustments
fuel_charge = 3.51
forex_adjustment = 0.8871
inflation_adjustment = 0.48

# Other charges
epra_levy = 0.03
rep_levy_rate = 0.05
vat_rate = 0.16

energy_charge = monthly_total_kwh * base_rate
fuel_cost = monthly_total_kwh * fuel_charge
forex_cost = monthly_total_kwh * forex_adjustment
inflation_cost = monthly_total_kwh * inflation_adjustment
epra_cost = monthly_total_kwh * epra_levy

rep_cost = energy_charge * rep_levy_rate

vat = (energy_charge + fuel_cost + forex_cost) * vat_rate

monthly_bill = (
    energy_charge +
    fuel_cost +
    forex_cost +
    inflation_cost +
    epra_cost +
    rep_cost +
    vat
)

print("\nELECTRICITY BILL ESTIMATE")
print("Tariff category:", tariff_category)
print("Monthly consumption:", monthly_total_kwh, "kWh")
print("Estimated monthly bill: KSh", round(monthly_bill, 2))

print("\nTOP 5 MONTHLY ENERGY-CONSUMING APPLIANCES")
monthly_consumption = data.sort_values(
    "monthly_total_kWh", ascending=False
)
top_5_consumption = monthly_consumption.head(5)
for rank, (_, appliance) in enumerate(top_5_consumption.iterrows(), start=1):
    print(
        f"{rank}. {appliance['Appliance']}: "
        f"{appliance['monthly_total_kWh']:.2f} kWh/month"
    )

# Example replacement rating; use the wattage printed on the LED product label.
led_replacement_w = 9.0
bulbs = data[data["Appliance"].astype(str).str.contains(
    "bulb", case=False, na=False
)]
if bulbs.empty:
    print("\nLED savings estimate unavailable: no bulb entry was found.")
else:
    current_bulb_watts = ", ".join(
        f"{wattage:g}" for wattage in sorted(bulbs["Power_W"].unique())
    )
    current_bulb_kwh = (
        bulbs["Power_W"] * bulbs["Hours_per_day"] *
        bulbs["Quantity"] * days_in_month / 1000
    ).sum()
    led_bulb_kwh = (
        led_replacement_w * bulbs["Hours_per_day"] *
        bulbs["Quantity"] * days_in_month / 1000
    ).sum()
    monthly_kwh_savings = current_bulb_kwh - led_bulb_kwh
    average_cost_per_kwh = (
        monthly_bill / monthly_total_kwh if monthly_total_kwh else 0
    )
    monthly_cost_savings = monthly_kwh_savings * average_cost_per_kwh

    print(
        f"\nLED comparison ({current_bulb_watts} W current bulbs vs "
        f"{led_replacement_w:g} W LED example):"
    )
    if monthly_kwh_savings > 0:
        print(f"Potential energy savings: {monthly_kwh_savings:.2f} kWh/month")
        print(
            "Estimated bill savings: "
            f"KSh {monthly_cost_savings:.2f} per month"
        )
    elif monthly_kwh_savings < 0:
        print(
            "The replacement would use "
            f"{abs(monthly_kwh_savings):.2f} more kWh/month."
        )
        print(
            "Estimated bill increase: "
            f"KSh {abs(monthly_cost_savings):.2f} per month"
        )
    else:
        print("The replacement wattage gives no monthly energy savings.")
    print(
        "The KSh estimate uses this script's tariff model and average bill "
        "cost per kWh. Check current charges with Kenya Power: "
        "https://www.kplc.co.ke/customer-support"
    )

print("\nMonthly electricity consumption by appliance")
bar_positions = np.arange(len(monthly_consumption))
fig1, ax1 = plt.subplots(num=1, figsize=(10, 6))
ax1.bar(
    bar_positions,
    monthly_consumption["monthly_total_kWh"],
    color="steelblue",
)
ax1.bar_label(
    ax1.containers[0],
    labels=[
        f"{value:.1f}"
        for value in monthly_consumption["monthly_total_kWh"]
    ],
    padding=3,
)
ax1.set_xticks(bar_positions)
ax1.set_xticklabels(monthly_consumption["Appliance"], rotation=30, ha="right")
ax1.set_ylabel("Monthly energy consumption (kWh)")
ax1.set_title("Figure 1: Monthly Energy Consumption by Appliance")
ax1.grid(axis="y", linestyle="--", alpha=0.4)
fig1.text(
    0.02,
    0.02,
    'Chart code:\nbar_positions = np.arange(len(monthly_consumption))\n'
    'ax.bar(bar_positions, monthly_consumption["monthly_total_kWh"])',
    fontsize=8,
    family="monospace",
    va="bottom",
)
fig1.subplots_adjust(bottom=0.30)

positive_consumption = data[data["monthly_total_kWh"] > 0]
fig2, ax2 = plt.subplots(num=2, figsize=(9, 7))
ax2.pie(
    positive_consumption["monthly_total_kWh"],
    labels=positive_consumption["Appliance"],
    autopct="%1.1f%%",
    startangle=90,
)
ax2.set_title("Figure 2: Monthly Energy Consumption Distribution")
ax2.axis("equal")
fig2.text(
    0.02,
    0.02,
    'Chart code:\npositive = data[data["monthly_total_kWh"] > 0]\n'
    'ax.pie(positive["monthly_total_kWh"], labels=positive["Appliance"],\n'
    '       autopct="%1.1f%%", startangle=90)',
    fontsize=8,
    family="monospace",
    va="bottom",
)
fig2.subplots_adjust(bottom=0.18)

charts_dir = Path(__file__).resolve().parent / "output" / "graphs"
charts_dir.mkdir(parents=True, exist_ok=True)
fig1.savefig(
    charts_dir / "figure_1_monthly_energy_by_appliance.png",
    dpi=300,
    bbox_inches="tight",
)
fig2.savefig(
    charts_dir / "figure_2_energy_distribution.png",
    dpi=300,
    bbox_inches="tight",
)
print(f"\nSaved chart images to: {charts_dir}")

plt.show()


