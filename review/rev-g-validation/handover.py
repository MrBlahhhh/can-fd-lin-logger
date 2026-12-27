# Simplified sensitivity: unplug a previously on J1 while a USB source supplies the alternate rail.
# Cannot establish hardware safety. Assumes idealized RCs, no ripple, source dynamics, load ramps, or leakage.
from math import inf
def sweep(Rload=inf,Rswitch=.15,Vrev=.01,dt=40e-9,Vs=9.525,Rs=2.25,Iq=.00030):
    cin,cp,cu=4.7e-6,32.5e-6,10e-6
    pin=(1.748114/9 - 9/500)*8.6
    vi,vo,vu=12.,12.-(Rswitch*pin/12),Vs/(1+Rs/500)
    min_diff=100; closed=True
    for k in range(round(.002/dt)):
        d=vi-vo
        if closed:
            min_diff=min(min_diff,d)
            if d < -Vrev or vi<7.93:
                closed=False
        i=d/Rswitch if closed else 0.
        ib=vi/Rload + vi/152000 + min(vi/4.2,1.)*Iq
        j=max((vu-vo-.34)/.38,0.)
        vi+=dt*(-i-ib)/cin
        vo+=dt*(i+j-pin/vo)/cp
        vu+=dt*((Vs-vu)/Rs-j-vu/500)/cu
    return f'{Rload}Ω Rsw={Rswitch} Vrev={Vrev} dt={dt} -> IN={vi:.6f}V OUT={vo:.6f}V U15={vu:.6f}V Δmin={min_diff*1000:.3f}mV, reverse path active={closed}'
for dt in [40e-9,20e-9]:
  for r,vr in [(.15,.01),(.25,.005)]:
    for load in [inf,1000,100]: print(sweep(load,r,vr,dt))
