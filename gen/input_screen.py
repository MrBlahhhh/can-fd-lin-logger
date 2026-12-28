"""Rev H input sensitivity analysis. Run python3 gen/input_screen.py. See review/INPUT.md."""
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
V_DROP = .8  # steady-state sensitivity for D12, not a guaranteed drop

# Interpolate TI's 8k and 12k 5% rows. 10k has no separately guaranteed row.
ILOW, IHIGH = 1.2*.95/1.01, 1.2*1.05/.99
SLOW = 4e-6 * 23.75 / 120e-9
FAST = 5.5e-6 * 25.5 / 80e-9
SLEW = 4.7e-6 * 24.6 / 100e-9

# Shared rail demand for startup and the steady-state solver. Currents in A.
CONTROLLERS = ('U9', 'U11')            # MCP2518FD, 3.3 V
TRANSCEIVERS = ('U5', 'U6', 'U7')     # TJA1051T/3, 5 V with 3.3 V VIO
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

    # Logic allowance includes interlock ICs, pulls and chip-select inverters.
    def rails(self):
        i3 = (self.esp + self.logic + self.aux + len(CONTROLLERS)*CONTROLLER_A
              + len(TRANSCEIVERS)*self.can_vio + USB_A + len(PULLS)*PULL_A)
        return i3, len(TRANSCEIVERS)*self.can_vcc


# Table 7: S low in normal mode. USB-only uses silent-mode VCC, U8 unpowered.
CASES = {
    'live': Demand(.200, .005, .020, .00025, .010, .00065),
    'stress': Demand(.500, .005, .025, .00050, .070, .005),
    # DOIT warns of >500 mA RF calibration peaks. No maximum or duration is given.
    'rf_peak': Demand(.700, .005, .025, .00050, .070, .005),
}


def check_can_rails(parts):
    for ref in CONTROLLERS:
        assert parts[ref]['mpn'] == 'MCP2518FDT-E/SL'
        assert [parts[ref]['pins'][n] for n in ('14', '7')] == ['V3V3', 'GND']
    assert 'Y2' not in parts and 'J7' not in parts
    assert parts['U8']['pins']['7'] == 'VEH_OUT'
    assert not {'JP1','JP2','JP3'}.intersection(parts)
    assert all(parts[r]['value'] == '5.1k' for r in PULLS)
    assert parts['U3']['mpn'] == 'ESPS3-32E-N16R8'
    assert parts['U3']['pins']['4'] == 'LIN_EN'
    assert parts['U14']['mpn'] == 'ADuM3160BRWZ-RL'
    assert list(parts['U14']['pins'].values()) == [
        'USB_VBUS','USB_GND','USB_3V3','USB_3V3','USB_3V3','UD_M','UD_P','USB_GND',
        'GND','DD_P','DD_M','V3V3','V3V3','V3V3','GND','V3V3']
    for r, nets in [('R18', ['LIN_EN','GND']), ('R403', ['TX_EN_LIN','GND']),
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
    check_can_rails(parts)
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
    assert '100V' in parts['C12']['mpn'] and '50V' in parts['C15']['mpn']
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
    assert parts['U16']['mpn'] == 'TPS3808G01DBVR'
    assert pins('U16') == ['VEH_OK', g, 'EN', '', 'VEH_SENSE', 'V3V3']
    assert pins('R43') == ['VEH_OK','VEH_MON'] and parts['R43']['value'] == '10k'
    assert pins('R33') == ['VEH_OK','V3V3'] and parts['R33']['value'] == '10k'
    assert parts['U3']['pins']['17'] == 'VEH_MON'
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


def interlock():
    # TPS3808G01 §6.5. Falling comparator, ±2%, ±25 nA and divider corners.
    # Hysteresis is 1.5% typical, 3% max. Use 0% for the conservative minimum.
    def voltage(k, r, s, i, h):
        return .405*k*(1+h)*(1+r/s) + i*r
    ranges = {}
    for name, typ, hi in [('fall',0,0), ('rise',.015,.03)]:
        v = [voltage(k,SENSE_TOP*r,SENSE_BOT*s,i,h)
             for k,r,s,i,h in product((.98,1.02),(.99,1.01),(.99,1.01),(-25e-9,25e-9),(0,hi))]
        ranges[name] = [min(v), voltage(1,SENSE_TOP,SENSE_BOT,0,typ), max(v)]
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
    # with GPIO9 actively high, VDD at its allowed upper end and pin at zero.
    fault = 2*3.6/9900
    assert fault < .001
    return dict(veh_trip_min_typ_max_V=ranges, U16_reset_sink_GPIO9_high_A=fault,
                assumed_U13_on_1k_load_V_by_ms=loaded, D12_only_residual_V_by_C=residual,
                isolated_feed_16V_decay_to_trip_ms=1e3*decay,
                per_bleed_W_by_V={str(v): (v/2)**2/(.99*BLEED/2) for v in (12,16,19)})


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
    adverse = ramp(*CASES['rf_peak'].rails(), CASES['rf_peak'].lin, 16, .70, .70)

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
    assert all(item['margin_to_limit_A'] > 0 for item in start.values())
    assert long_pulse['demand_if_intact_A2s'] > MELT
    results = dict(controls=controls(round(peak_veh,3)), interlock=interlock(), low_efficiency_rf_peak=adverse,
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
