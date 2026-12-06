import csv,io,json,datetime as dt,urllib.request,math
def get(url):
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"financial-crisis-monitor/1.0"}),timeout=30) as r:
        return r.read().decode("utf-8-sig")
def series(rows,source,unit,limit=10):
    today=dt.date.today()
    valid={}
    for date,value in rows:
        try:
            d=dt.date.fromisoformat(date[:10]); v=float(value)
            if d<=today and math.isfinite(v): valid[d]=v
        except (ValueError,TypeError): continue
    d,p=sorted(valid,reverse=True)[:2]
    age=(today-d).days
    return dict(status="ok" if age<=limit else "stale",date=str(d),value=valid[d],previous_date=str(p),previous_value=valid[p],change=valid[d]-valid[p],age_days=age,source=source,unit=unit)
def cboe():
    rows=csv.DictReader(io.StringIO(get("https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX9D_History.csv")))
    return series([(dt.datetime.strptime(r["DATE"],"%m/%d/%Y").date().isoformat(),r["CLOSE"]) for r in rows],"Cboe VIX9D","index")
def ofr():
    rows=csv.DictReader(io.StringIO(get("https://www.financialresearch.gov/financial-stress-index/data/fsi.csv")))
    keys={k.strip().lower():k for k in rows.fieldnames}
    date=keys["date"]
    value=next(keys[k] for k in ("ofr fsi","fsi","ofr financial stress index") if k in keys)
    return series([(r[date],r[value]) for r in rows],"OFR FSI","index")
def auctions():
    rows=json.loads(get("https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/od/auctions_query?filter=security_type:eq:Note,security_term:eq:10-Year&sort=-auction_date&page%5Bsize%5D=100"))
    rows=rows["data"]
    # Preserve the published term and exclude future auctions.
    rows=[r for r in rows if r.get("auction_date","")[:10]<=dt.date.today().isoformat()]
    return series([(r["auction_date"],r.get("bid_to_cover_ratio")) for r in rows],"Treasury Fiscal Data 10-year note auction","bid-to-cover ratio",45)
def treasury_direct():
    rows=json.loads(get("https://www.treasurydirect.gov/TA_WS/securities/auctioned?format=json&type=Note"))
    return series([(r.get("auctionDate",""),r.get("bidToCoverRatio")) for r in rows if r.get("securityTerm")=="10-Year"],"TreasuryDirect 10-year note auction","bid-to-cover ratio",45)
def auction_best():
    candidates=[]
    for fn in (auctions,treasury_direct):
        try: candidates.append(fn())
        except Exception: continue
    if not candidates: raise ValueError("No valid auction observations")
    return max(candidates,key=lambda r:r["date"])
def collect_external():
    out={}
    for key,fn in [("VIX9D",cboe),("OFR_FSI",ofr),("UST10Y_AUCTION_BTC",auction_best)]:
        try: out[key]=fn()
        except Exception as e: out[key]={"status":"error","error":type(e).__name__,"source":key}
    return out
