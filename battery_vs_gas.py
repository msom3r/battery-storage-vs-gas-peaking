"""Battery storage vs gas peaking | Saudi grid, four-hour service.
Source: Battery Storage versus Gas Peaking Cost Thresholds for Saudi Grid
Planning (SASG 2026), equations 1-7 and Tables I-III.
Run: python battery_vs_gas.py
Export: python battery_vs_gas.py --csv scenarios.csv
Custom: python battery_vs_gas.py --events 365 --gas 30 --capex 3000 --linked

All costs in SAR. Scenario assumptions, not current market quotes.
One start per event. Equal charge/discharge power. No dispatch optimization,
outage modeling or proof of capacity adequacy. Negative parity values
mean no nonnegative break-even price for that input.
"""
import argparse
import csv
from itertools import product
from math import isfinite, isclose


def crf(rate, years):
    """Capital recovery factor using a real annual rate."""
    return rate / (1 - (1 + rate)**(-years)) if rate else 1 / years


def compare(events=180, gas=7.5, capex=6540, charge=75, linked=False,
            proportional=False, output=1, heat_factor=1, window=8,
            efficiency=.85, rate=.08, battery_life=20, gas_life=40,
            gas_capital_factor=1):
    """Costs per delivered kW-year. Gas in SAR/MMBtu, charging in SAR/MWh.
    capex is SAR/kW for a complete four-hour battery. Linked overrides charge.
    """
    if not all(map(isfinite, locals().values())) or not (
        1 <= events <= 365 and int(events) == events and 0 < efficiency <= 1
        and 0 < output <= 1 and 0 <= window <= 20
        and min(heat_factor, gas_capital_factor, battery_life, gas_life) > 0
        and min(gas, capex, rate, charge) >= 0):
        raise ValueError("Invalid scenario. Check annual events, prices, rates and durations.")
    energy = 4 * events / 1000  # delivered MWh per kW-year
    price = 6.266 * gas + 12.7875 if linked else charge
    annual_factor = crf(rate, battery_life) + (90 / 6540 if proportional else 0)
    fixed = 60 + (0 if proportional else 90)
    battery_fixed = capex * annual_factor + fixed
    battery = battery_fixed + energy * price / efficiency
    starts = events * 86625 / 419000
    turbine_fixed = (3135 * gas_capital_factor * crf(rate, gas_life)
                     + 25.7625 + starts) / output
    heat = 9.142 * heat_factor
    turbine = turbine_fixed + energy * (heat * gas + 4.65)
    delta = battery - turbine
    slope = energy * ((6.266 / efficiency if linked else 0) - heat)
    feasible = 4 / efficiency <= window
    cheaper = "tie" if abs(delta) < 1e-8 else ("battery" if delta < 0 else "gas")
    return dict(events=events, gas_sar_mmbtu=gas, battery_sar_kw=capex,
                linked=linked, charge_sar_mwh=price, proportional=proportional,
                output=output, heat_factor=heat_factor, battery_annual=battery,
                gas_annual=turbine, delta_sar_kw_year=delta,
                delta_pct=100 * delta / turbine, recharge_hours=4 / efficiency,
                screen=cheaper if feasible else "insufficient recharge time",
                parity_capex_sar_kw=(turbine-fixed-energy*price/efficiency)/annual_factor,
                parity_charge_sar_mwh=(turbine-battery_fixed)*efficiency/energy,
                parity_gas_sar_mmbtu=None if abs(slope)<1e-12 else gas-delta/slope)


def benchmarks():
    daily = dict(events=365, gas=30, capex=3000)
    return [compare(), compare(**daily), compare(**daily, linked=True),
            compare(**daily, linked=True, proportional=True),
            compare(**daily, linked=True, output=.85, heat_factor=1.05)]


def grid():
    for n, g, k in product((90, 180, 365), (7.5, 15, 22.5, 30), (3000, 4500, 6540)):
        for c in (0, 75, 150, None):
            yield compare(n, g, k, charge=c or 0, linked=c is None)


def verify():
    expected = [(879.6,378.6,1621), (584.4,771.3,4836), (800.4,771.3,2715),
                (751.7,771.3,3170), (800.4,855.6,3542)]
    for row, (b, g, k) in zip(benchmarks(), expected):
        assert isclose(row["battery_annual"], b, abs_tol=.051), row
        assert isclose(row["gas_annual"], g, abs_tol=.051), row
        assert isclose(row["parity_capex_sar_kw"], k, abs_tol=.51), row
    assert len(list(grid())) == 144
    assert compare(window=4)["screen"].startswith("insufficient")
    assert compare(window=5)["screen"] == "gas"
    for row in grid():
        p = row["parity_charge_sar_mwh"]
        if p >= 0:
            assert compare(row["events"], row["gas_sar_mmbtu"],
                           row["battery_sar_kw"], p)["screen"] == "tie"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    from inspect import signature
    for name, parameter in signature(compare).parameters.items():
        default = parameter.default
        parser.add_argument("--" + name.replace("_", "-"), default=default,
                            **({"action":"store_true"} if isinstance(default, bool)
                               else {"type":float}))
    parser.add_argument("--csv", help="Export 144 standard scenarios to a new CSV")
    args = vars(parser.parse_args())
    path = args.pop("csv")
    verify()
    print("Annual cost (SAR/kW-year)     Battery       Gas    Difference    Screen")
    for i, row in enumerate(benchmarks(), 1):
        print(f"R{i:<26}{row['battery_annual']:9.2f}{row['gas_annual']:10.2f}"
              f"{row['delta_pct']:+12.1f}%    {row['screen']}")
    print("\nSelected scenario")
    for key, value in compare(**args).items():
        print(key, round(value, 4) if isinstance(value, float) else value)
    if path:
        with open(path, "x", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(compare()))
            writer.writeheader()
            writer.writerows(grid())

