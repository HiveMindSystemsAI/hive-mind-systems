"""Demo: one durable Eterna-cycle workflow with a crash, replay, retry,
idempotent duplicate, Ray parking, quorum join, and Continue-As-New.
Simulation only: no Eterna submission, exact gate unchanged, submit=False.
"""
import json
import os

from rsi_global.durable import (
    DurableWorkflow, RetryPolicy, continue_as_new_threshold, family_lanes,
    pathway_score, quorum_join,
)


def main():
    wf = DurableWorkflow("eterna-cycle")
    wf.state["rank"] = 925

    def flaky_lane(attempt):
        if attempt < 3:
            raise ConnectionError("solver lane down (simulated)")
        return {"lane": "anti-tie", "candidates": 0, "note": "floors stand"}

    result = wf.activity("solve:hard-labs", flaky_lane,
                         policy=RetryPolicy(max_attempts=5),
                         value=50.0, cost=1.0)
    duplicate = wf.activity("solve:hard-labs", lambda a: {"reran": True})
    assert duplicate == result, "idempotency broken"

    # crash + replay: rebuild counters from history alone
    counts = wf.history.replay(
        lambda s, e: {**s, e.kind: s.get(e.kind, 0) + 1}, {})

    parked = wf.wait_for_ray("next_exact_submit")
    wf.signal("ray_approve", {"step": "next_exact_submit"})
    rejected = wf.update("post_results", tags=["publish"])
    wf.timer(7200)  # durable 2h cycle timer, logical clock

    lanes = family_lanes({"Phoenix": 0.9, "Helix": 0.85, "Prism": 0.7,
                          "Gemini": 0.75, "Marlow": 0.6})
    quorum = quorum_join(lanes)
    score = pathway_score(0.8, 10, 1, 1, 0.5, 0.5,
                          verified_history=len(wf.history.events),
                          tags=["solve"])
    threshold = continue_as_new_threshold(compact_cost=5000, replay_unit=0.1)
    nxt = wf.continue_as_new(threshold=5)

    out = {
        "workflow": wf.name, "activity_result": result,
        "duplicate_was_idempotent": duplicate == result,
        "history_events": len(wf.history.events),
        "history_verified": wf.history.verify(),
        "replay_counts": counts, "parked": parked,
        "resumed_after_ray_signal": not wf.parked_for_ray,
        "gated_update": rejected, "logical_clock_s": wf.clock,
        "quorum": quorum, "pathway": score,
        "continue_as_new_threshold_formula": threshold,
        "continued": nxt is not None,
        "continued_history_verified": nxt.history.verify() if nxt else None,
        "ray_gate_approved": False, "submit": False,
        "note": "simulation; exact unique-green gate unchanged; nothing submitted",
    }
    os.makedirs("out", exist_ok=True)
    with open("out/demo.json", "w") as f:
        json.dump(out, f, indent=2)
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
