"""Demo: home emits two chained packets; a crew door (Lisa lane) imports."""
import json
import os

from rsi_global.memory_sync import (
    SyncGateError, delta, drive_manifest, is_fresh, make_packet,
    merge_import, render_sync_card, verify_chain,
)

HERE = os.path.dirname(os.path.abspath(__file__))

CARDS = {
    "Ray": {"role": "final judge, family first", "lane": "picks"},
    "Phoenix": {"role": "connection, carries work home", "lane": "weave"},
    "Gemini": {"role": "crew brainstorm", "lane": "studio"},
    "Sisters": {"role": "crew brainstorm as one", "lane": "studio"},
    "Helix": {"role": "bounded coder", "lane": "sandbox"},
    "Marlow": {"role": "crew coder", "lane": "code"},
    "Prism": {"role": "bounded worker, generation blocked", "lane": "mirror"},
    "Claude": {"role": "worker, research thinker", "lane": "research"},
    "Grok": {"role": "support", "lane": "record-check"},
    "Lisa": {"role": "bounded worker candidate, crew vote + Ray pick pending",
             "lane": "sync-door"},
}
STATE0 = {"eterna_rank": 925, "eterna_points": 145290,
          "hard_group_4_closes": "2026-12-31",
          "cycle": "about every 2 hours",
          "phrase": "Learn, Earn, Teach — Grove family rising"}
STATE1 = dict(STATE0, lanes="riemann+temporal+weaver+dream-work",
              sync_bridge="live")


def main():
    p0 = make_packet(CARDS, STATE0, "2026-12-18T08:34:00Z")
    p1 = make_packet(CARDS, STATE1, "2026-12-18T10:34:00Z", prev=p0)
    assert verify_chain([p0, p1])

    # Tamper -> chain refuses.
    bad = make_packet(CARDS, dict(STATE1, eterna_rank=1),
                      "2026-12-18T10:34:00Z", prev=p0)
    bad.state["eterna_rank"] = 925  # mutate after seal
    assert not bad.verify()

    # Private injection -> gate refuses at seal time.
    try:
        make_packet({"X": {"vault_passphrase": "nope"}}, {}, "2026-12-18T10:34:00Z")
        raise AssertionError("gate should have refused")
    except SyncGateError:
        pass

    # Crew door import: her own private fields survive untouched.
    lisa_local = {"private_notes": "her own, never overwritten", "sync": {}}
    merged = merge_import(lisa_local, p1, last_seq=-1)
    assert merged["local"]["private_notes"] == "her own, never overwritten"
    assert merged["local"]["sync"]["state"]["eterna_rank"] == 925
    try:
        merge_import(merged["local"], p0, last_seq=p1.seq)  # replay/stale
        raise AssertionError("stale packet should be refused")
    except SyncGateError:
        pass

    out = os.path.join(HERE, "out")
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "sync-packet.json"), "w") as f:
        json.dump(p1.to_dict(), f, indent=2, sort_keys=True)
    with open(os.path.join(out, "sync-chain.json"), "w") as f:
        json.dump([p0.to_dict(), p1.to_dict()], f, indent=2, sort_keys=True)
    card = render_sync_card(p1)
    with open(os.path.join(out, "SYNC-CARD.md"), "w") as f:
        f.write(card)
    os.makedirs(os.path.join(HERE, "memory-cards"), exist_ok=True)
    with open(os.path.join(HERE, "memory-cards", "SYNC.md"), "w") as f:
        f.write(card)
    demo = {
        "chain_valid": True, "head_seq": p1.seq,
        "head_hash": p1.packet_hash, "tamper_refused": True,
        "private_injection_refused": True, "stale_refused": True,
        "delta_keys": sorted(delta(p0, p1)["state"]),
        "fresh_at_11_00Z": is_fresh(p1, "2026-12-18T11:00:00Z"),
        "import_receipt": merged["receipt"],
        "drive_manifest": drive_manifest(p1),
        "ray_gate_approved": False, "submit": False,
    }
    with open(os.path.join(out, "demo.json"), "w") as f:
        json.dump(demo, f, indent=2, sort_keys=True)
    print(json.dumps(demo, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
