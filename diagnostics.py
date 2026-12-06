"""Independent review signals; no changes to official score."""
def diagnostics(data):
    def get(k):
        x=data.get(k,{})
        return x if x.get("status")=="ok" else {}
    def spread(a,b):
        x,y=get(a),get(b)
        if not x or not y or x["date"]!=y["date"]: return None
        return round(100*(x["value"]-y["value"]),2)
    out={"sofr_effr_bp":spread("SOFR","EFFR"),"sofr_iorb_bp":spread("SOFR","IORB"),"vix_term_spread":None,"signals":[]}
    v,t=get("VIXCLS"),get("VXVCLS")
    if v and t and v["date"]==t["date"]: out["vix_term_spread"]=v["value"]-t["value"]
    for k,threshold in [("sofr_effr_bp",25),("sofr_iorb_bp",25),("vix_term_spread",3)]:
        if out[k] is not None and out[k]>=threshold: out["signals"].append(k)
    for k,threshold in [("DEXJPUS",-2),("SP500",-3),("NASDAQCOM",-4)]:
        x=get(k)
        if x and x["previous_value"] and 100*x["change"]/x["previous_value"]<=threshold: out["signals"].append(k+"_daily_drop")
    for k,threshold in [("WPC",10000),("WREPO",25000)]:
        x=get(k)
        if x and x["change"]>=threshold: out["signals"].append(k+"_weekly_increase")
    return out
