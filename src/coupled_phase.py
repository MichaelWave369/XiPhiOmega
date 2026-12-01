"""XPO-029: exact normalized clocks independent of XPO-028 displacement."""
from math import gcd, lcm
from src.modular_traversal import decimal, position, period

DENOMINATOR = 110
RATES = (44, 37, 7)
PHASE_PERIOD = lcm(*(DENOMINATOR // gcd(DENOMINATOR, k) for k in RATES))

def clocks(tick):
    t = decimal(tick, signed=True)
    s, d, r = ((k*t) % DENOMINATOR for k in RATES)
    return dict(denominator=DENOMINATOR, structural=s, displacement=d, relative=r)

def coupled_period(depth, operator):
    return lcm(period(depth, operator), PHASE_PERIOD)

def state(depth, origin, operator, tick):
    return dict(schema="xpo-029-coupled-v1",
                position=position(depth, origin, operator, tick),
                normalized_phase=clocks(tick),
                combined_period=str(coupled_period(depth, operator)))
