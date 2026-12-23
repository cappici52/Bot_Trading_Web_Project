from .audit22 import HOUR


def confirmed(b,x,states):
    # Reconstruct the same prior breakout reference as Phase 21.
    resistance = b.high.shift().rolling(20).max()
    level = resistance.where(b.close>resistance).shift().ffill(limit=3)
    signal = states.reindex(b.index+HOUR).set_axis(b.index)
    distance = (b.close-level)/signal.atr
    return x.retest.eq(True)&signal.volumeRatio.ge(1)&distance.gt(0)&distance.le(.5)
