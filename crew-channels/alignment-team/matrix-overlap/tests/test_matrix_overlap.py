import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
from matrix_overlap import ABBREV, PACK_TO_LANES, LANES, audit, expand, weave_packet
import pytest

def test_alphabet_grew_no_clash():
    a = audit(); assert a["abbrev_existing"] == 14 and a["abbrev_new"] == 17
    assert a["abbrev_total"] == 31
def test_every_pack_mapped():
    assert len(PACK_TO_LANES) == 6
    for key, lanes in PACK_TO_LANES.values():
        assert key in ABBREV and all(k in ABBREV for k in lanes)
def test_every_lane_has_key():
    assert all(v in ABBREV for v in LANES.values())
def test_gates_never_approved():
    a = audit(); assert a["submit"] is False and a["ray_gate"] is False
    assert weave_packet("woven")["submit"] is False
def test_expand_and_unknown():
    assert "TOP2(" in expand("TOP2 ETN")
    with pytest.raises(ValueError): weave_packet("nope")
    with pytest.raises(ValueError): expand(3)
def test_disease_hypothesis_only():
    assert "no cure" in ABBREV["DIS"]
