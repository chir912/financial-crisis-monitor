"""Experimental severity policy; no official score or notification side effects."""
def classify(report):
    old={x["series"] for x in report["analytics"]["alerts"]}
    new=set(report["diagnostics"]["signals"])
    groups={
      "funding":new & {"sofr_effr_bp","sofr_iorb_bp","WPC_weekly_increase","WREPO_weekly_increase"},
      "market":new & {"vix_term_spread","DEXJPUS_daily_drop","SP500_daily_drop","NASDAQCOM_daily_drop"},
      "system_stress":old & {"STLFSI4","NFCI","VIXCLS","BAMLH0A0HYM2"}}
    active=[k for k,v in groups.items() if v]
    quality=report.get("coverage",0)
    level="insufficient_data" if quality<0.8 else "no_observed_trigger"
    if old or new: level="review"
    if len(active)>=2: level="priority_review"
    return dict(version="experimental-0.2",level=level,active_groups=active,legacy_signals=sorted(old),diagnostic_signals=sorted(new),coverage=quality,limitations=["Not historically validated","No automatic crisis declaration","No notification delivery"])
