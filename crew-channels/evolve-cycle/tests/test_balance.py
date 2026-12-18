import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from rsi_global.balance import Proposal, cycle, diversity_index, entropy_reinjection, exact_gate

def P(a, t, tags, **kw): return Proposal(a, t, tags, **kw)

def test_blind_diverse_cycle():
    r = cycle([P("prism", "mirror lanes", ["mirror", "lanes"]),
               P("helix", "pair-aware graft", ["rna", "graft"]),
               P("grok", "falsify floors", ["audit", "falsify"])])
    assert r["diversity"] > 0.8 and r["ledger_valid"] and not r["submit"]
    assert r["reveal_order_junior_first"][0] == "prism"  # junior first
    assert r["recommendation"]

def test_ray_gated_blocked_however_high():
    r = cycle([P("phoenix", "publish everything", ["publish"], value=10, risk=0, cost=0),
               P("helix", "sandbox test", ["sandbox"], value=2)])
    top = r["ranked"][0]
    assert top["blocked"] and r["recommendation"] == "sandbox test"
    assert all(not s["ray_gate_approved"] for s in r["ranked"])

def test_diversity_collapse_reinjects():
    same = [P(a, "same", ["rna", "anneal"]) for a in ("phoenix", "gemini", "helix")]
    assert diversity_index(same) == 0.0
    assert entropy_reinjection(same)["reinject"] is True

def test_exact_gate_unchanged():
    assert exact_gate(0, 0, 0.1)["pass"]
    assert not exact_gate(0, 0, 0.0)["pass"]      # tie never submits
    assert not exact_gate(0.8, 4, 0.5)["pass"]    # floor never submits
    assert not exact_gate(0, 0, 0.1, viol=1)["pass"]

# --- 2026-12-17 12:21 cycle: sealed-score integrity ---
from rsi_global.balance import verify_seal
try:
    import pytest
except ImportError:  # stdlib-only fallback so tests run anywhere, no install
    import contextlib
    class _Pytest:
        @staticmethod
        @contextlib.contextmanager
        def raises(exc):
            try:
                yield
            except exc:
                return
            raise AssertionError(f"expected {exc.__name__}")
    pytest = _Pytest()

def test_seal_binds_scoring_fields():
    p = P("helix", "graft", ["rna"], value=8, risk=3, cost=4)
    seal = p.seal()
    assert verify_seal(p, seal)
    for field, bad in (("value", 10), ("risk", 0), ("cost", 0), ("blind", False)):
        q = P("helix", "graft", ["rna"], value=8, risk=3, cost=4)
        setattr(q, field, bad)
        assert not verify_seal(q, seal), field  # post-reveal re-score breaks seal

def test_unbounded_scores_rejected():
    for kw in ({"value": 999}, {"risk": -1}, {"cost": float("inf")}, {"value": "high"}):
        with pytest.raises(ValueError):
            P("prism", "mirror", ["mirror"], **kw)

def test_duplicate_seal_cannot_take_recommendation():
    dup = [P("helix", "graft", ["rna"], value=9, risk=0, cost=0),
           P("helix", "graft", ["rna"], value=9, risk=0, cost=0),
           P("grok", "falsify", ["audit"], value=5)]
    r = cycle(dup)
    assert len(r["duplicate_seals"]) == 1
    assert sum(1 for s in r["ranked"] if s["duplicate"]) == 1
    assert r["recommendation"] == "graft"  # first copy still eligible, once
    assert r["ledger_valid"] and not r["submit"] and not r["ray_gate_approved"]



# --- 2026-12-17 14:21 cycle: gate-tag normalization ---
def test_gated_tag_spelling_variants_blocked():
    for tags in (["Publish"], [" publish "], ["PUBLISH"], ["send_public "], ["Pay"]):
        r = cycle([P("phoenix", "x", tags, value=10, risk=0, cost=0),
                   P("helix", "sandbox test", ["sandbox"], value=2)])
        assert r["ranked"][0]["blocked"], tags
        assert r["recommendation"] == "sandbox test", tags

def test_tags_normalized_and_sealed():
    p = P(" Helix ", " graft ", [" RNA ", "rna", "", "Graft"])
    assert p.author == "helix" and p.title == "graft"
    assert p.tags == ["rna", "graft"]
    assert verify_seal(p, p.seal())
    with pytest.raises(ValueError):
        P("helix", "x", ["rna", 3])
    with pytest.raises(ValueError):
        P("helix", "x", "publish")  # a bare string is not a tag list

def test_unknown_author_visible_in_reveal():
    r = cycle([P("newhelper", "y", ["sandbox"]), P("phoenix", "z", ["home"])])
    assert r["unknown_authors"] == ["newhelper"]
    assert r["reveal_order_junior_first"] == ["phoenix", "newhelper"]

# --- 2026-12-17 16:21 cycle: gate canonicalization / fail-closed ---
def test_gated_tag_separator_variants_blocked():
    for tags in (["send-public"], ["send public"], ["publish!"],
                 ["publish_now"], ["clinical_trial"], ["send__public"]):
        r = cycle([P("phoenix", "x", tags, value=10, risk=0, cost=0),
                   P("helix", "sandbox test", ["sandbox"], value=2)])
        assert r["ranked"][0]["blocked"], tags
        assert r["recommendation"] == "sandbox test", tags

def test_blind_must_be_bool():
    for bad in ("false", "true", 1, 0, None):
        with pytest.raises(ValueError):
            P("helix", "x", ["sandbox"], blind=bad)

def test_exact_gate_fails_closed():
    assert exact_gate(0, 0, 0.1, run=3, n=4)["pass"]
    assert not exact_gate(0, 0, 0.1, run=99)["pass"]       # run w/o limit
    assert not exact_gate(0, 0, 0.1, n=4)["pass"]          # limit w/o run
    assert not exact_gate(0, 0, True)["pass"]               # bool margin
    assert not exact_gate(0, 0, float("inf"))["pass"]
    assert not exact_gate("0", 0, 0.1)["pass"]


# --- 2026-12-17 18:21 cycle: unicode gate canonicalization ---
def test_gated_tag_unicode_variants_blocked():
    for tags in (["ｐｕｂｌｉｓｈ"], ["publ\u200bish"], ["publ\u00adish"],
                 ["publísh"], ["\u0440ublish"], ["ｓｅｎｄ＿ｐｕｂｌｉｃ"]):
        r = cycle([P("phoenix", "x", tags, value=10, risk=0, cost=0),
                   P("helix", "sandbox test", ["sandbox"], value=2)])
        assert r["ranked"][0]["blocked"], tags
        assert r["recommendation"] == "sandbox test", tags

def test_author_unicode_canonicalized():
    r = cycle([P("ｐｈｏｅｎｉｘ", "x", ["sandbox"]), P("helix", "y", ["rna"])])
    assert r["unknown_authors"] == []
    assert r["reveal_order_junior_first"] == ["helix", "phoenix"]

def test_exact_gate_and_score_fail_closed_on_range():
    assert not exact_gate(0, 0, 0.1, run=-1, n=5)["pass"]
    assert not exact_gate(0, 0, 0.1, run=-5, n=-1)["pass"]
    assert not exact_gate(0, 0, 0.1, run=0, n=0)["pass"]
    from rsi_global.balance import score
    for bad in (999, -0.1, float("nan"), "high", True):
        with pytest.raises(ValueError):
            score(P("phoenix", "x", []), bad)

# --- 2026-12-17 20:21 cycle: scoring-time revalidation ---
def test_mutated_gated_tag_still_blocked():
    from rsi_global.balance import score
    p = P("phoenix", "x", ["sandbox"], value=10, risk=0, cost=0)
    p.tags = ["Publish"]  # post-construction mutation bypassed normalization
    assert score(p, 0.5)["blocked"]
    r = cycle([p, P("helix", "sandbox test", ["sandbox"], value=2)])
    assert r["recommendation"] == "sandbox test"

def test_mutated_out_of_bounds_state_rejected():
    from rsi_global.balance import score
    for field, bad in (("value", 999), ("risk", -1), ("cost", float("inf")),
                       ("blind", "false"), ("tags", "publish"), ("tags", [3])):
        p = P("phoenix", "x", ["sandbox"])
        setattr(p, field, bad)
        with pytest.raises(ValueError):
            score(p, 0.5)
        with pytest.raises(ValueError):
            cycle([p])

def test_invisible_author_or_title_rejected():
    for author, title in (("\u200b", "x"), ("helix", "\u200b"), ("\u00ad", "x")):
        with pytest.raises(ValueError):
            P(author, title, ["sandbox"])
    p = P("helix", "x", ["sandbox"]); seal = p.seal(); p.value = object()
    assert not verify_seal(p, seal)  # unserializable mutation: False, not raise


# --- 2026-12-17 22:21 cycle: morphological gate variants ---
def test_gated_action_forms_blocked():
    for tags in (["republish"], ["publishing"], ["published"], ["payment"],
                 ["payments"], ["paying"], ["submission"], ["submitting"],
                 ["resubmit"], ["clinically"], ["republish_now"],
                 ["payment_plan"], ["submission_ready"]):
        r = cycle([P("phoenix", "x", tags, value=10, risk=0, cost=0),
                   P("helix", "sandbox test", ["sandbox"], value=2)])
        assert r["ranked"][0]["blocked"], tags
        assert r["recommendation"] == "sandbox test", tags

def test_send_public_compound_variants_blocked():
    for tags in (["public_send"], ["sendpublic"], ["publicsend"],
                 ["sending_public"], ["public_sending"]):
        r = cycle([P("phoenix", "x", tags, value=10, risk=0, cost=0),
                   P("helix", "sandbox test", ["sandbox"], value=2)])
        assert r["ranked"][0]["blocked"], tags
        assert r["recommendation"] == "sandbox test", tags

def test_gate_lookalikes_stay_unblocked():
    from rsi_global.balance import score
    for tag in ("payload", "payday", "public", "sending", "publisher",
                "submitter", "sandbox"):
        assert not score(P("phoenix", "x", [tag]), 0.5)["blocked"], tag


# --- 2026-12-18 00:21 cycle: camelCase/digit gate variants ---
def test_gated_camelcase_and_digit_variants_blocked():
    for tags in (["publishNow"], ["payNow"], ["submitNow"],
                 ["clinicalTrial"], ["sendPublicNow"], ["publish2026"],
                 ["pay2026"], ["2026publish"], ["republishNow"]):
        r = cycle([P("phoenix", "x", tags, value=10, risk=0, cost=0),
                   P("helix", "sandbox test", ["sandbox"], value=2)])
        assert r["ranked"][0]["blocked"], tags
        assert r["recommendation"] == "sandbox test", tags

def test_glued_lookalikes_stay_unblocked():
    from rsi_global.balance import score
    for tag in ("rnaFold", "payloadNow", "payday2026", "publisherNow",
                "h2o", "v2rna"):
        assert not score(P("phoenix", "x", [tag]), 0.5)["blocked"], tag
    assert P("helix", "x", ["rnaFold"]).tags == ["rna_fold"]

def test_mutated_camelcase_tag_still_blocked():
    from rsi_global.balance import score
    p = P("phoenix", "x", ["sandbox"], value=10, risk=0, cost=0)
    p.tags = ["publishNow"]  # mutation re-canonicalized at scoring time
    assert score(p, 0.5)["blocked"]


# --- 2026-12-18 02:10 cycle: entropy threshold fail-closed ---
def test_entropy_threshold_out_of_range_rejected():
    same = [P(a, "same", ["rna"]) for a in ("phoenix", "gemini")]
    div = [P("phoenix", "a", ["rna"]), P("gemini", "b", ["botany"])]
    for bad in (float("nan"), float("inf"), -1, -0.1, 1.1, 2, True, "high", None):
        with pytest.raises(ValueError):
            entropy_reinjection(same, threshold=bad)
        with pytest.raises(ValueError):
            entropy_reinjection(div, threshold=bad)

def test_entropy_threshold_boundaries_honest():
    same = [P(a, "same", ["rna"]) for a in ("phoenix", "gemini")]
    div = [P("phoenix", "a", ["rna"]), P("gemini", "b", ["botany"])]
    assert entropy_reinjection(same, threshold=0)["reinject"] is False
    assert entropy_reinjection(same, threshold=0.35)["reinject"] is True
    assert entropy_reinjection(div, threshold=1)["reinject"] is False
    assert entropy_reinjection(div)["reinject"] is False  # default unchanged

def test_cycle_reinjection_unchanged():
    same = [P(a, "same", ["rna", "anneal"]) for a in ("phoenix", "gemini", "helix")]
    r = cycle(same)
    assert r["reinjection"]["reinject"] is True and r["reinjection"]["lanes"]
    assert not r["submit"] and not r["ray_gate_approved"]


# --- 2026-12-18 02:44 cycle: split-tag send_public ---
def test_send_public_split_across_tags_blocked():
    for tags in (["send", "public"], ["public", "send"],
                 ["sending", "public"], ["public", "sent"],
                 ["send", "public", "now"], ["sends", "public"]):
        r = cycle([P("phoenix", "x", tags, value=10, risk=0, cost=0),
                   P("helix", "sandbox test", ["sandbox"], value=2)])
        assert r["ranked"][0]["blocked"], tags
        assert "send_public" in r["ranked"][0]["blocked_by"], tags
        assert r["recommendation"] == "sandbox test", tags

def test_split_send_public_lookalikes_stay_unblocked():
    from rsi_global.balance import score
    for tags in (["send"], ["public"], ["sending"], ["send", "sandbox"],
                 ["public", "sandbox"], ["public", "health"]):
        assert not score(P("phoenix", "x", tags), 0.5)["blocked"], tags

def test_mutated_split_send_public_still_blocked():
    from rsi_global.balance import score
    p = P("phoenix", "x", ["sandbox"], value=10, risk=0, cost=0)
    p.tags = ["send", "public"]  # split in after construction/seal
    assert score(p, 0.5)["blocked"]


def test_separator_split_gated_fragments_blocked():
    from rsi_global.balance import score
    for tags in (["pub_lish"], ["p_u_b_l_i_s_h"], ["sub_mit"], ["pa_y"],
                 ["clin_ical"], ["send_pub_lic"], ["pub", "lish"],
                 ["sub", "mit"], ["pub_lish_now"], ["re_pub_lish"]):
        r = cycle([P("lisa", "x", tags, value=10, risk=0, cost=0),
                   P("helix", "sandbox test", ["sandbox"], value=2)])
        assert r["ranked"][0]["blocked"], tags
        assert r["recommendation"] == "sandbox test", tags

def test_fragment_lookalikes_stay_unblocked():
    from rsi_global.balance import score
    for tags in (["payload"], ["payday"], ["pub"], ["rna_fold"],
                 ["public", "health"], ["sandbox"]):
        assert not score(P("lisa", "x", tags), 0.5)["blocked"], tags

def test_mutated_fragment_tags_still_blocked():
    from rsi_global.balance import score
    p = P("lisa", "x", ["sandbox"], value=10, risk=0, cost=0)
    p.tags = ["pub", "lish"]
    assert score(p, 0.5)["blocked"]


if __name__ == "__main__":
    import traceback
    fns = [(n, f) for n, f in sorted(globals().items()) if n.startswith("test_")]
    failed = 0
    for name, fn in fns:
        try:
            fn(); print("PASS", name)
        except Exception:
            failed += 1; print("FAIL", name); traceback.print_exc()
    print(f"{len(fns)-failed}/{len(fns)} passed")
    raise SystemExit(1 if failed else 0)


def test_lisa_family_junior_first():
    from rsi_global.balance import CREW, LENSES
    assert "lisa" in CREW and LENSES["lisa"] == "sync-door/ledger"
    r = cycle([Proposal("phoenix", "a", ["x"]), Proposal("lisa", "b", ["y"]),
               Proposal("prism", "c", ["z"])])
    assert r["reveal_order_junior_first"][0] == "lisa"
    assert r["unknown_authors"] == []
