from .scenarios20 import after,SCENARIOS


def trade(data,start,ratio,style,reversals,runner=False):
    t,o,h,l = data
    risk = style.stop/100
    mark = peak = o[start]
    entry = mark*1.0005
    stop = entry*(1-risk)
    finish = start+style.bars*ratio*(2 if runner else 1)
    worst = mark
    for j in range(start,finish):
        if not runner and t[j] in reversals and j>start:
            price,reason = o[j],"reversal"
            break
        if l[j]<=stop:
            price,reason = min(o[j],stop),"stop" if stop<entry else "trail"
            break
        worst = min(worst,l[j])
        if not runner and h[j]>=entry*(1+2*risk):
            price,reason = entry*(1+2*risk),"target"
            break
        peak = max(peak,h[j])
        if runner:
            if peak>=entry*(1+risk):
                stop = max(stop,entry*1.003005,peak*(1-1.5*risk))
        else:
            stop = max(stop,peak*(1-risk))
    else:
        j,price,reason = finish,o[finish],"time"
    gross = price/mark-1
    return dict(at=t[start],exit=t[j],gross=gross,reason=reason,
                net=after(gross,*SCENARIOS["base"]),stress=after(gross,*SCENARIOS["stress"]),
                adverse=after(min(price,worst)/mark-1,*SCENARIOS["base"]),
                size=min(.15,.0075/(risk+.003)),state="trend")
