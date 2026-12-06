"""Shadow score only. Fixed illustrative thresholds, not calibrated."""
WEIGHTS={"sovereign":25,"credit":25,"funding":20,"leverage":15,"inflation":10,"observed_stress":5}
def shadow(data):
    def v(k):
        x=data.get(k,{})
        return x.get("value") if x.get("status")=="ok" else None
    def scale(x,a,b):
        return None if x is None else max(0,min(10,10*(x-a)/(b-a)))
    def avg(items):
        vals=[x for x in items if x is not None]
        return round(sum(vals)/len(vals),2) if len(vals)>=2 else None
    def spread(a,b):
        x,y=data.get(a,{}),data.get(b,{})
        return 100*(v(a)-v(b)) if v(a)!=None and v(b)!=None and x.get("date")==y.get("date") else None
    components={
      "sovereign":avg([scale(v("DGS10"),3,7),scale(v("DGS30"),3,7),scale(v("IRLTLT01JPM156N"),0,4)]),
      "credit":avg([scale(v("BAA10Y"),1,6),scale(v("AAA10Y"),0.5,4),scale(v("BAMLH0A0HYM2"),2,10)]),
      "funding":avg([scale(spread("SOFR","EFFR"),0,50),scale(v("WPC"),0,100000),scale(v("WREPO"),0,100000),scale(v("TEDRATE"),0.2,3)]),
      "leverage":avg([scale(v("VIXCLS"),12,50),scale(v("NFCILEVERAGE"),-0.5,2)]),
      "inflation":avg([scale(v("DCOILBRENTEU"),60,150),scale(v("T10YIE"),2,4)]),
      "observed_stress":avg([scale(v(k),-0.5,2) for k in ("STLFSI4","NFCI","ANFCI")])}
    covered=sum(WEIGHTS[k] for k,x in components.items() if x is not None)
    score=round(sum(WEIGHTS[k]*x for k,x in components.items() if x is not None)/100,1) if covered==100 else None
    return dict(version="shadow-0.2",score=score,components=components,weights=WEIGHTS,domain_weight_coverage=covered,official=False,limitations=["Illustrative thresholds; not calibrated to 6.3 baseline","Missing structural inputs within domains","No official grade or crisis declaration"])
