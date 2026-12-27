"""Rev G input sensitivity analysis. Run python3 gen/input_screen.py. See review/INPUT.md."""
import json
import math
from itertools import product
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parents[1]
RF, MELT = 0.0325, 0.506       # F1 nominal cold ohms, nominal melting A²s
CIN, COUT = 4.7e-6, (22 + 2 * 4.7 + 1.0 + .10) * 1e-6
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
HOST_W = 5 * USB_A + 5**2 / (.99 * 5100)  # bound one energized Type-C CC pin at 5 V
PULLS = ('R103', 'R203', 'R303', 'R107', 'R207', 'R307', 'R403', 'R18')
PULL_A = 3.3/(.99*5100)  # CAN normal, LIN enabled, gate inputs all high
MODULE_BIAS = .0025  # sum of maximum no-load currents, extra allowance
ETA3, ETA5 = .84, .85


class Demand(NamedTuple):
    esp: float
    sd: float
    aux: float
    can_vio: float
    can_vcc: float
    lin: float

    def rails(self):
        i3 = (self.esp + self.sd + self.aux + len(CONTROLLERS)*CONTROLLER_A
              + len(TRANSCEIVERS)*self.can_vio + USB_A + len(PULLS)*PULL_A)
        return i3, len(TRANSCEIVERS)*self.can_vcc


# NXP TJA1051 Table 7, maximum VIO and VCC currents, S low.
CASES = {
    'logging': Demand(.200, .060, .020, .00025, .010, .00065),
    'stress': Demand(.500, .200, .025, .00050, .070, .005),
    'large_card_burst': Demand(.500, .450, .025, .00050, .070, .005),
    # DOIT warns of >500 mA RF calibration peaks. No maximum or duration is given.
    'rf_plus_card': Demand(.700, .450, .025, .00050, .070, .005),
}


def check_can_rails(parts):
    for ref in CONTROLLERS:
        assert parts[ref]['mpn'] == 'MCP2518FDT-E/SL'
        assert [parts[ref]['pins'][n] for n in ('14', '7')] == ['V3V3', 'GND']
    assert 'Y2' not in parts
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
                    ('C7', ['EN','GND']), ('D9', ['VIN_PROTECTED','','LIN_D']),
                    ('R406', ['LIN_D','LIN_BIAS']), ('JP4', ['LIN_BIAS','LIN'])]:
        assert list(parts[r]['pins'].values()) == nets, r
    assert '2W' in parts['R406']['mpn'] and parts['R406']['value'] == '1k'
    assert parts['R2']['value'] == '10k' and parts['C7']['value'] == '1uF'
    for n, ref in enumerate(TRANSCEIVERS, 1):
        assert parts[ref]['mpn'] == 'TJA1051T/3/1J'
        assert [parts[ref]['pins'][i] for i in '2358'] == ['GND', 'V5', 'V3V3', f'SILENT{n}']
        assert parts['U3']['pins'][str(n+19)] == f'TX_EN{n}'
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
    assert parts['F1']['mpn'] == '0468002.NRHF' and pins('F1') == ['VBAT_IN', x]
    assert parts['U13']['mpn'] == 'TPS26600PWPR'
    assert pins('U13') == [x, x, 'EF_UV', '', 'EF_OV', r, '', r, g, '', 'EF_ILIM',
                           'EF_DVDT', '', '', v, v, r]
    for ref, value, a, b in [('R19','130k',x,'EF_UV'), ('R20','12k','EF_UV','EF_OV'),
                             ('R21','10k','EF_OV',r), ('R22','10k','EF_ILIM',r),
                             ('C12','4.7uF',x,g), ('C13','100nF','EF_DVDT',r),
                             ('C14','1uF',v,g), ('C15','22uF',v,g),
                             ('C1','4.7uF',v,g), ('C3','4.7uF',v,g), ('C10','100nF',v,g)]:
        assert parts[ref]['value'] == value and pins(ref) == [a,b], ref
    assert '100V' in parts['C12']['mpn'] and '50V' in parts['C15']['mpn']
    assert parts['D2']['mpn'] == 'SMCJ36CA' and pins('D2') == [x, g]
    assert parts['D10']['mpn'] == 'SMBJ18A' and pins('D10') == [v, g]
    assert pins('D1') == [v,g] and parts['D1']['value'] == 'SS36'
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
        return (COUT * 1.2 * FAST + lin + MODULE_BIAS + (3.3*i3/eta3/v if v >= 4.75 else 0)
                + (5*i5/eta5/v if v >= 6.5 else 0))
    peak = max(demand(4.75), demand(6.5))
    # Conservative rectangular I²t screen through slow ramp. No credit for
    # turn-on blanking or lower capacitor current at the slow slew corner.
    return dict(peak_demand_A=peak, margin_to_limit_A=ILOW-peak,
                ramp_rectangle_A2s=(peak+.001)**2 * rail/SLOW)


def pulse(source, rwire, dt, isolation_us, high_knee, cin_scale, cout_scale):
    """Lumped 1 µH lead, fuse, C12, D2, pass FET, output MLCCs and D10.
    Rectangular source edges. For sensitivity use ohmic pass until opening,
    deliberately omit fast-trip and current limiting. No downstream load.
    """
    hotplug = isolation_us is None
    x = y = 0. if hotplug else 14.4
    lead = 0.
    opened_at = 0 if hotplug else math.inf
    k2, k10 = (44.2,22.1) if high_knee else (40.,20.)
    cin, cout = CIN*cin_scale, COUT*cout_scale
    r2, r10 = (58.1-k2)/25.8, (29.2-k10)/20.55
    def derivative(t, current, xv, yv):
        drive = source if t < 100e-6 else (source if hotplug else 14.4)
        i2 = math.copysign(max(0., abs(xv)-k2)/r2, xv)
        i10 = max(0., yv-k10)/r10
        path = (xv-yv)/.08 if t < opened_at else 0.
        return ((drive-(rwire+RF)*current-xv)/1e-6,
                (current-i2-path)/cin, (path-i10)/cout, i2, i10)
    min_y = y
    peak_i = peak_y = peak_x = peak_diff = a2s = e2 = e10 = peak_fall = 0.
    for n in range(round((30e-6 if hotplug else 130e-6)/dt)):
        t = n*dt
        if opened_at == math.inf and ((source > 0 and x >= 19.4)
                                      or (source < 0 and x-y < -.115)):
            opened_at = t + isolation_us*1e-6
        di, dx, dy, _, _ = derivative(t, lead, x, y)
        im, xm, ym = lead + dt*di/2, x + dt*dx/2, y + dt*dy/2
        di, dx, dy, i2, i10 = derivative(t+dt/2, im, xm, ym)
        lead, x, y = lead + dt*di, x + dt*dx, y + dt*dy
        min_y = min(min_y, ym)
        peak_i, peak_y = max(peak_i, abs(im)), max(peak_y, ym)
        peak_x, peak_diff = max(peak_x,abs(xm)), max(peak_diff,abs(xm-ym))
        a2s += dt*im**2
        e2 += dt*xm*i2
        e10 += dt*ym*i10
        peak_fall = max(peak_fall,-dx)
    assert min_y >= 0  # The output Schottky remains inactive in these cases.
    assert hotplug or math.isfinite(opened_at)
    return dict(source_V=source, wire_ohm=rwire, delay_us=isolation_us,
                peak_abs_input_V=peak_x, peak_abs_differential_V=peak_diff,
                min_output_V=min_y, peak_output_V=peak_y, peak_lead_A=peak_i, fuse_A2s=a2s,
                D2_mJ=e2*1e3, D10_mJ=e10*1e3, max_fall_V_per_us=peak_fall/1e6)


def controls():
    # Static checks at valid rails. Neither transistor turn-on nor MCU boot
    # behavior is represented by this arithmetic.
    rail = 3.1
    # 10 µA NXP S input at VIO plus 10 µA assumed gate-off drain leakage.
    silent = rail - 20e-6 * (5100*1.01)
    assert silent > .7*rail
    # U14 PIN follows the device rail. R2/C7 enable only the ESP.
    assert rail > 2.0
    # LIN held at 0 V with optional JP4 fitted. Neglect diode drop.
    bias = {str(v): v**2/990 for v in (12,16,19,26.22,36)}
    # With LIN miswired to -16 V and protected supply positive, JP4
    # sees the difference. Compare a 16 V supply and a pulse sensitivity.
    reverse = {str(v): (v+16)**2/990 for v in (16,26.22)}
    hot = 2*(155-85)/(155-70)
    assert bias['16'] < hot and bias['36'] < hot
    assert reverse['16'] < hot < reverse['26.22']
    return dict(R406_minus16V_LIN_W_by_supply_V=reverse, S_high_V_at_3V1=silent, S_high_margin_V=silent-.7*rail,
                U14_PIN_high_margin_V=rail-2.0, all_enable_pulls_A=len(PULLS)*PULL_A,
                R406_grounded_LIN_W_by_supply_V=bias, R406_derated_W_at_85C=hot)


def run():
    check_design()
    trips = thresholds()
    assert trips['uv_on'][2] < 9 and trips['uv_off'][0] > 7
    assert trips['ov_off'][0] > 16 and trips['ov_off'][2] < 20
    start = {name.removeprefix('large_'): ramp(*load.rails(), load.lin, 16)
             for name, load in CASES.items()}
    adverse = ramp(*CASES['rf_plus_card'].rails(), CASES['rf_plus_card'].lin, 16, .70, .70)
    assert adverse['margin_to_limit_A'] < 0  # retain the sensitivity failure
    tests = []
    for voltage, resistance, delay in [(12,.25,None), (16,.25,None), (24,.5,6),
            (35,2,12), (40,2,6), (60,2,6), (60,2,12), (-40,2,1.5)]:
        for high, scale in [(False,1.), (True,.5)]:
            def test(dt):
                return pulse(voltage, resistance, dt, delay, high, scale, scale)
            coarse, fine = test(4e-9), test(2e-9)
            err = max(abs(coarse[key]-fine[key]) for key in
                      ('peak_abs_input_V','peak_abs_differential_V','peak_output_V'))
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
    assert max(p['max_fall_V_per_us'] for p in tests) < 20
    assert max(p['peak_output_V'] for p in tests) < 36
    assert max(p['peak_abs_differential_V'] for p in tests) < 60
    assert max(p['fuse_A2s'] for p in tests) < MELT
    assert all(item['margin_to_limit_A'] > 0 for item in start.values())
    assert long_pulse['demand_if_intact_A2s'] > MELT
    results = dict(controls=controls(), low_efficiency_rf_card=adverse,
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
