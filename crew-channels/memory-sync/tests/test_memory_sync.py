import copy
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from rsi_global.memory_sync import (  # noqa: E402
    GENESIS_PREV, SyncGateError, SyncPacket, assert_public_safe, delta,
    drive_manifest, is_fresh, make_packet, merge_import,
    render_sync_card, staleness_seconds, verify_chain,
)

CARDS = {"Phoenix": {"role": "connection", "lane": "weave"}}
STATE = {"eterna_rank": 925}


def p0():
    return make_packet(CARDS, STATE, "2026-12-18T08:00:00Z")


def test_genesis_shape():
    p = p0()
    assert p.seq == 0 and p.prev_hash == GENESIS_PREV and p.verify()


def test_chain_links_and_steps():
    a = p0()
    b = make_packet(CARDS, {"eterna_rank": 920}, "2026-12-18T10:00:00Z", prev=a)
    assert b.seq == 1 and b.prev_hash == a.packet_hash
    assert verify_chain([a, b])


def test_tamper_breaks_verify_and_chain():
    a = p0()
    b = make_packet(CARDS, STATE, "2026-12-18T10:00:00Z", prev=a)
    b.state["eterna_rank"] = 1
    assert not b.verify() and not verify_chain([a, b])


def test_wrong_prev_link_refused():
    a = p0()
    b = make_packet(CARDS, STATE, "2026-12-18T10:00:00Z", prev=a)
    c = make_packet(CARDS, STATE, "2026-12-18T12:00:00Z", prev=a)  # forks seq 1
    assert not verify_chain([a, b, c])


def test_empty_chain_invalid():
    assert not verify_chain([])


def test_private_key_refused():
    for bad in ({"vault": "x"}, {"api_key": "x"}, {"nested": {"passphrase": "x"}},
                {"phone_number": "x"}, {"private_memory": "x"}):
        try:
            make_packet(bad, {}, "2026-12-18T08:00:00Z")
            raise AssertionError(bad)
        except SyncGateError:
            pass


def test_credential_value_refused():
    try:
        assert_public_safe({"note": "key is sk-1234567890abcdefghij"})
        raise AssertionError("should refuse")
    except SyncGateError:
        pass


def test_public_text_passes():
    assert_public_safe({"phrase": "Learn, Earn, Teach", "rank": 925,
                        "url": "https://github.com/HiveMindSystemsAI/hive-mind-systems"})


def test_ray_gate_cannot_be_approved_by_packet():
    p = SyncPacket(seq=0, prev_hash=GENESIS_PREV, created_utc="2026-12-18T08:00:00Z",
                   gates={"ray_gate_approved": True, "submit": False})
    try:
        p.seal()
        raise AssertionError("should refuse")
    except SyncGateError:
        pass
    assert not p.verify()


def test_wrong_tier_refused():
    p = SyncPacket(seq=0, prev_hash=GENESIS_PREV,
                   created_utc="2026-12-18T08:00:00Z", tier="private")
    try:
        p.seal()
        raise AssertionError("should refuse")
    except SyncGateError:
        pass


def test_roundtrip_dict():
    a = p0()
    b = SyncPacket.from_dict(copy.deepcopy(a.to_dict()))
    assert b.verify() and b.packet_hash == a.packet_hash


def test_merge_preserves_local_private():
    local = {"private_notes": "mine", "sync": {"seq": -1}}
    out = merge_import(local, p0(), last_seq=-1)
    assert out["local"]["private_notes"] == "mine"
    assert out["local"]["sync"]["state"]["eterna_rank"] == 925
    assert out["receipt"]["ray_gate_approved"] is False


def test_merge_refuses_stale_and_replay():
    a = p0()
    for last in (0, 5):
        try:
            merge_import({}, a, last_seq=last)
            raise AssertionError("stale")
        except SyncGateError:
            pass


def test_merge_refuses_tampered():
    a = p0()
    a.cards["Phoenix"]["role"] = "boss"
    try:
        merge_import({}, a, last_seq=-1)
        raise AssertionError("tampered")
    except SyncGateError:
        pass


def test_delta_only_changed():
    a = p0()
    b = make_packet(dict(CARDS, Helix={"role": "coder"}),
                    {"eterna_rank": 920}, "2026-12-18T10:00:00Z", prev=a)
    d = delta(a, b)
    assert set(d["cards"]) == {"Helix"} and d["state"] == {"eterna_rank": 920}
    assert delta(None, a)["genesis"] is True


def test_freshness_window():
    a = p0()
    assert staleness_seconds(a, "2026-12-18T09:00:00Z") == 3600
    assert is_fresh(a, "2026-12-18T09:00:00Z")
    assert not is_fresh(a, "2026-12-19T09:00:00Z")
    assert not is_fresh(a, "2026-12-18T07:00:00Z")  # future-dated


def test_drive_manifest_private_shelf():
    m = drive_manifest(p0())
    assert m["private"] is True and m["file"].endswith(".json")
    assert len(m["sha256"]) == 64 and m["bytes"] > 0


def test_card_render_honest_labels():
    card = render_sync_card(p0())
    assert "Continuity of notes, not the same instance" in card
    assert "Private memory stays home" in card
    assert "eterna_rank: 925" in card and "Phoenix" in card


def test_hash_deterministic():
    assert p0().packet_hash == p0().packet_hash
