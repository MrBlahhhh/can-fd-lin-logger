"""Original Ryan 3D Printing & Design shield on the rear legend only."""
from hashlib import sha256
from pathlib import Path

import pcbnew as k

LIBRARY = Path(__file__).resolve().parents[1] / "LoggerEdge.pretty"
# PressureNode.pretty, same normalized checksum as the owner's pressure-node audit.
SHA256 = "9f45d6ae9c5365b9f4fc2f049410ae27f973b00c3ec65ba513dd1a6a67840aac"


def _source():
    path = LIBRARY / "Logo_Ryan.kicad_mod"
    if sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest() != SHA256:
        raise ValueError("Expected the original Ryan shield footprint")
    return k.FootprintLoad(str(LIBRARY), "Logo_Ryan")


def place(board, x, y):
    """Use the pressure node's rear orientation and the original artwork origin, in mm."""
    if board.FindFootprintByReference("LOGO1"):
        raise ValueError("LOGO1 already placed")
    fp = _source()
    fp.SetFPID(k.LIB_ID("LoggerEdge", "Logo_Ryan"))
    fp.SetReference("LOGO1")
    fp.SetValue("Ryan logo")
    fp.Reference().SetVisible(False)
    fp.Value().SetVisible(False)
    fp.SetBoardOnly(True)
    fp.SetExcludedFromBOM(True)
    fp.SetExcludedFromPosFiles(True)
    fp.SetPosition(k.VECTOR2I(k.FromMM(x), k.FromMM(y)))
    board.Add(fp)
    fp.Flip(fp.GetPosition(), k.FLIP_DIRECTION_LEFT_RIGHT)
    return fp


def verify(board):
    """Check the saved artwork polygon by polygon, independent of placement."""
    fp, = [f for f in board.GetFootprints()
           if f.GetReference() == "LOGO1" or f.GetFPIDAsString().endswith(":Logo_Ryan")]
    assert fp.GetReference() == "LOGO1" and fp.GetFPIDAsString() == "LoggerEdge:Logo_Ryan"
    assert fp.IsBoardOnly() and fp.IsExcludedFromPosFiles() and fp.IsExcludedFromBOM()
    assert fp.GetLayer() == k.B_Cu and fp.GetPadCount() == 0
    assert not fp.Reference().IsVisible() and not fp.Value().IsVisible()
    origin = fp.GetPosition()
    ink = list(fp.GraphicalItems())
    assert len(ink) == 58
    assert all(s.GetLayer() == k.B_SilkS and s.IsSolidFill() and not s.GetWidth() for s in ink)
    source = _source()
    expected = sorted([(-p.x, p.y) for p in s.GetPolyPoints()] for s in source.GraphicalItems())
    actual = sorted([(p.x-origin.x, p.y-origin.y) for p in s.GetPolyPoints()] for s in ink)
    assert actual == expected, "Ryan shield geometry or orientation changed"
