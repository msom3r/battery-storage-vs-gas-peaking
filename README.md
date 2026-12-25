# Battery storage vs. gas peaking

**Saudi grid planning · Four-hour peak service · 144 scenarios · Python standard library**

When does a battery cost less than a gas turbine to cover the same four-hour peak? This model compares annual costs per delivered kW and finds the battery capital cost, charging price and gas price at which the two options break even.

[![Open the battery storage vs. gas peaking dashboard. In the R2 daily peak scenario, storage costs 24.2% less.](https://raw.githubusercontent.com/msom3r/msom3r/main/peak-preview.svg)](https://msom3r.github.io/battery-storage-vs-gas-peaking/)

[**Open interactive dashboard ↗**](https://msom3r.github.io/battery-storage-vs-gas-peaking/) · [Python model](battery_vs_gas.py) · [Scenario results](battery_scenarios.csv) · [Run the model](#quick-start)

## Why charging price matters

At 365 events per year, a gas price of 30 SAR/MMBtu and battery capital cost of 3,000 SAR/kW, the break-even charging price is **183.84 SAR/MWh**. Charging at 75 SAR/MWh makes storage 24.2% cheaper. Linking the charging price to gas raises it to 200.77 SAR/MWh and makes storage 3.8% more expensive.

| Case | Assumption | Battery | Gas turbine | Cost difference |
| :--- | :--- | ---: | ---: | ---: |
| R1 | Reference case | 879.64 | 378.59 | +132.3% |
| R2 | Daily peak, fixed charging price | 584.38 | 771.33 | −24.2% |
| R3 | R2 with gas-linked charging | 800.40 | 771.33 | +3.8% |
| R4 | R3 with proportional battery augmentation | 751.69 | 771.33 | −2.5% |
| R5 | R3 with 85% turbine output and 5% higher heat rate | 800.40 | 855.61 | −6.5% |

Costs are in SAR/kW-year. Difference = (battery cost − gas cost) / gas cost. Negative values favor storage. Percentages use unrounded costs.

## Quick start

Run these commands from the repository directory with Python 3. No packages or API keys are required.

~~~bash
# Check the five benchmarks and display the reference case
python battery_vs_gas.py

# Compare fixed and gas-linked charging (R2 and R3)
python battery_vs_gas.py --events 365 --gas 30 --capex 3000 --charge 75
python battery_vs_gas.py --events 365 --gas 30 --capex 3000 --linked

# Recreate the standard grid in a new file and list all inputs
python battery_vs_gas.py --csv reproduced.csv
python battery_vs_gas.py --help
~~~

The script checks the published benchmark costs and capital thresholds, the recharge screen, the scenario count and feasible nonnegative charging-price parity points. Use a fresh output filename on each export. Custom arguments change the selected case only.

## Reading the CSV

The grid combines 90, 180 or 365 annual events with four gas prices (7.5, 15, 22.5, 30 SAR/MMBtu) and three installed battery costs (3,000, 4,500, 6,540 SAR/kW). Each combination has three fixed charging prices (0, 75, 150 SAR/MWh) and one gas-linked price. That gives **108 fixed-price and 36 linked-price cases**. R4 and R5 are separate stress tests in the script.

- **screen** identifies the cheaper option or flags an insufficient recharge window.
- **delta_pct** measures the battery premium or savings relative to gas.
- **parity_** columns give break-even values with units in each header. A negative threshold means no nonnegative price yields parity. A blank gas threshold means there is no unique crossing.

## Method and assumptions

Both options deliver four hours at rated output per event. The model annualizes capital using an 8% real discount rate and asset lives of 20 years for storage and 40 years for gas.

| Component | Reference assumption |
| :--- | :--- |
| Service | 180 events/year, one turbine start per event |
| Battery | 6,540 SAR/kW installed, 85% round-trip efficiency |
| Battery maintenance and augmentation | 60 + 90 SAR/kW-year |
| Gas turbine | 3,135 SAR/kW installed, 9.142 MMBtu/MWh heat rate |
| Fuel and charging | 7.5 SAR/MMBtu gas, 75 SAR/MWh electricity |

Battery cost includes annualized capital, maintenance, augmentation and charging losses. Gas cost includes annualized capital, fixed and variable maintenance, starts and fuel. Linked charging uses the marginal cost of an existing combined-cycle plant, calculated as 6.266 times the gas price plus 12.7875 SAR/MWh.

At equal charging and discharge power, recharging takes 4 / 0.85 = **4.71 hours**. A four-hour window fails this check. A five-hour window passes, but available charging energy still needs verification.

**Scope.** These are deterministic planning scenarios, not market forecasts. The model does not simulate chronological dispatch, grid constraints, outages or equivalent reliability. A cost advantage alone cannot establish that a battery can replace a turbine.

## Research basis

Omar M. Alsalamh · *Battery Storage versus Gas Peaking Cost Thresholds for Saudi Grid Planning* · SASG 2026. The implementation follows equations 1–7 and checks the five cases in Tables II–III.
