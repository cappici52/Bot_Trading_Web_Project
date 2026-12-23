from math import isfinite, log10


def rank(symbol, tick, book, now):
    if not tick or not book:
        return
    t, x = tick
    d, y = book
    if (x["s"] != symbol or not 0 <= now-x["E"] <= 5000 or not 0 <= now-t <= 5000
            or not 0 <= now-d <= 2500 or abs(t-d)>2500):
        return
    bids, asks = y["bids"],y["asks"]
    if len(bids)!=10 or len(asks)!=10:
        return
    levels = [(float(p),float(q)) for p,q in bids+asks]
    if not all(isfinite(z) and z>0 for pair in levels for z in pair):
        return
    if any(levels[i][0]<=levels[i+1][0] or levels[i+10][0]>=levels[i+11][0] for i in range(9)):
        return
    b,a = levels[0][0],levels[10][0]
    if not (b == float(x["b"]) < a == float(x["a"])):
        return
    buy = sum(p*q for p,q in levels[:10])
    sell = sum(p*q for p,q in levels[10:])
    skew = (buy-sell)/(buy+sell)
    spread = (a/b-1)*10000
    move,volume = float(x["P"]),float(x["q"])
    if not all(map(isfinite,(spread,skew,move,volume))) or volume<5e6 or spread>20:
        return
    score = 45*(1+skew)/2 + 25*(1-spread/20) + 15*min(1,log10(volume/5e6)/2) + 15*min(1,max(0,(move+5)/10))
    return dict(s=symbol,at=x["E"],depthAt=d,bid=b,ask=a,move=move,volume=volume,
                spread=spread,skew=skew,score=round(score,2))
