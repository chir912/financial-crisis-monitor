"""Experimental indicators only; never publish as official v2.0 score."""
def evaluate(data):
    def val(k,field="value"):
        x=data.get(k,{})
        return x.get(field) if x.get("status")=="ok" else None
    def scale(v,lo,hi):
        return None if v is None else round(max(0,min(10,10*(v-lo)/(hi-lo))),2)
    def mean(xs):
        ys=[x for x in xs if x is not None]
        return round(sum(ys)/len(ys),2) if len(ys)>=2 else None
    s=val("SOFR"); i=val("IORB")
    spread=None if s is None or i is None else 100*(s-i)
    scores={
      "sovereign":mean([scale(val("DGS10"),3,7),scale(val("DGS30"),3,7)]),
      "credit":mean([scale(val("BAMLH0A0HYM2"),2,10),scale(val("BAMLH0A3HYC"),5,25),scale(val("BAMLC0A0CM"),0.5,4)]),
      "funding":mean([scale(spread,0,50),scale(val("WPC"),0,100000),scale(val("WREPO"),0,100000)]),
      "leverage":None,
      "inflation":mean([scale(val("DCOILBRENTEU"),60,150),scale(val("CPIAUCSL","yoy_pct"),2,8),scale(val("T10YIE"),2,4)]),
      "observed_stress":mean([scale(val(k),-0.5,2) for k in ("STLFSI4","NFCI","ANFCI")])}
    alerts=[]
    for k,t in [("VIXCLS",40),("BAMLH0A0HYM2",6),("STLFSI4",1),("NFCI",0.5),("WREPO",50000)]:
        v=val(k)
        if v is not None and v>=t: alerts.append(dict(series=k,value=v,threshold=t))
    return dict(version="experimental-0.1",component_proxies=scores,official_score=None,alerts=alerts,sofr_iorb_bp=spread,stress_values={k:val(k) for k in ("STLFSI4","NFCI","ANFCI","VIXCLS")},limitations=["Thresholds uncalibrated","SOFR and IORB may have different observation dates","No complete six-domain score","Alerts are review triggers, not crisis declarations"])
