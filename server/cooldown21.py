"""Separate fresh triggers from the per-instrument lock after a sale."""
COOLDOWN = 3


def fresh(signal,step):
    adjacent = signal.index.to_series().diff().eq(step)
    return signal & ~(signal.shift(fill_value=False)&adjacent)


def unlocked(entry,exit_at,step,bars=COOLDOWN):
    # Exclude the exit candle itself and the next bars even for intrabar exits.
    return exit_at is None or entry>=(exit_at//step+1+bars)*step
