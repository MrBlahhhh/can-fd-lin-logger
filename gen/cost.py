"""Reprice Rev I offline from the dated, public catalog snapshots. See review/COST.md."""
import argparse
import csv
from decimal import Decimal as D, ROUND_HALF_UP
from io import StringIO
from pathlib import Path

from design import BOARD_H, BOARD_W, PARTS

REVIEW = Path(__file__).resolve().parents[1] / "review"
PREFIX = "parts-estimate-rev-i-"
QUANTITIES = (2, 3, 5, 10)
# Scale Rev H's bare-board allowances by 80/64. Get a quote including rails.
BARE = {5: D("39.38"), 10: D("47.50")}
# U3 can be omitted for local assembly. J7 and the oscillators still limit reflow.
# The additional U14 omission is only a sensitivity calculation.
OPTIONS = tuple((tier, omit) for omit in ((), ("U3",), ("U3", "U14"))
                for tier in ("Standard", "Economic"))
SELF_FIT_JOINTS = {"U3": 41, "U14": 16}


def read(suffix):
    with (REVIEW / (PREFIX + suffix + ".csv")).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def cents(x):
    return f'{x.quantize(D("0.01"), rounding=ROUND_HALF_UP):.2f}'


def quote_line(row, n):
    needed = n * int(row["Each"])
    step = int(row.get("Increment", 1))
    # JLC's fixed placement loss is per loaded code. Loose orders have a cut quantity.
    qty = max(int(row["Minimum"]), needed + int(row.get("Loss", 0)))
    qty = ((qty + step - 1) // step) * step
    breaks = (s.split(":") for s in row["USD by threshold"].split())
    price = max((int(at), D(price)) for at, price in breaks if int(at) <= qty)[1]
    if qty > int(row["Catalog stock"]):
        raise ValueError(f'{row["Catalog model"]} needs {qty}, stock {row["Catalog stock"]}')
    return qty, price, price * qty


def validate(factory, loose):
    fit = {p["ref"]: p for p in PARTS if not p["dnp"] and p["mpn"] != "PCB pad"}
    refs = {}
    for row in factory:
        names = row["References"].split()
        assert len(names) == int(row["Each"])
        for ref in names:
            p = fit[ref]
            assert ref not in refs
            assert (p["mpn"], p["footprint"]) == (row["Design specification"], row["Footprint"]), ref
            refs[ref] = row
    assert len({r["JLC code"] for r in factory}) == len(factory)
    assert set(refs) == set(fit)
    with (REVIEW / "bom.csv").open(encoding="utf-8", newline="") as f:
        fitted_bom = {ref: row for row in csv.DictReader(f) if row["Fit"] == "fit"
                      for ref in row["References"].split()}
    assert set(fitted_bom) == set(fit), "Regenerate the routed BOM first"
    for ref, row in fitted_bom.items():
        assert row["Manufacturer part or specification"] == refs[ref]["Design specification"], ref
        assert row["Footprint"] == refs[ref]["Footprint"], ref
    candidates = {}
    for row in read("alternatives"):
        candidates.setdefault(row["Baseline code"], set()).add(row["Candidate code"])
    required = {r["JLC code"] for r in factory} | {r["LCSC code"] for r in loose if r["Group"] == "Spring"}
    assert required == set(candidates)
    for code in required:
        assert len(candidates[code] - {code}) >= 3, code
    for row in loose:
        if row["Group"] in SELF_FIT_JOINTS:
            assert row["LCSC code"] == refs[row["Group"]]["JLC code"]
            assert row["Group"] == refs[row["Group"]]["References"]
            assert len(fit[row["Group"]]["pins"]) == SELF_FIT_JOINTS[row["Group"]]
    assert {r["Group"] for r in loose} == set(SELF_FIT_JOINTS) | {"Spring", "Screw"}
    for group in ("Spring", "Screw"):
        assert sum(int(r["Each"]) for r in loose if r["Group"] == group) == 5
    # Count physical joints, not paste apertures, thermal vias or logical pins.
    # The two pushbuttons each have four lands for two contacts. J6 has four
    # shared pairs of power/return pin numbers and four hand-soldered shell tabs.
    # J7 has four separate shield lands. C15 is a two-lead radial capacitor.
    assert len(fit["J6"]["pins"]) == 17 and len(fit["J7"]["pins"]) == 11
    assert refs["C15"]["Mount"] == "THT" and refs["J7"]["Mount"] == "SMT"
    assert all(len(fit[s]["pins"]) == 2 for s in ("SW1", "SW2"))
    smt = sum(len(fit[r]["pins"]) for r in refs if refs[r]["Mount"] == "SMT") + 4 + 3 - 4 - 1
    hand = sum(len(fit[r]["pins"]) for r in refs if refs[r]["Mount"] == "THT") + 4
    assert (smt, hand) == (499, 35), "Recount physical pads after design changes"
    return smt, hand


def estimate(factory, loose, joints, n, tier, omit):
    rows = [r for r in factory if r["References"] not in omit]
    standard = tier == "Standard"
    assert standard or all(r["Tier"] == "Both" for r in rows)
    feeders = sum(r["Mount"] == "SMT" and (standard or r["Library"] == "Extended") for r in rows)
    xray = n * sum(int(r["Each"]) for r in rows if r["X-ray"] == "yes")
    assert xray <= 10
    smt = joints[0] - sum(SELF_FIT_JOINTS[ref] for ref in omit)
    hand = joints[1]
    fee = D("1.53" if standard else "3.07") * feeders
    # Hand-solder and placement review fees apply once per assembly order.
    fixed = fee + D("3.58") + D("0.45")
    fixed += D("25.56") + D("8.21") + D("0.50") if standard else D("8.18") + D("1.53")
    labor = n * (smt * D("0.0016") + hand * D("0.0164"))
    packing_area = D("0.00003") * BOARD_W * BOARD_H / 100 * n if standard else D(0)
    inspection = D("1.64") * xray
    parts = sum(quote_line(r, n)[2] for r in rows)
    bare = max(5, n)
    jlc = BARE[bare] + parts + fixed + labor + inspection + packing_area
    extra = sum((quote_line(r, n)[2] for r in loose if r["Group"] in omit), D(0))
    subtotal = jlc + extra
    out = {"Assembled": n, "Bare boards": bare, "Tier": tier, "Fit at home": " ".join(omit) or "None",
           "Process": "Within published part limits" if standard else "Runs up to 10 C over U3 and J7 peak limits",
           "Feeders": feeders, "Feeder USD": cents(fee), "Order fees incl feeders USD": cents(fixed),
           "Bare USD": cents(BARE[bare]), "JLC parts USD": cents(parts), "Solder USD": cents(labor),
           "X-ray USD": cents(inspection), "Area packing USD": cents(packing_area),
           "JLC total USD": cents(jlc), "Loose components USD": cents(extra), "Before plugs USD": cents(subtotal)}
    for group in ("Spring", "Screw"):
        plugs = sum(quote_line(r, n)[2] for r in loose if r["Group"] == group)
        out[group + " plugs USD"] = cents(plugs)
        out[group + " total USD"] = cents(subtotal + plugs)
        out[group + " each USD"] = cents((subtotal + plugs) / n)
    return out


def report(name, rows, write):
    path = REVIEW / (PREFIX + name + ".csv")
    buf = StringIO()
    writer = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    if write:
        path.write_text(buf.getvalue(), encoding="utf-8", newline="\n")
    elif not path.exists() or path.read_text(encoding="utf-8") != buf.getvalue():
        raise SystemExit(f"Stale {path.name}. Review the inputs and run with --write.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="refresh batch and purchase-quantity reports")
    args = parser.parse_args()
    factory, loose = read("20261228"), read("loose")
    joints = validate(factory, loose)
    quantities = []
    for row in factory + loose:
        line = {"Source": row.get("Group", "JLC"), "Code": row.get("JLC code") or row["LCSC code"],
                "Each": row["Each"], "Stock": row["Catalog stock"]}
        for n in QUANTITIES:
            qty, _, usd = quote_line(row, n)
            line[f"{n} boards qty"] = qty
            line[f"{n} boards USD"] = f"{usd:.4f}"
        quantities.append(line)
    batches = [estimate(factory, loose, joints, n, tier, omit)
               for n in QUANTITIES for tier, omit in OPTIONS]
    report("quantities", quantities, args.write)
    report("batches", batches, args.write)
    print(f"{len(factory)} codes, {sum(int(r['Each']) for r in factory)} placements, "
          f"{joints[0]} SMT and {joints[1]} manual joints per full board.")
    print("Qty  Tier       Fit at home      JLC  Loose parts   With spring plugs    Each")
    for r in batches:
        print(f"{r['Assembled']:3}  {r['Tier']:10} {r['Fit at home']:12} {r['JLC total USD']:>7} "
              f"{r['Loose components USD']:>11} {r['Spring total USD']:>18} {r['Spring each USD']:>8}")


if __name__ == "__main__":
    main()
