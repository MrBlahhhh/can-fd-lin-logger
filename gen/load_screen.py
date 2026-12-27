"""Rev E DC demand and board heat spreading. Assumptions in review/THERMAL.md."""
from functools import lru_cache
import json
from pathlib import Path

import numpy as np

from design import BOARD_H, BOARD_W, PARTS
from input_screen import CASES, CONTROLLER_A, CONTROLLERS, ETA3, ETA5, TRANSCEIVERS, check_can_rails

ROOT = Path(__file__).resolve().parents[1]
parts = {p["ref"]: p for p in PARTS}
assert parts['F1']['mpn'] == '0468002.NRHF'
assert parts['U13']['mpn'] == 'TPS26600PWPR' and parts['R22']['value'] == '10k'
assert parts['U3']['footprint'] == 'RF_Module:ESP32-S3-WROOM-1U'
assert parts['U3']['pins']['41'] == 'GND' and parts['U3']['rotation'] == -90
for ref, model, out in [('U1', 'K7805-1000R3', 'V5'), ('U2', 'K7803-2000R3', 'V3V3')]:
    assert parts[ref]['mpn'] == model
    assert list(parts[ref]['pins'].values()) == ['VIN_PROTECTED', 'GND', out]
check_can_rails(parts)
assert all(parts[ref]['rotation'] % 180 == 90 for ref in (*TRANSCEIVERS, *CONTROLLERS))
fuse_ohm, switch_ohm = .0325, .150
input_limit = 1.2  # Nominal A, R22 = 10 kΩ. See input_screen.py for tolerances.
bias_a = .00055  # TPS26600 plus an allowance for bias networks


def loads(case, vin):
    # Steady nominal window only. No prediction of hysteresis or fault recovery.
    if not (8.22 < vin < 18.09):
        return dict(input_V=vin, state='outside nominal start window'), {}
    load = CASES[case]
    i3, i5 = load.rails()
    w3, w5 = 3.3 * i3, 5 * i5
    load_w = w3 / ETA3 + w5 / ETA5
    current = 0
    for _ in range(20):
        fused = vin - fuse_ohm * current
        protected = fused - switch_ohm * (current - bias_a)
        current = load_w / protected + load.lin + bias_a
    assert 8.22 < fused < 18.09 and 8 <= protected <= 36  # U1 is rated from 8 V.
    assert current < input_limit and i3 <= 2 and i5 <= 1
    heat = dict(U1=w5 * (1 / ETA5 - 1), U2=w3 * (1 / ETA3 - 1),
                U3=3.3 * load.esp, J7=3.3 * load.sd, U8=protected * load.lin,
                F1=current**2 * fuse_ohm,
                U13=(current - bias_a)**2 * switch_ohm + fused * bias_a)
    for ref in TRANSCEIVERS:
        heat[ref] = 3.3 * load.can_vio + 5 * load.can_vcc
    for ref in CONTROLLERS:
        heat[ref] = 3.3 * CONTROLLER_A
    for ref in ('R1', 'D3', 'R4', 'D4'):  # LEDs, pull-ups and other small loads.
        heat[ref] = 3.3 * load.aux / 4
    assert abs(sum(heat.values()) - vin * current) < 1e-9
    result = dict(input_V=vin, protected_V=protected, input_A=current,
                  rail3_A=i3, rail5_A=i5, input_W=vin * current,
                  rail3_nominal_margin_A=2-i3, rail5_nominal_margin_A=1-i5,
                  nominal_input_margin_A=input_limit-current)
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
    sizes = {'U3': (19, 18), 'J7': (14, 14), 'U13': (6, 6), 'F1': (4, 2),
             'U1': (12, 8), 'U2': (12, 9), 'U8': (5, 5),
             **dict.fromkeys(TRANSCEIVERS, (4.9, 3.9)), **dict.fromkeys(CONTROLLERS, (8.7, 3.9))}

    def overlap(v, center, size):
        z = v - center
        return np.maximum(0, np.minimum(z + step/2, size/2) - np.maximum(z - step/2, -size/2))

    for ref, watts in heat.items():
        part = parts[ref]
        cx = part['x'] + (2.54 if ref in ('U1', 'U2') else 0)
        cy = part['y']
        w, d = sizes.get(ref, (3, 3))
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
    # Pad 41 of KiCad ESP32-S3-WROOM-1U, 12 plated 0.2 mm drills.
    u = parts['U3']
    centers = [(u['x'] - (-2.09 + .70*j), u['y'] + (-2.90 + .70*i))
               for i in range(5) for j in range(5) if (i+j) % 2]
    return tuple(np.floor(np.array(centers).T[::-1] / step).astype(int))


def sheet(heat, h, outer, step=1, perimeter=False):
    # Equal half-thickness sheets coupled by FR-4 and exposed-pad barrels.
    # The average mode reproduces Rev A's one-sheet ideal vertical coupling.
    area = (step * .001)**2
    g = 385 * (17.5 + 35 * outer) * 1e-6 + .30 * .0008
    loss = h * area
    vertical = .30 * area / .0016
    barrel = 385 * np.pi * .0002 * .000020 / .0016
    x = (np.arange(round(BOARD_W / step)) + .5) * step
    y = (np.arange(round(BOARD_H / step)) + .5) * step
    q = sources(heat, x, y, step, perimeter)
    a, dy = modes(len(y))
    b, dx = modes(len(x))
    lam = g * (dy[:, None] + dx) + loss
    rhs = a @ (q/2) @ b.T
    avg = a.T @ (rhs / lam) @ b
    diff_inv = 1 / (lam + 2 * vertical)
    diff0 = a.T @ (rhs * diff_inv) @ b
    # Rank-12 correction for local cross-plane conductance. Multiple barrels
    # assigned to the same cell on the coarse grid act in parallel.
    iy, ix = via_cells(step)
    basis = np.einsum('ki,ji->ikj', a[:, iy], b[:, ix]).reshape(len(ix), -1)
    matrix = (basis * diff_inv.ravel()) @ basis.T + np.eye(len(ix)) / (2 * barrel)
    via_w = np.linalg.solve(matrix, diff0[iy, ix])
    diff = a.T @ ((rhs - (via_w @ basis).reshape(q.shape)) * diff_inv) @ b
    top, bottom = avg + diff, avg - diff

    # Independently check the two real-space node equations and energy balance.
    cross = np.full(q.shape, vertical)
    np.add.at(cross, (iy, ix), barrel)
    for field, net in [(top, q - cross*(top-bottom)), (bottom, cross*(top-bottom))]:
        pad = np.pad(field, 1, mode='edge')
        lap = 4*field - pad[2:, 1:-1] - pad[:-2, 1:-1] - pad[1:-1, 2:] - pad[1:-1, :-2]
        assert np.max(np.abs(g * lap + loss * field - net)) < 1e-9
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
        if case == 'large_card_burst':
            continue  # Demand sensitivity, no assumption about pulse duration.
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
    assert 1 < sweep['large_card_burst'][2]['rail3_A'] < 2
    assert all('state' in sweep[k][i] for k in CASES for i in (0, -1))

    def rounded(v):
        if isinstance(v, float):
            return round(v, 6)
        if isinstance(v, list):
            return [rounded(i) for i in v]
        if isinstance(v, dict):
            return {k: rounded(x) for k, x in v.items()}
        return v
    data = rounded(dict(dc=sweep, steady_state_12V=thermal))
    (ROOT / 'review' / 'load-screen.json').write_text(json.dumps(data, indent=2) + '\n')


if __name__ == '__main__':
    run()
