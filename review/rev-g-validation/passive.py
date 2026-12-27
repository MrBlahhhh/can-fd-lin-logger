"""Repeat logging with receivers silent and LIN RX only. Run from Rev G with PYTHONPATH=gen."""
import load_screen as ls
base=ls.CASES['logging']
for sd in (60,200,450):
    # Lower estimate. Remove all enabled-gate allowances except R18.
    # Use TJA1051 table 7 Silent ICC max, same baseline recessive VIO.
    # Subtract the CC resistor heat allowance from VBUS. Keep other allocations unchanged.
    ls.CASES['rx_only']=base._replace(sd=sd/1000,can_vcc=.0025)
    r=ls.usb_loads('rx_only')[0]
    watts=r['U15_output_W']-7*ls.PULL_A*3.3/ls.ETA3*9/8.6
    amps=(watts/.84 + 5*.008)/5
    print(f'Card {sd} mA, 200 mA ESP, silent estimate {watts:.3f} W on U15, {amps*1000:.1f} mA VBUS')
