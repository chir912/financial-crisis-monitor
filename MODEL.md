# Financial Crisis Monitor v2.0
Baseline: 6.3/10 on 2026-11-18. The change from 9.2 was methodological, not market improvement.
Weights: sovereign markets 25%; credit 25%; Fed funding 20%; leverage 15%; geopolitics/inflation 10%; observed stress 5%.
Grades: 0–3.9 normal; 4–5.9 caution; 6–7.4 alert; 7.5–8.9 danger; 9–10 crisis (requires strong evidence of system dysfunction).
Use weighted average rounded to one decimal. No new official score until component scoring rules are validated. Missing values must not be imputed as zero. Separate observed stress from structural vulnerability.
V1 collection runs daily at 07:15 KST (22:15 UTC). Reports remain Wed/Sun 08:00 KST. GitHub scheduling can be delayed.
FRED_API_KEY must be stored in Actions secrets. Results are public if repository is public.
Current coverage metric covers only implemented FRED series, not all model requirements. CPI observations are index levels, not inflation rates; weekly Fed changes are not gross purchases. Further source adapters and historical calibration are pending.
