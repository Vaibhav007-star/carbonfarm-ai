# Voluntary Carbon Market & INR Payout Benchmarks (2025–2026)

## 1. Price Benchmarks by Credit Quality
- **Standard Agricultural SOC Credits (VM0042):** USD $14.00 – $22.00 per tCO2e (median benchmark: **$18.00 / tCO2e**).
- **High-Integrity Co-Benefit Credits (SOC + Agroforestry / Biochar):** USD $22.00 – $32.00 per tCO2e.
- **Domestic Indian Green Credit / Bilateral Offtake:** INR ₹1,100 – ₹1,800 per tCO2e equivalent.

## 2. Deductions & Net Farmer Payout Formula
To compute realistic **Net Payout in INR** for an Indian smallholder farmer:
1. **Gross Credits (tCO2e):** `Annual_Sequestration_tCO2e_per_ha * Area_ha * Horizon_Years`
2. **Buffer Pool Deduction (15%–20%):**
   - Standard VM0042 buffer: **15%** (increases to **20%** if high drought/water-stress risk is detected via NDWI < 0.05).
3. **MRV & Aggregator / FPO Fee:** **12%** of post-buffer credits to cover soil lab sampling, Sentinel-2 MRV, and VVB audit costs.
4. **Net Issuable Credits:** `Gross_Credits * (1 - Buffer_Pct) * (1 - MRV_Fee_Pct)`
5. **Net Farmer Revenue (INR):** `Net_Issuable_Credits * Price_USD_per_tCO2e * USD_to_INR` (default exchange rate: **₹84.50 / USD**).

## 3. Example Calculation
For a 2.5 ha farm sequestering 2.4 tCO2e/ha/yr over 5 years:
- Gross = 30.0 tCO2e
- After 15% buffer = 25.5 tCO2e
- After 12% MRV/FPO fee = 22.44 net tCO2e
- At $18/tCO2e and ₹84.5/USD = **₹34,131 net over 5 years** (~₹6,826/year).
