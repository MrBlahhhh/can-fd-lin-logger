"""Rev I input sensitivity analysis. Run python3 gen/input_screen.py. See review/INPUT.md."""
import json
import math
from itertools import product
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parents[1]
RF, MELT = 0.0325, 0.506       # F1 nominal cold ohms, nominal melting A²s
CIN, CVEH, CLOAD = 4.7e-6, (1.0 + .10)*1e-6, (22 + 2 * 4.7)*1e-6
COUT = CVEH + CLOAD
# U13 OUT is VEH_OUT. The converters are downstream of the new series diode.
BLEED = 2000.
SENSE_TOP, SENSE_BOT = 180e3, 10e3
LIN_TOP, LIN_BOT = 62e3, 10e3
# U2 worst cases from its data sheet: 3.3 V -4% at full load, and the bottom of
# the 180 mV p-p ripple allowed below 400 mA on top of that.
V3_MIN, V3_TROUGH = 3.3*.96, 3.3*.96-.09
LIN_CHARGE, LIN_PULL = 33., 2200.
V_DROP = .8  # steady-state sensitivity for D12, not a guaranteed drop

# Interpolate TI's 8k and 12k 5% rows. 10k has no separately guaranteed row.
ILOW, IHIGH = 1.2*.95/1.01, 1.2*1.05/.99
SLOW = 4e-6 * 23.75 / 120e-9
FAST = 5.5e-6 * 25.5 / 80e-9
SLEW = 4.7e-6 * 24.6 / 100e-9

# Shared rail demand for startup and the steady-state solver. Currents in A.
CONTROLLERS = ('U9', 'U11')            # MCP2518FD, 3.3 V
TRANSCEIVERS = ('U5', 'U6', 'U7')     # TJA1051T/3, 5 V with 3.3 V VIO
OSCILLATORS = ('Y1', 'Y3')            # Independent 40 MHz CMOS clocks
OSC_A = .010
LOGIC_PINS = {'U16':('6','2'), 'U17':('14','7'), 'U18':('16','8'),
              'U19':('5','2'), 'U20':('6','2'), 'U21':('3','1')}
CONTROLLER_A = .020
# EVISUN lists typical full-load values only. These are modeling assumptions.
USB_A = .008  # ADuM3160 Table 1 maximum per side at 12 Mb/s
CC_W = 5**2 / (.99 * 5100)  # separate from current drawn from VBUS
HOST_W = 5 * USB_A + CC_W
PULLS = ('R103', 'R203', 'R303', 'R107', 'R207', 'R307', 'R403', 'R18')
PULL_A = 3.3/(.99*5100)  # CAN normal, LIN enabled, gate inputs all high
MODULE_BIAS = .0025  # sum of maximum no-load currents, extra allowance
ETA3, ETA5 = .84, .85


class Demand(NamedTuple):
    esp: float
    logic: float
    aux: float
    can_vio: float
    can_vcc: float
    lin: float
    sd: float = 0.

    # Logic allowance includes interlock ICs, pulls and chip-select inverters.
    def rails(self):
        i3 = (self.esp + self.logic + self.aux + self.sd + len(OSCILLATORS)*OSC_A
              + len(CONTROLLERS)*CONTROLLER_A
              + len(TRANSCEIVERS)*self.can_vio + USB_A + len(PULLS)*PULL_A)
        return i3, len(TRANSCEIVERS)*self.can_vcc


# Table 7: S low in normal mode. USB-only uses silent-mode VCC, U8 unpowered.
LIVE = Demand(.200, .005, .020, .00025, .010, .00065)
STRESS = Demand(.500, .005, .025, .00050, .070, .005)
CASES = {
    'live': LIVE,                              # card absent
    'card_idle': LIVE._replace(sd=.005),
    'logging': LIVE._replace(sd=.060),
    'write': LIVE._replace(sd=.200),
    'write_peak': LIVE._replace(sd=.450),
    'stress_empty': STRESS,
    'stress': STRESS._replace(sd=.200),
    # DOIT warns of >500 mA RF calibration peaks. No maximum or duration is given.
    'rf_peak': STRESS._replace(esp=.700),
    'rf_plus_card': STRESS._replace(esp=.700, sd=.450),
}
STEADY = ('live', 'logging', 'stress_empty', 'stress')


def check_rails(parts):
    for ref, pins in LOGIC_PINS.items():
        assert [parts[ref]['pins'][p] for p in pins] == ['V3V3', 'GND']
    for ref in CONTROLLERS:
        assert parts[ref]['mpn'] == 'MCP2518FDT-E/SL'
        assert [parts[ref]['pins'][n] for n in ('14', '7')] == ['V3V3', 'GND']
    assert 'Y2' not in parts
    for n, osc, controller in zip((1,3), OSCILLATORS, CONTROLLERS):
        source, clock = f'CLK{n}_SRC', f'OSC{n}_IN'
        assert parts[osc]['mpn'] == 'YF4040M00033T8188097'
        assert [parts[osc]['pins'][p] for p in '1234'] == ['V3V3','GND',source,'V3V3']
        assert parts[controller]['pins']['5'] == '' and parts[controller]['pins']['6'] == clock
        assert list(parts[f'R{n}05']['pins'].values()) == [source, clock]
        assert parts[f'R{n}05']['value'] == '33'
        assert list(parts[f'C{n}05']['pins'].values()) == ['V3V3','GND']
        assert parts[f'C{n}05']['value'] == '100nF' and f'C{n}06' not in parts
    assert parts['J7']['mpn'] == 'DM3AT-SF-PEJM5'
    assert [parts['J7']['pins'][p] for p in ('4','6','10')] == ['V3V3','GND','GND']
    assert parts['U19']['mpn'] == '74LVC2G14GW,125'
    assert parts['U8']['pins']['7'] == 'VEH_OUT'
    assert not {'JP1','JP2','JP3'}.intersection(parts)
    assert all(parts[r]['value'] == '5.1k' for r in PULLS)
    assert parts['U3']['mpn'] == 'ESPS3-32E-N16R8'
    assert parts['U3']['pins']['4'] == 'LIN_WAKE'
    assert parts['U14']['mpn'] == 'ADuM3160BRWZ-RL'
    assert list(parts['U14']['pins'].values()) == [
        'USB_VBUS','USB_GND','USB_3V3','USB_3V3','USB_3V3','UD_M','UD_P','USB_GND',
        'GND','DD_P','DD_M','V3V3','V3V3','V3V3','GND','V3V3']
    for r, nets in [('R18', ['LIN_WAKE','GND']), ('R403', ['TX_EN_LIN','GND']),
                    ('R25', ['JTAG_SEL','V3V3']), ('R2', ['EN','V3V3']),
                    ('C7', ['EN','GND']), ('D9', ['VEH_OUT','','LIN_D']),
                    ('R406', ['LIN_D','LIN_BIAS']), ('JP4', ['LIN_BIAS','LIN'])]:
        assert list(parts[r]['pins'].values()) == nets, r
    assert '2W' in parts['R406']['mpn'] and parts['R406']['value'] == '1k'
    assert parts['R2']['value'] == '10k' and parts['C7']['value'] == '1uF'
    for n, ref in enumerate(TRANSCEIVERS, 1):
        assert parts[ref]['mpn'] == 'TJA1051T/3/1J'
        assert [parts[ref]['pins'][i] for i in '2358'] == ['GND', 'V5', 'V3V3', f'SILENT{n}']
        assert parts['U3']['pins'][str(n+19)] == f'REQ{n}'
        assert parts[f'Q{n+1}']['mpn'] == 'AO3400A'
        assert list(parts[f'Q{n+1}']['pins'].values()) == [f'TX_EN{n}', 'GND', f'SILENT{n}']
        assert list(parts[f'R{n}03']['pins'].values()) == [f'SILENT{n}', 'V3V3']
        assert list(parts[f'R{n}07']['pins'].values()) == [f'TX_EN{n}', 'GND']
        for cap, rail, value in [(1, 'V3V3', '100nF'), (3, 'V5', '100nF'), (4, 'V5', '10uF')]:
            part = parts[f'C{n}0{cap}']
            assert part['value'] == value and list(part['pins'].values()) == [rail, 'GND']


def check_design():
    parts = {p['ref']: p for p in json.loads((ROOT / 'design.json').read_text())['parts']}
    check_rails(parts)
    def pins(ref):
        return list(parts[ref]['pins'].values())
    x, v, g, r = 'VBAT_FUSED', 'VIN_PROTECTED', 'GND', 'EF_RTN'
    vo = 'VEH_OUT'
    assert parts['F1']['mpn'] == '0468002.NRHF' and pins('F1') == ['VBAT_IN', x]
    assert parts['U13']['mpn'] == 'TPS26600PWPR'
    assert pins('U13') == [x, x, 'EF_UV', '', 'EF_OV', r, '', r, g, '', 'EF_ILIM',
                           'EF_DVDT', '', '', vo, vo, r]
    for ref, value, a, b in [('R19','130k',x,'EF_UV'), ('R20','12k','EF_UV','EF_OV'),
                             ('R21','10k','EF_OV',r), ('R22','10k','EF_ILIM',r),
                             ('C12','4.7uF',x,g), ('C13','100nF','EF_DVDT',r),
                             ('C14','1uF',vo,g), ('C15','22uF',v,g),
                             ('C1','4.7uF',v,g), ('C3','4.7uF',v,g), ('C10','100nF',vo,g)]:
        assert parts[ref]['value'] == value and pins(ref) == [a,b], ref
    assert '100V' in parts['C12']['mpn'] and parts['C15']['mpn'] == '50YXF22MEFCT15X11'
    assert parts['D2']['mpn'] == 'SMCJ36CA' and pins('D2') == [x, g]
    assert parts['D10']['mpn'] == 'SMBJ18A' and pins('D10') == [vo, g]
    assert pins('D1') == [vo,g] and parts['D1']['value'] == 'SS36'
    assert pins('D12') == [v,vo] and parts['D12']['value'] == 'S2M'
    assert pins('D11') == [v,'VUSB_ISO']
    for i, value in enumerate(('1k','1k','180k','10k'),29):
        assert parts[f'R{i}']['value'] == value
    assert pins('R29') == [vo, 'BLEED_MID'] and pins('R30') == ['BLEED_MID',g]
    assert all(parts[r]['mpn'] == '1k 1% 1206' for r in ('R29','R30'))
    assert pins('JP5') == ['USB_VBUS','USB_FEED'] and pins('Q5')[1] == 'USB_FEED'
    assert parts['U16']['mpn'] == 'TPS3808G01DBVR-TP'
    assert pins('U16') == ['VEH_OK', g, 'EN', '', 'VEH_SENSE', 'V3V3']
    assert parts['U21']['mpn'] == 'TLV803SDBZR' and pins('U21') == [g,'VEH_OK','V3V3']
    assert parts['U20']['mpn'] == 'TPS3808G01DBVR-TP'
    assert pins('U20') == ['LIN_EN', g, 'LIN_WAKE', '', 'LOGIC_SENSE','V3V3']
    assert pins('U8')[1:4] == ['LIN_EN', '', 'LIN_TXD']
    assert pins('Q1') == ['TX_EN_LIN','LIN_TX','LIN_TXD']
    assert parts['D13']['mpn'] == 'B5819W SL' and pins('D13') == ['LIN_HOLD','LIN_CHARGE']
    for ref, val, a, b in [('R45',f'{LIN_TOP/1e3:g}k','V3V3','LOGIC_SENSE'),
                           ('R46',f'{LIN_BOT/1e3:g}k','LOGIC_SENSE',g),
                           ('R47','10k','V3V3','LIN_EN'),('R48',f'{LIN_CHARGE:g}','V3V3','LIN_CHARGE'),
                           ('R404',f'{LIN_PULL/1e3:g}k','LIN_TXD','LIN_HOLD'),
                           ('C29','100nF','V3V3',g),('C30','10uF','LIN_HOLD',g),
                           ('C31','100nF','V3V3',g)]:
        assert parts[ref]['value'] == val and pins(ref) == [a,b], ref
    assert pins('R43') == ['VEH_OK','VEH_MON'] and parts['R43']['value'] == '10k'
    assert pins('R33') == ['VEH_OK','V3V3'] and parts['R33']['value'] == '10k'
    assert parts['U3']['pins']['36'] == 'VEH_MON'
    assert parts['U3']['pins']['37'] == 'SD_CD_CPU'
    assert parts['J7']['pins']['9'] == 'SD_DETECT' and pins('D4') == ['SD_DETECT','LED_ACT']
    assert pins('R4') == ['V3V3','LED_ACT'] and parts['R4']['value'] == '2.2k'
    assert pins('R44') == ['SD_DETECT','SD_CD_CPU'] and parts['R44']['value'] == '2.2k'
    assert pins('R16') == ['SD_DETECT','V3V3'] and parts['R16']['value'] == '10k'
    assert pins('R31') == [vo, pins('U16')[4]] and pins('R32') == [pins('U16')[4],g]
    assert [parts[ref]['value'] for ref in ('U1','U2')] == ['K7805-1000R3','K7803-2000R3']


def thresholds():
    # Work back from the trip pin to the input, including BOTH divider input leakages.
    result = {}
    for key, lo, typ, hi in [('uv_on',1.175,1.19,1.225), ('uv_off',1.08,1.1,1.125),
                             ('ov_off',1.17,1.19,1.225), ('ov_on',1.085,1.1,1.125)]:
        def voltage(trigger, a, b, c, iu, io):
            if key.startswith('uv'):
                vu = trigger
                vo = (vu - b * io) * c / (b + c)
            else:
                vo = trigger
                vu = vo + b * (vo / c + io)
            return vu + a * (vo / c + io + iu)
        values = [voltage(t, 130e3*i, 12e3*j, 10e3*k, u, o)
                  for t, i, j, k, u, o in product((lo,hi), *[(.99,1.01)]*3, *[(-1e-7,1e-7)]*2)]
        result[key] = [min(values), voltage(typ, 130e3, 12e3, 10e3, 0, 0), max(values)]
    return result


def ramp(i3, i5, lin, rail, eta3=ETA3, eta5=ETA5):
    # Instant full loads at 4.75 V and 6.5 V, below the modules' rated 6 V and 6.8 V
    # minimum inputs, in case they start early. Demand before limiting.
    # Use the high-capacitance scenario to test current headroom through ramp.
    def demand(v):
        return (COUT * 1.2 * FAST + lin + MODULE_BIAS
                + rail/.99 * (1/BLEED + 1/(SENSE_TOP+SENSE_BOT))
                + (3.3*i3/eta3/v if v >= 4.75 else 0)
                + (5*i5/eta5/v if v >= 6.5 else 0))
    peak = max(demand(4.75), demand(6.5))
    # Conservative rectangular I²t screen through slow ramp. No credit for
    # turn-on blanking or lower capacitor current at the slow slew corner.
    return dict(peak_demand_A=peak, margin_to_limit_A=ILOW-peak,
                ramp_rectangle_A2s=(peak+.001)**2 * rail/SLOW)


def pulse(source, rwire, dt, isolation_us, high_knee, cin_scale, cout_scale):
    """Lumped 1 µH lead, fuse, C12, D2, pass FET, D1/D10 at VEH_OUT,
    D12 and the VIN_PROTECTED reservoir. No reverse recovery model.
    Rectangular source edges. For sensitivity use ohmic pass until opening,
    deliberately omit fast-trip and current limiting. No downstream load.
    """
    hotplug = isolation_us is None
    x = y = 0. if hotplug else 14.4
    z = max(0., y-.70)
    lead = 0.
    opened_at = 0 if hotplug else math.inf
    k2, k10 = (44.2,22.1) if high_knee else (40.,20.)
    cin, cveh, cload = CIN*cin_scale, CVEH*cout_scale, CLOAD*cout_scale
    r2, r10 = (58.1-k2)/25.8, (29.2-k10)/20.55
    def derivative(t, current, xv, yv, zv):
        drive = source if t < 100e-6 else (source if hotplug else 14.4)
        i2 = math.copysign(max(0., abs(xv)-k2)/r2, xv)
        i10 = max(0., yv-k10)/r10
        # Piecewise-linear D1, D12 sensitivities, D12 Vf=1 V at 2 A.
        i1 = max(0., -yv-.25)/.04
        i12 = max(0., yv-zv-.70)/.15
        path = (xv-yv)/.08 if t < opened_at else 0.
        return ((drive-(rwire+RF)*current-xv)/1e-6,
                (current-i2-path)/cin, (path-i10+i1-i12-yv/BLEED)/cveh, i12/cload, i2, i10, i1, i12)
    min_y = y
    peak_z, peak_i1, peak_i12 = z, 0., 0.
    peak_i = peak_y = peak_x = peak_diff = a2s = e2 = e10 = peak_fall = 0.
    for n in range(round((30e-6 if hotplug else 130e-6)/dt)):
        t = n*dt
        if opened_at == math.inf and ((source > 0 and x >= 19.4)
                                      or (source < 0 and x-y < -.115)):
            opened_at = t + isolation_us*1e-6
        di, dx, dy, dz, *_ = derivative(t, lead, x, y, z)
        im, xm, ym = lead + dt*di/2, x + dt*dx/2, y + dt*dy/2
        zm = z + dt*dz/2
        di, dx, dy, dz, i2, i10, i1, i12 = derivative(t+dt/2, im, xm, ym, zm)
        z += dt*dz
        peak_z, peak_i1, peak_i12 = max(peak_z,zm), max(peak_i1,i1), max(peak_i12,i12)
        lead, x, y = lead + dt*di, x + dt*dx, y + dt*dy
        min_y = min(min_y, ym)
        peak_i, peak_y = max(peak_i, abs(im)), max(peak_y, ym)
        peak_x, peak_diff = max(peak_x,abs(xm)), max(peak_diff,abs(xm-ym))
        a2s += dt*im**2
        e2 += dt*xm*i2
        e10 += dt*ym*i10
        peak_fall = max(peak_fall,-dx)
    assert hotplug or math.isfinite(opened_at)
    return dict(source_V=source, wire_ohm=rwire, delay_us=isolation_us,
                peak_abs_input_V=peak_x, peak_abs_differential_V=peak_diff,
                min_veh_V=min_y, peak_veh_V=peak_y, peak_protected_V=peak_z,
                D1_peak_A=peak_i1, D12_peak_A=peak_i12, peak_lead_A=peak_i, fuse_A2s=a2s,
                D2_mJ=e2*1e3, D10_mJ=e10*1e3, max_fall_V_per_us=peak_fall/1e6)


def sense_limits(top, bottom):
    # TPS3808G01 §6.5. Falling comparator, ±2%, ±25 nA and divider corners.
    # Hysteresis is 1.5% typical, 3% max. Use 0% for the conservative minimum.
    def voltage(k, r, s, i, h):
        return .405*k*(1+h)*(1+r/s) + i*r
    ranges = {}
    for name, typ, hi in [('fall',0,0), ('rise',.015,.03)]:
        v = [voltage(k,top*r,bottom*s,i,h)
             for k,r,s,i,h in product((.98,1.02),(.99,1.01),(.99,1.01),(-25e-9,25e-9),(0,hi))]
        ranges[name] = [min(v), voltage(1,top,bottom,0,typ), max(v)]
    return ranges


def interlock():
    ranges = sense_limits(SENSE_TOP,SENSE_BOT)
    # D12 reverse leakage at rated blocking voltage. No credit for divider or U13 bias.
    rmax = BLEED * 1.01
    residual = {str(t): rmax*i for t,i in [(25,5e-6),(125,100e-6)]}
    # While U13 still conducts, retain C12. After it opens VEH_OUT discharges faster.
    # Elapsed time to cross lowest falling threshold starting at the operating maximum.
    # Treat 100 µA as constant even when the diode is forward biased.
    floor = residual['125']
    assert floor < ranges['fall'][0] < ranges['rise'][2] < 9
    decay = rmax*(CIN+CVEH)*1.2*math.log((16-floor)/(ranges['fall'][0]-floor))
    # Repeat the old 1 kΩ removal scenario with D12 reverse current instead
    # of the sustained 8.6 V source. Assume the eFuse stays conducting so
    # both C12 and VEH_OUT discharge together. If it opens, test the
    # separate C12 and wiring decay on the physical fixture.
    r = 1/(1/rmax + 1/1000)
    vfinal = r*100e-6
    loaded = {str(t): vfinal+(12-vfinal)*math.exp(-t*.001/(r*(CIN+CVEH)*1.2))
              for t in (0,2,10,30,100)}
    assert loaded['100'] < .1 < loaded['2']
    # U16 VOL <= 0.4 V at 1 mA above VDD 1.8 V. Bound the fault current
    # with GPIO44 actively high, VDD at its allowed upper end and pin at zero.
    fault = 2*3.6/9900
    # U21 shares the open-drain VEH_OK line. TLV803S trips at 2.87-2.99 V
    # with 40 mV typical hysteresis and no stated maximum. Budget 80 mV.
    assert fault < .001 and 2*1.7/9900 < .0005
    logic = dict(fall=[2.87,2.93,2.99],
                 rise=[2.87,2.97,3.07])
    # TJA1051T/3 VIO needs 2.8 V. Release must be certain on the lowest valid
    # rail, and ripple must not trip the supervisor again.
    assert logic['fall'][0] > 2.8 and logic['rise'][2] < V3_MIN and logic['fall'][2] < V3_TROUGH
    return dict(veh_trip_min_typ_max_V=ranges, U16_U21_sink_GPIO44_high_A=fault,
                U21_trip_min_typ_max_V=logic, U21_rearm_min_typ_max_ms=[120,200,280],
                assumed_U13_on_1k_load_V_by_ms=loaded, D12_only_residual_V_by_C=residual,
                isolated_feed_16V_decay_to_trip_ms=1e3*decay,
                per_bleed_W_by_V={str(v): (v/2)**2/(.99*BLEED/2) for v in (12,16,19)})


def lin_hold():
    """Charge, sleep entry and TXD high sensitivity with Q1 isolated."""
    trips = sense_limits(LIN_TOP,LIN_BOT)
    assert trips['rise'][2] < V3_MIN and trips['fall'][2] < V3_TROUGH
    v0 = trips['fall'][0]
    # Open GPIO, using a 70 kΩ MR pull-up. U8 EN and TXD pulldowns can be
    # 125 kΩ. The additional leakage terms are budgets, not high-pin specs.
    mr = 5151/(5151+70000)
    en = (v0-10100*5.3e-6)/(1+10100/125e3)
    assert mr < .3 and en > 2 and 3.6/9900 + 5e-6 < .001
    # Independent extremes for precharge, prior dominant loading and high
    # output. The selected diode has no guaranteed hot leakage for this bias.
    r = LIN_PULL*1.01
    i_load = 3.6/(LIN_PULL*.99) + 5e-6
    cap, tx_leak, vf = 5e-6, 15e-6, .60
    charged = v0 - vf - LIN_CHARGE*1.01*i_load
    required = 2*(1+r/125e3) + tx_leak*r
    rows = {}
    for rev_ma in (1,5,10):
        # Retain the *full* prior dominant load on C30 even while testing
        # isolated TXD. No replenishment from R48 during the collapse.
        dvdt = (rev_ma*.001 + i_load)/cap
        def txd(us):
            return (charged - us*1e-6*dvdt - r*tx_leak)/(1+r/125e3)
        rows[str(rev_ma)] = dict(time_to_2V_us=1e6*(charged-required)/dvdt,
                                TXD_V_by_us={str(t):txd(t) for t in (0,15,20,35,65,100)})
    assert rows['1']['TXD_V_by_us']['35'] > 2
    assert rows['10']['TXD_V_by_us']['100'] < 2
    # Ideal 3.6 V step, zero diode drop and C30 at +20%. R48 sees a short
    # pulse, not the steady gate current. The model credits no soft start.
    tau = LIN_CHARGE*1.01*12e-6
    assert 5*tau < .012
    return dict(U20_trip_min_typ_max_V=trips, U20_rearm_min_typ_max_ms=[12,20,28],
                MR_fraction_VDD=mr, EN_high_V=en, R48_step_peak_A=3.6/(.99*LIN_CHARGE),
                R48_step_peak_W=3.6**2/(.99*LIN_CHARGE), R48_step_uJ=.5*12*3.6**2,
                five_time_constants_ms=5000*tau, C30_effective_uF=cap*1e6,
                prior_discharge_A=i_load, VF_V=vf, TXD_leak_uA=tx_leak*1e6,
                initial_hold_V=charged, hold_needed_V=required, by_reverse_leak_mA=rows)


def controls(peak):
    # Static checks at valid rails. Neither transistor turn-on nor MCU boot
    # behavior is represented by this arithmetic.
    rail = 3.1
    # 10 µA NXP S input at VIO plus 10 µA assumed gate-off drain leakage.
    silent = rail - 20e-6 * (5100*1.01)
    assert silent > .7*rail
    # U14 PIN follows the device rail. R2/C7 enable only the ESP.
    assert rail > 2.0
    # LIN held at 0 V with optional JP4 fitted. Neglect diode drop.
    bias = {str(v): v**2/990 for v in (12,16,19,peak,36)}
    # With LIN miswired to -16 V and protected supply positive, JP4
    # sees the difference. Compare a 16 V supply and a pulse sensitivity.
    reverse = {str(v): (v+16)**2/990 for v in (16,peak)}
    hot = 2*(155-85)/(155-70)
    assert bias['16'] < hot and bias['36'] < hot
    assert reverse['16'] < hot
    return dict(R406_minus16V_LIN_W_by_supply_V=reverse, S_high_V_at_3V1=silent, S_high_margin_V=silent-.7*rail,
                U14_PIN_high_margin_V=rail-2.0, all_enable_pulls_A=len(PULLS)*PULL_A,
                R406_grounded_LIN_W_by_supply_V=bias, R406_derated_W_at_85C=hot)


def run():
    check_design()
    trips = thresholds()
    assert trips['uv_on'][2] < 9 and trips['uv_off'][0] > 7
    assert trips['ov_off'][0] > 16 and trips['ov_off'][2] < 20
    start = {name: ramp(*load.rails(), load.lin, 16)
             for name, load in CASES.items()}
    adverse = {case: ramp(*CASES[case].rails(), CASES[case].lin, 16, .70, .70)
               for case in ('rf_peak', 'rf_plus_card')}

    tests = []
    for voltage, resistance, delay in [(12,.25,None), (16,.25,None), (24,.5,6),
            (35,2,12), (40,2,6), (60,2,6), (60,2,12), (-40,2,1.5)]:
        for high, scale in [(False,1.), (True,.5)]:
            def test(dt):
                return pulse(voltage, resistance, dt, delay, high, scale, scale)
            coarse, fine = test(4e-9), test(2e-9)
            err = max(abs(coarse[key]-fine[key]) for key in
                      ('peak_abs_input_V','peak_abs_differential_V','peak_veh_V','peak_protected_V'))
            assert err < .1, (voltage,err)
            tests.append(dict(fine, high_knee=high, capacitance_factor=scale, timestep_delta_V=err))
    # Static long-pulse rejection example. No extrapolation beyond initial intact state.
    # A suppressed 35 V plateau is below D2 standoff. After U13 opens
    # the divider, eFuse and TVS leakage are still on the raw supply.
    plateau_a = 35/(.99*152e3) + .00039 + .000001
    suppressed = dict(source_V=35, duration_s=.4, post_disconnect_A=plateau_a,
                      post_disconnect_fuse_A2s=.4*plateau_a**2,
                      TVS_leakage_W_at_25C=35e-6)
    assert 35 < 36 and 58.1 * (10100 / (10100 + .99*142000)) + .003 < 4
    rdyn = (58.1-44.2)/25.8
    iclamp = (80-44.2)/(2+RF+rdyn)
    long_pulse = dict(source_V=80, wire_ohm=2, duration_s=.4,
                      initial_D2_W=iclamp*(44.2+rdyn*iclamp), initial_current_A=iclamp,
                      demand_if_intact_A2s=.4*iclamp**2)
    old_c = pulse(-40, 2, 2e-9, 1.5, True, .05, .5)
    assert old_c['max_fall_V_per_us'] > 20
    assert min(p['min_veh_V'] for p in tests) >= -.5
    assert max(p['max_fall_V_per_us'] for p in tests) < 20
    peak_veh = max(p['peak_veh_V'] for p in tests)
    assert peak_veh < 36 and max(p['peak_protected_V'] for p in tests) < 36
    assert max(p['peak_abs_differential_V'] for p in tests) < 60
    assert max(p['fuse_A2s'] for p in tests) < MELT
    # Concurrent SD and RF under full bus drive is deliberately a fault probe.
    assert all(start[case]['margin_to_limit_A'] > 0 for case in ('live','card_idle','logging'))
    assert adverse['rf_plus_card']['margin_to_limit_A'] < 0
    assert long_pulse['demand_if_intact_A2s'] > MELT
    results = dict(controls=controls(round(peak_veh,3)), interlock=interlock(), lin_hold=lin_hold(),
                   low_efficiency_ramp=adverse,
                   thresholds_min_typ_max_V=trips, current_limit_A=[ILOW,1.2,IHIGH],
                   long_pulse_out_of_scope=long_pulse, suppressed_plateau=suppressed,
                   rejected_C12_235nF_reverse_V_per_us=old_c['max_fall_V_per_us'],
                   ramp_ms_at_12V=[12e3/rate for rate in (FAST,SLEW,SLOW)],
                   ramp_capacitor_peak_A=COUT*1.2*FAST, ramp_16V=start, pulses=tests,
                   outside_envelope_D2_full_reverse_plus_high_OV_V=58.1+trips['ov_off'][2],
                   F1_nominal_melting_A2s=MELT)
    def fmt(x):
        if isinstance(x, float):
            return round(x,8)
        if isinstance(x, dict):
            return {k:fmt(v) for k,v in x.items()}
        if isinstance(x, list):
            return list(map(fmt,x))
        return x
    target = ROOT / 'review/input-screen.json'
    target.write_text(json.dumps(fmt(results), indent=2, allow_nan=False)+'\n')
    print('Checked divider corners, ramp loads and',len(tests),'input cases')


if __name__ == '__main__':
    run()
