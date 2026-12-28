"""Rev I DC demand and board heat spreading. Assumptions in review/THERMAL.md."""
from functools import lru_cache
import json
from pathlib import Path

import numpy as np
import usb_f

from design import BOARD_H, BOARD_W, PARTS
from input_screen import (BLEED, SENSE_TOP, SENSE_BOT, V_DROP, CC_W, CASES, CONTROLLER_A,
                          CONTROLLERS, ETA3, ETA5, HOST_W, MODULE_BIAS, OSC_A, OSCILLATORS,
                          CLOAD, LOGIC_PINS, PULLS, PULL_A, STEADY, TRANSCEIVERS, USB_A,
                          check_rails, interlock)

ROOT = Path(__file__).resolve().parents[1]
parts = {p["ref"]: p for p in PARTS}
assert parts['F1']['mpn'] == '0468002.NRHF'
assert parts['U13']['mpn'] == 'TPS26600PWPR' and parts['R22']['value'] == '10k'
assert parts['U3']['footprint'] == 'LoggerEdge:DOIT_ESPS3_32E'
assert parts['U3']['pins']['41'] == 'GND' and parts['U3']['rotation'] == -90
for ref, model, out in [('U1', 'K7805-1000R3', 'V5'), ('U2', 'K7803-2000R3', 'V3V3')]:
    assert parts[ref]['mpn'] == model
    assert list(parts[ref]['pins'].values()) == ['VIN_PROTECTED', 'GND', out]
check_rails(parts)
assert all(parts[ref]['rotation'] % 180 == 90 for ref in (*TRANSCEIVERS, *CONTROLLERS))
fuse_ohm, switch_ohm = .0325, .150
input_limit = 1.2  # Nominal A, R22 = 10 kΩ. See input_screen.py for tolerances.
bias_a = .00055  # TPS26600 plus an allowance for bias networks


def logic_heat(heat, load):
    # Keep the same conservative pull allowance on USB, even with TX inhibited.
    for ref in TRANSCEIVERS:
        heat[ref] = 3.3 * load.can_vio + 5 * load.can_vcc
    for ref in CONTROLLERS:
        heat[ref] = 3.3 * CONTROLLER_A
    for ref in OSCILLATORS:
        heat[ref] = 3.3 * OSC_A
    heat['J7'] = 3.3 * load.sd
    for ref in LOGIC_PINS:
        heat[ref] = 3.3 * load.logic / len(LOGIC_PINS)
    for ref in ('R1', 'D3', 'R4', 'D4'):
        heat[ref] = 3.3 * load.aux / 4
    for ref in PULLS:
        heat[ref] = 3.3 * PULL_A


def loads(case, vin, drop=V_DROP, fuse=fuse_ohm, switch=switch_ohm):
    # JP5 open. The VBUS side of U14 is separately powered.
    if not (8.22 < vin < 18.09):
        return dict(input_V=vin, state='outside nominal start window'), {}
    load = CASES[case]
    i3, i5 = load.rails()
    w3, w5 = 3.3 * i3, 5 * i5
    load_w = w3 / ETA3 + w5 / ETA5
    current = 0
    for _ in range(20):
        fused = vin - fuse * current
        vehicle = fused - switch * (current - bias_a)
        protected = vehicle - drop
        rectifier = load_w / protected + MODULE_BIAS
        sense = vehicle / (SENSE_TOP + SENSE_BOT)
        bleed = vehicle / BLEED
        current = rectifier + load.lin + bias_a + bleed + sense
    assert 8.22 < fused < 18.09 and 6.8 <= protected <= 36
    assert current < input_limit and i3 <= 2 and i5 <= 1
    heat = dict(U1=w5 * (1 / ETA5 - 1) + .0015 * protected,
                U2=w3 * (1 / ETA3 - 1) + .0010 * protected,
                U14=3.3 * USB_A + HOST_W,
                U3=3.3 * load.esp, U8=vehicle * load.lin,
                F1=current**2 * fuse, D12=drop*rectifier,
                R29=vehicle*bleed/2, R30=vehicle*bleed/2,
                R31=sense**2*SENSE_TOP, R32=sense**2*SENSE_BOT,
                U13=(current - bias_a)**2 * switch + fused * bias_a)
    logic_heat(heat,load)
    assert abs(sum(heat.values()) - vin * current - HOST_W) < 1e-9
    result = dict(input_V=vin, fused_V=fused, vehicle_V=vehicle, protected_V=protected,
                  input_A=current, D12_A=rectifier, D12_W=heat['D12'], D12_drop_V=drop,
                  rail3_A=i3, rail5_A=i5, input_W=vin * current,
                  sd_A=load.sd, clocks_A=OSC_A*len(OSCILLATORS),
                  J7_contact_pair_mV=200*load.sd, J7_contact_pair_mW=200*load.sd**2,
                  rail3_margin_A_at_85C_still=.8-i3,
                  usb_host_W=HOST_W, modeled_total_W=sum(heat.values()),
                  rail3_nominal_margin_A=2-i3, rail5_nominal_margin_A=1-i5,
                  nominal_input_margin_A=input_limit-current)
    return result, heat


def loss_of_supply():
    # Ideal energy in C1/C3/C15 only, JP5 open. Holding both U1 and U2 in
    # regulation needs TP2 above 6.8 V. Ignore ESR, C bias and converter dynamics.
    # Do not infer a write deadline from this calculation.
    logic_caps = [p for ref,p in parts.items() if ref.startswith('C')
                  and set(p['pins'].values()) == {'V3V3','GND'}]
    logic_uf = sum(float(p['value'][:-2])*{'nF':.001,'uF':1}[p['value'][-2:]] for p in logic_caps)
    reset = interlock()
    trip = reset['U21_trip_min_typ_max_V']['fall'][0]
    by_case = {}
    for case in ('live','logging','write','write_peak','rf_plus_card'):
        i3, i5 = CASES[case].rails()
        watts = 3.3*i3/ETA3 + 5*i5/ETA5
        def window(start):
            power = watts + start*MODULE_BIAS
            delta = max(0, start**2 - 6.8**2)
            return 1e6*CLOAD*delta/(2*power)
        rail = {str(v): loads(case,v)[0]['protected_V'] for v in (9,12,16)}
        by_case[case] = dict(
            TP2_to_6V8_us_by_J1_V={k:window(v) for k,v in rail.items()},
            TP2_to_6V8_us_at_U16_min_typ_max_trip=[window(v-V_DROP) for v in reset['veh_trip_min_typ_max_V']['fall']],
            ideal_uF_for_500ms_at_12V=CLOAD*1e6*500000/window(rail['12']),
            V3V3_time_us_from_U21_lowest_trip_to_2V8=logic_uf*(trip-2.8)/i3,
            V3V3_time_us_from_3V3_to_3V=logic_uf*.3/i3)
    assert by_case['write']['TP2_to_6V8_us_by_J1_V']['12'] < 1000
    return dict(TP2_nominal_uF=CLOAD*1e6, V3V3_nominal_uF=logic_uf, cases=by_case)


def usb_loads(case):
    """J1 absent, JP5 closed. No LIN, no TX. Hold ESP load constant for RF stress."""
    load = CASES[case]._replace(lin=0.,can_vcc=.0025)
    i3, i5 = load.rails()
    w3, w5 = 3.3 * i3, 5 * i5
    iso, drop, eta = 9., .4, .84
    protected = iso - drop
    current = (w3 / ETA3 + w5 / ETA5) / protected + MODULE_BIAS
    bleed = iso / 500  # R27 and R28
    out_w = iso * (current + bleed)
    vbus_w = out_w / eta + HOST_W - CC_W
    heat = dict(U1=w5 * (1 / ETA5 - 1) + .0015 * protected,
                U2=w3 * (1 / ETA3 - 1) + .0010 * protected,
                U14=3.3 * USB_A + HOST_W, U15=out_w * (1 / eta - 1), D11=drop * current,
                U3=3.3 * load.esp)
    for ref in ('R27', 'R28'):
        heat[ref] = iso * bleed / 2
    logic_heat(heat,load)
    assert abs(sum(heat.values()) - vbus_w - CC_W) < 1e-9
    result = dict(protected_V=protected, U15_output_W=out_w, U15_margin_W=3-out_w,
                  port_W=vbus_w, port_A_at_5V=vbus_w/5, port_A_at_4V5=vbus_w/4.5,
                  within_U15_rating=out_w <= 3, within_500mA_port=vbus_w/5 <= .5)
    return result, heat


@lru_cache(None)
def modes(n):
    # Eigenvectors and eigenvalues of an insulated-edge finite-volume grid.
    k = np.arange(n)
    c = np.sqrt(2 / n) * np.cos(np.pi / n * np.outer(k, k + .5))
    c[0] /= np.sqrt(2)
    return c, 4 * np.sin(.5 * np.pi * k / n)**2


def sources(heat, x, y, step, perimeter):
    # Heat enters the top sheet, over approximate package areas in mm.
    q = np.zeros((len(y), len(x)))
    sizes = {'U3': (19.2, 18), 'D12': (4.5, 2.8), 'U13': (6, 6), 'F1': (4, 2),
             'J7': (14, 14), **dict.fromkeys(OSCILLATORS, (3.2, 2.5)),
             'U1': (11.6, 7.55), 'U2': (11.5, 9), 'U8': (5, 5),
             'D11': (3.6, 1.6), **dict.fromkeys(('R27','R28','R29','R30'), (3.2, 1.6)),
             'U16': (3, 3), 'U17': (3.9, 8.7), 'U18': (3.9, 9.9), 'U19': (2, 2),
             **dict.fromkeys(PULLS, (1.6, .8)),
             **dict.fromkeys(TRANSCEIVERS, (4.9, 3.9)), **dict.fromkeys(CONTROLLERS, (8.7, 3.9))}

    def overlap(v, center, size):
        z = v - center
        return np.maximum(0, np.minimum(z + step/2, size/2) - np.maximum(z - step/2, -size/2))

    for ref, watts in heat.items():
        part = parts[ref]
        cx = part['x'] + (2.54 if ref in ('U1', 'U2') else 0)
        cy = part['y'] + {'U1': -1.175, 'U2': 2.35}.get(ref, 0)
        if ref == 'U14':
            # Deposit heat at the two lead rows separately. Host power goes
            # to the isolated copper, never through the logger regulators.
            for offset, power in ((4.65, HOST_W), (-4.65, watts-HOST_W)):
                region = np.outer(overlap(y, cy, 9.5), overlap(x, cx+offset, 2.05))
                q += power * region / region.sum()
            continue
        if ref == 'U15':
            # U15 stands over the gap. Put its heat in at the two pin pairs,
            # half on each side, with no credit for air cooling of its case.
            for offset in (1.27, 10.16):
                region = np.outer(overlap(y, cy+offset, 4.5), overlap(x, cx, 2.5))
                q += watts/2 * region / region.sum()
            continue
        w, d = sizes.get(ref, (3, 3))
        if part['rotation'] % 180 and ref != 'U3':
            w, d = d, w
        mask = np.outer(overlap(y, cy, d), overlap(x, cx, w))
        if perimeter and ref == "U3":
            # Alternate boundary condition, identical PCB. Put all module heat
            # through the 40 castellations, leaving the exposed pad unsoldered.
            mask.fill(0)
            for i in range(14):
                for side in (-1,1):
                    mask += np.outer(overlap(y,cy+side*8.75,1.5),
                                     overlap(x,cx+8.41-1.27*i,.9))
            for i in range(12):
                mask += np.outer(overlap(y,cy-6.985+1.27*i,.9),
                                 overlap(x,cx-9.35,1.5))
            assert abs(mask.sum() - 40 * 1.5 * .9) < 1e-7
        q += watts * mask / mask.sum()
    return q


def via_cells(step):
    # DOIT land pattern on the KiCad ESP32-S3-WROOM-1U footprint, 12 plated 0.2 mm drills.
    u = parts['U3']
    centers = [(u['x'] - (-2.09 + .70*j), u['y'] + (-2.90 + .70*i))
               for i in range(5) for j in range(5) if (i+j) % 2]
    return tuple(np.floor(np.array(centers).T[::-1] / step).astype(int))


def sheet(heat, h, outer, step=1, perimeter=False):
    # Equal half-thickness sheets coupled by FR-4 and exposed-pad barrels.
    # The average mode reproduces Rev A's one-sheet ideal vertical coupling.
    area = (step * .001)**2
    g = 385 * (15.2 + 35 * outer) * 1e-6 + .30 * .0008
    loss = h * area
    vertical = .30 * area / .0016
    barrel = 385 * np.pi * .0002 * .000020 / .0016
    x = (np.arange(round(BOARD_W / step)) + .5) * step
    y = (np.arange(round(BOARD_H / step)) + .5) * step
    q = sources(heat, x, y, step, perimeter)
    a, dy = modes(len(y))
    b, dx = modes(len(x))
    lam = g * (dy[:, None] + dx) + loss
    # Shut off all lateral copper through the 1 mm USB separation. The
    # cable island has its own two inner planes and no outer fills. Solve
    # the full variable-conductance grid with an insulated homogeneous
    # sheet as a preconditioner, keeping the NumPy-only build.
    xx, yy = np.meshgrid(x, y)
    def inside(points):
        mask = np.zeros_like(xx,dtype=bool)
        for (x0,y0),(x1,y1) in zip(points,points[1:]+points[:1]):
            assert x0 == x1 or y0 == y1
            if x0 == x1:
                mask ^= ((y0 > yy) != (y1 > yy)) & (x0 > xx)
        return mask
    host = inside(usb_f.ISLAND)
    vehicle = inside(usb_f.plane_outline(BOARD_W,BOARD_H))
    assert not np.any(host & vehicle)
    local = np.full_like(q, .30 * .0008)
    local[vehicle] = g
    local[host] += 385 * 15.2e-6
    gh = 2 / (1/local[:, 1:] + 1/local[:, :-1])
    gv = 2 / (1/local[1:] + 1/local[:-1])

    def lateral(t):
        flux = loss*t
        hflow = np.diff(t, axis=1) * gh
        vflow = np.diff(t, axis=0) * gv
        flux[:, 1:] += hflow
        flux[:, :-1] -= hflow
        flux[1:] += vflow
        flux[:-1] -= vflow
        return flux

    def solve(cross, uniform):
        def precondition(r):
            return a.T @ ((a @ r @ b.T) / (lam + 2*uniform)) @ b
        t = np.zeros_like(q)
        r = q/2
        direction = precondition(r)
        rz = np.sum(r*direction)
        for _ in range(300):
            ad = lateral(direction) + 2*cross*direction
            scale = rz / np.sum(direction*ad)
            t += scale * direction
            r -= scale * ad
            if np.max(np.abs(r)) < 1e-12:
                return t
            guess = precondition(r)
            new = np.sum(r*guess)
            direction = guess + (new/rz)*direction
            rz = new
        raise ArithmeticError("Thermal solve failed to converge")

    avg = solve(0, 0)
    diff0 = solve(vertical, vertical)
    cross = np.full_like(q, vertical)
    np.add.at(cross, via_cells(step), barrel)
    diff = solve(cross, vertical)
    top, bottom = avg + diff, avg - diff
    for field, net in [(top, q - cross*(top-bottom)), (bottom, cross*(top-bottom))]:
        assert np.max(np.abs(lateral(field) - net)) < 1e-9
    assert abs((top.sum() + bottom.sum()) * loss - sum(heat.values())) < 1e-8
    assert top.min() >= 0 and bottom.min() >= 0
    row, col = np.unravel_index(top.argmax(), top.shape)
    return dict(h_per_face=h, effective_outer_fraction=outer, mean_rise_K=float(avg.mean()),
                ideal_sheet_peak_K=float(avg.max()), top_peak_without_U3_barrels_K=float((avg+diff0).max()),
                top_peak_K=float(top.max()), bottom_peak_K=float(bottom.max()),
                top_peak_xy_mm=[float(x[col]), float(y[row])])


def run():
    sweep = {}
    thermal = {}
    for case in CASES:
        sweep[case] = [loads(case, v)[0] for v in (7, 9, 12, 14.4, 16, 20)]
        assert all(sweep[case][j]['input_A'] > sweep[case][j+1]['input_A'] for j in (1, 2, 3))
        print(case, '12 V', sweep[case][2])
        if case not in STEADY:
            continue  # Demand only. No assumption that bursts persist.
        _, heat = loads(case, 12)
        thermal[case] = []
        for h in (6, 12, 20):
            for outer in (0, .25):
                t = sheet(heat, h, outer)
                err = abs(sheet(heat, h, outer, .5)['top_peak_K'] - t['top_peak_K'])
                assert err < .25
                t['mesh_peak_delta_K'] = err
                bare = sheet(heat, h, outer, perimeter=True)['top_peak_K']
                fine = sheet(heat, h, outer, .5, perimeter=True)['top_peak_K']
                assert abs(bare - fine) < .5
                t.update(perimeter_only_peak_K=bare, perimeter_mesh_delta_K=abs(bare-fine))
                thermal[case].append(t)
                print(f"  h={h}, outer={outer:.0%}, top rise {t['top_peak_K']:.2f} K")
        peaks = [t['top_peak_K'] for t in thermal[case]]
        assert all(peaks[j] > peaks[j+1] for j in (0, 2, 4))
        assert all(peaks[j] > peaks[j+2] for j in range(4))
    usb = {}
    for case in CASES:
        usb[case], heat = usb_loads(case)
        print(case, 'on USB', usb[case])
        if case == 'live':
            usb_thermal = []
            for h in (6, 12, 20):
                t = sheet(heat, h, 0)
                t['mesh_peak_delta_K'] = abs(sheet(heat, h, 0, .5)['top_peak_K'] - t['top_peak_K'])
                assert t['mesh_peak_delta_K'] < 1.5
                usb_thermal.append(t)
                print(f"  USB live, h={h}, top rise {t['top_peak_K']:.2f} K at {t['top_peak_xy_mm']}")
    assert usb['live']['within_U15_rating'] and usb['live']['within_500mA_port']
    assert not usb['write']['within_500mA_port'] and not usb['write_peak']['within_U15_rating']
    assert not usb['stress']['within_500mA_port']
    assert not usb['rf_peak']['within_U15_rating']
    corners = {}
    # Combine the 25°C, 2 A Vf limit with pessimistic power-path resistances
    # as a sensitivity only. Neither a simultaneous corner nor a cold guarantee.
    for label, drop, fuse, switch in [('high_drop',1.1,.065,.25),('cold_probe',1.3,.065,.25)]:
        corners[label],_ = loads('rf_plus_card',9,drop,fuse,switch)
        assert corners[label]['vehicle_V'] > 8.25
    assert all('state' in sweep[k][i] for k in CASES for i in (0, -1))

    def rounded(v):
        if isinstance(v, float):
            return round(v, 6)
        if isinstance(v, list):
            return [rounded(i) for i in v]
        if isinstance(v, dict):
            return {k: rounded(x) for k, x in v.items()}
        return v
    data = rounded(dict(dc=sweep, low_voltage_sensitivity=corners, loss_of_supply=loss_of_supply(),
                       steady_state_12V=thermal, usb_only=usb,
                       usb_live_steady_state=usb_thermal))
    (ROOT / 'review' / 'load-screen.json').write_text(json.dumps(data, indent=2) + '\n')


if __name__ == '__main__':
    run()
