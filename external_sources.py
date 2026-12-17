import csv,io,json,datetime as dt,urllib.request,math
def get(url):
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"financial-crisis-monitor/1.0"}),timeout=30) as r:
        return r.read().decode("utf-8-sig")
HISTORY={}
CAPTURE_HISTORY=False
def series(rows,source,unit,limit=10):
    today=dt.date.today()
    valid={}
    for date,value in rows:
        try:
            d=dt.date.fromisoformat(date[:10]); v=float(value)
            if d<=today and math.isfinite(v): valid[d]=v
        except (ValueError,TypeError): continue
    if CAPTURE_HISTORY: HISTORY[source]={str(k):v for k,v in sorted(valid.items())}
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
    url=("https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/od/"
         "treasury_securities_auctions_v2?filter=security_type:eq:Note,original_security_term:eq:10-Year"
         "&sort=-comp_auction_close_date&page%5Bsize%5D=100")
    rows=json.loads(get(url))["data"]
    # Use the original tenor for reopenings; exclude inflation-linked notes.
    return series([(r.get("comp_auction_close_date",""),r.get("bid_to_cover_ratio"))
                   for r in rows if r.get("original_security_term")=="10-Year"
                   and (r.get("security_desc") or "").endswith(" Note")],
                  "Treasury Fiscal Data 10-year note auction","bid-to-cover ratio",45)
def treasury_direct():
    rows=json.loads(get("https://www.treasurydirect.gov/TA_WS/securities/auctioned?format=json&type=Note"))
    return series([((r.get("competitiveAuctionCloseDate") or r.get("auctionDate") or ""),r.get("bidToCoverRatio"))
                   for r in rows if r.get("originalSecurityTerm")=="10-Year"
                   and (r.get("securityDescription") or "").endswith(" Note")],
                  "TreasuryDirect 10-year note auction","bid-to-cover ratio",45)
def auction_best():
    candidates=[]
    for fn in (auctions,treasury_direct):
        try: candidates.append(fn())
        except Exception: continue
    if not candidates: raise ValueError("No valid auction observations")
    return max(candidates,key=lambda r:r["date"])
def jgb(tenor):
    base="https://www.mof.go.jp/english/policy/jgbs/reference/interest_rate/"
    observations=[]
    for path in ("historical/jgbcme_all.csv","jgbcme.csv"):
        try:
            with urllib.request.urlopen(base+path,timeout=30) as r:
                raw=r.read().decode("cp932",errors="replace")
            rows=list(csv.reader(io.StringIO(raw)))
            i=next(i for i,row in enumerate(rows) if row and row[0].strip()=="Date")
            col=[x.strip() for x in rows[i]].index(tenor)
            for row in rows[i+1:]:
                try:
                    d=dt.datetime.strptime(row[0].strip(),"%Y/%m/%d").date()
                    observations.append((str(d),row[col]))
                except (ValueError,IndexError): continue
        except Exception: continue
    return series(observations,"Ministry of Finance Japan JGB "+tenor,"percent",10)
def market_csv(symbol,source,unit):
    rows=csv.DictReader(io.StringIO(get("https://stooq.com/q/d/l/?s="+symbol+"&i=d")))
    return series([(r["Date"],r["Close"]) for r in rows],source,unit)
def yahoo(symbol,source,unit):
    from urllib.parse import quote
    if CAPTURE_HISTORY:
        allrows=[]
        for year in range(2000,dt.date.today().year+1):
            start=int(dt.datetime(year,1,1,tzinfo=dt.timezone.utc).timestamp()); end=int(dt.datetime(year+1,1,1,tzinfo=dt.timezone.utc).timestamp())
            try:
                p=json.loads(get("https://query1.finance.yahoo.com/v8/finance/chart/"+quote(symbol,safe="")+f"?period1={start}&period2={end}&interval=1d"))["chart"]["result"][0]
                allrows.extend((dt.datetime.fromtimestamp(t,dt.timezone.utc).date().isoformat(),v) for t,v in zip(p["timestamp"],p["indicators"]["quote"][0]["close"]))
            except Exception: continue
        if len(allrows)>500: return series(allrows,source,unit)
    payload=json.loads(get("https://query1.finance.yahoo.com/v8/finance/chart/"+quote(symbol,safe="")+("?range=max&interval=1d" if CAPTURE_HISTORY else "?range=1mo&interval=1d")))
    result=payload["chart"]["result"][0]
    rows=[(dt.datetime.fromtimestamp(t,dt.timezone.utc).date().isoformat(),v) for t,v in zip(result["timestamp"],result["indicators"]["quote"][0]["close"])]
    return series(rows,source,unit)
def gold():
    try: return market_csv("xauusd","Stooq XAUUSD spot quote","USD per troy ounce")
    except Exception: return yahoo("GC=F","Yahoo Finance COMEX gold futures proxy (not spot)","USD per troy ounce")
def move():
    try: return market_csv("^move","Stooq MOVE index candidate","index")
    except Exception: return yahoo("^MOVE","Yahoo Finance MOVE index","index")
def basis_proxy():
    from urllib.parse import urlencode
    q=urlencode({"$where":"cftc_contract_market_code='043602'","$order":"report_date_as_yyyy_mm_dd DESC","$limit":5000 if CAPTURE_HISTORY else 12})
    rows=json.loads(get("https://publicreporting.cftc.gov/resource/gpe5-46if.json?"+q))
    r=series([(x["report_date_as_yyyy_mm_dd"],float(x["lev_money_positions_short"])-float(x["lev_money_positions_long"])) for x in rows],"CFTC TFF 10-year Treasury futures leveraged funds","net short contracts",18)
    r.update(proxy=True,limitation="Net futures shorts are not identified basis trades")
    return r
def structural_proxies(data):
    groups={"PRIVATE_CREDIT":["DRTSCILM","DRTSCIS","DRALACBN","DRCCLACBS"],"MARKET_DEPTH":["SOFR","EFFR","WREPO","VIXCLS"]}
    return {k:{"status":"proxy_only","series":{i:data.get(i,{"status":"missing"}) for i in ids},"limitation":"Indirect stress context, not direct private credit defaults or Treasury order book depth"} for k,ids in groups.items()}
def gpr():
    import xlrd
    from urllib.parse import urljoin
    import re
    page="https://www.matteoiacoviello.com/gpr.htm"
    links=re.findall(r'href=["\']([^"\']*data_gpr_daily[_a-z]*[^"\']*\.xls)["\']',get(page),re.I)
    url=urljoin(page,links[0]) if links else "https://www.matteoiacoviello.com/gpr_files/data_gpr_daily_recent.xls"
    with urllib.request.urlopen(url,timeout=40) as r: raw=r.read()
    book=xlrd.open_workbook(file_contents=raw)
    sheet=book.sheet_by_index(0)
    for i in range(min(10,sheet.nrows)):
        headers=[str(x).strip().lower() for x in sheet.row_values(i)]
        if "gprd" in headers and ("date" in headers or "day" in headers): break
    else: raise ValueError("GPR schema not recognized")
    dc=headers.index("date" if "date" in headers else "day"); vc=headers.index("gprd")
    rows=[]
    for j in range(i+1,sheet.nrows):
        d=sheet.cell_value(j,dc)
        try:
            if isinstance(d,(float,int)): d=xlrd.xldate_as_datetime(d,book.datemode).date().isoformat()
            rows.append((str(d),sheet.cell_value(j,vc)))
        except (ValueError,TypeError): continue
    result=series(rows,"Caldara-Iacoviello daily GPR","index",14)
    result.update(source_url=url,download_date=dt.date.today().isoformat(),release_frequency="weekly",revisable=True)
    return result
def collect_external():
    out={}
    for key,fn in [("VIX9D",cboe),("OFR_FSI",ofr),("UST10Y_AUCTION_BTC",auction_best),("JGB30",lambda:jgb("30Y")),("JGB10_DAILY",lambda:jgb("10Y")),("GOLD",gold),("MOVE",move),("BASIS_PROXY",basis_proxy),("GPR",gpr)]:
        try: out[key]=fn()
        except Exception as e: out[key]={"status":"error","error":type(e).__name__,"http_status":getattr(e,"code",None),"source":key}
    return out
