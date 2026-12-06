# Financial Crisis Monitor v2.0
Baseline: 6.3/10 on 2026-11-18. The change from 9.2 was methodological, not market improvement.
Weights: sovereign markets 25%; credit 25%; Fed funding 20%; leverage 15%; geopolitics/inflation 10%; observed stress 5%.
Grades: 0–3.9 normal; 4–5.9 caution; 6–7.4 alert; 7.5–8.9 danger; 9–10 crisis (requires strong evidence of system dysfunction).
Use weighted average rounded to one decimal. No new official score until component scoring rules are validated. Missing values must not be imputed as zero. Separate observed stress from structural vulnerability.
V1 collection runs daily at 07:15 KST (22:15 UTC). Reports remain Wed/Sun 08:00 KST. GitHub scheduling can be delayed.
FRED_API_KEY must be stored in Actions secrets. Results are public if repository is public.
Current coverage metric covers only implemented FRED series, not all model requirements. CPI observations are index levels, not inflation rates; weekly Fed changes are not gross purchases. Further source adapters and historical calibration are pending.

Shadow v0.1 failed retrospective discrimination: comparison mean 1.88 (694/1722), event mean 1.51 (87/347), no complete development scores. Do not promote. Shadow candidate v0.2 is isolated and unvalidated. Grouped alert frequency is descriptive, not predictive validation.

Shadow v0.2 retrospective run 2026-12-06: 5200/5200 scores; development comparison 1.92 vs event 5.19; later comparison 1.49 vs event 1.65. Paired later samples still inverted (1.83 vs 1.43). Do not promote. Rolling percentile 2026 high frequency 202/242 is not a crisis probability. Daily report payload is experimental; notification disabled.

## v2.1 monitoring preview
Preserve v2.0 weights and baseline. Track matched fresh observations at 7/14/30/90 days, domain breadth and structural/acute indicator breadth. Native-unit thresholds are provisional. No official score or synthetic history. Daily collection writes v21_monitor.json and v21_history.json. Existing report automation remains unchanged until verification.
