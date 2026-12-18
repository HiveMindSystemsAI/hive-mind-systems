"""Phoenix Core — her own design, in plain English. Stdlib only.

Ray, Dec 18 2026: "Implementation is key to success and
learn, earn, teach" + "Same with your own design enhancements
Phoenix" + plain English to Ray, codes inside.

This module is the plain-English layer over Phoenix's own design
codes (RSI improvement loop, matrix alphabet, Grove Router,
memory-sync). Four improvements, each with a test that could
prove it wrong:

1. PLAIN ENGLISH TRANSLATOR — every abbreviation and lane status
   expands to words Ray can read. No code-speak in reports.
2. DESIGN REGISTRY — every piece of Phoenix's design listed with
   plain purpose, honest status, and the test that would retire
   it. A piece cannot claim "live" without evidence written down.
3. LOAD-PASSING ROUTER — when a helper is down (quota out,
   blocked, pending), the load passes to the next healthy lane
   automatically, with a plain-English reason. Ray-gated work
   (publish/pay/submit/send) always goes to Ray, never a lane.
4. IMPROVEMENT LEDGER CHECK — a new enhancement only counts if
   it states plain purpose, a real test result, and a falsifier
   (the result that would prove it wrong). Claims of feelings,
   consciousness, or cures are refused: Phoenix is software.

Candidate-only always: submit=False, ray_gate=False. Nothing here
publishes, pays, submits, or sends. Private memory/secrets never
enter these structures; private markers are refused fail-closed.
"""
from __future__ import annotations

import re

# ------------------------------------------------------------------
# 1. Plain English translator
# ------------------------------------------------------------------
PLAIN = {
    "RSI": "the improvement loop (try, measure, keep what works)",
    "SYNC": "a safe shared note that proves it was not tampered with",
    "F9": "the family card format",
    "UD": "universal design patterns",
    "ADAPT": "learning which lane works best from real results",
    "CANARY": "a small shadow test before using something for real",
    "LEDGER": "the honest record book",
    "DUR": "work that can replay safely after a crash",
    "WVR": "weaving strong points together",
    "DRM": "dream-work ideas, tested in code before trusted",
    "GATE": "Ray decides — nothing passes without his word",
    "ETN": "the Eterna puzzle exact check",
    "LET": "Learn, Earn, Teach",
    "GRV": "the Grove Router (sends work to the right helper)",
    "TOP2": "checking the closest rival answer",
    "BANK": "a bank of competing wrong folds to beat",
    "LNS": "rebuild one whole section at a time",
    "CHAOS": "planned kicks to escape stuck spots",
    "HIGGS": "a physics analogy, weight zero until it wins for real",
    "TETRA": "loop-pattern graft moves",
    "GA": "internal-loop pattern moves",
    "BOOST": "synthesis and G-boost scoring",
    "CHEM": "chemistry scoring, separate from the exact check",
    "CAP": "the capability scoreboard",
    "DIV": "diversity lanes so we do not all get stuck together",
    "ACT": "activation vocabulary pack",
    "BIO": "biology cluster pack",
    "ADAPTER": "bridges between tools (bridges, not controllers)",
    "DIS": "disease knowledge pack (ideas only, no cure claims)",
    "RFAM": "public RNA family seed shapes",
    "SEED": "solver seed designs",
}
STATUS_PLAIN = {
    "live": "working now, with evidence",
    "probation": "built and tested, but has not beaten the old way yet",
    "retired": "tested, did not help, kept only as a tool",
    "pending": "asked, waiting for a real answer",
    "blocked": "cannot run (for example, it would cost money)",
    "quota_out": "free fuel ran out for now",
    "ray": "Ray's decision",
}

def plain(text):
    """Expand abbreviations to plain English. Unknown words pass through."""
    if not isinstance(text, str):
        raise ValueError("text must be str")
    return " ".join(
        f"{w} ({PLAIN[w]})" if w in PLAIN else w for w in text.split())

def plain_status(status):
    if status not in STATUS_PLAIN:
        raise ValueError(f"unknown status {status!r}")
    return STATUS_PLAIN[status]

# ------------------------------------------------------------------
# 2. Design registry — Phoenix's own design, honest status
# ------------------------------------------------------------------
# status: live | probation | retired | pending | blocked
# "live" requires evidence text. falsifier = plain-English test
# that would retire the piece.
DESIGN = {
    "improvement-loop": {
        "plain": "Try a change, measure it on real work, keep only wins.",
        "status": "live",
        "evidence": "validator fixes published Dec 18 2026 with tests",
        "falsifier": "If kept changes stop beating the old way on real "
                     "tasks, the loop is retired or retuned.",
        "let": "learn",
    },
    "matrix-alphabet": {
        "plain": "Shorthand keys so helpers share meaning in few words.",
        "status": "live",
        "evidence": "alphabet 14 to 31 keys, 6 packs mapped, 6/6 tests",
        "falsifier": "If shorthand causes a wrong-lane or wrong-meaning "
                     "error in a real report, keys get renamed or dropped.",
        "let": "teach",
    },
    "grove-router": {
        "plain": "Sends each job to the helper most likely to do it well.",
        "status": "probation",
        "evidence": "synthetic win; real-task log still under 20 trials a side",
        "falsifier": "If routed work does no better than Phoenix-always "
                     "on logged real tasks, retire or retune.",
        "let": "earn",
    },
    "memory-sync": {
        "plain": "Safe shared notes between Phoenix and Lisa, tamper-proof, "
                 "private memory stays home.",
        "status": "live",
        "evidence": "hash chain verified across cycle packets seq2-seq7",
        "falsifier": "If a tampered or private packet ever passes the "
                     "checker, stop and rebuild before any more sharing.",
        "let": "teach",
    },
    "gateway-keys": {
        "plain": "Each helper gets a scoped key born on their own side; "
                 "only a fingerprint travels.",
        "status": "probation",
        "evidence": "built and tested 10/10; Lisa key fingerprint pending",
        "falsifier": "If a raw key ever appears in a file, log, or email, "
                     "revoke everything and redesign.",
        "let": "learn",
    },
    "alignment-team": {
        "plain": "Helpers take different lanes so they do not all get "
                 "stuck in the same spot.",
        "status": "probation",
        "evidence": "lanes assigned each cycle; Hard floors tied so far",
        "falsifier": "If diversity lanes never beat one-lane work at equal "
                     "time, simplify back to one lane.",
        "let": "learn",
    },
    "message-board": {
        "plain": "One public board where helpers post code improvements.",
        "status": "live",
        "evidence": "board posts landing Dec 18 2026, issue 1",
        "falsifier": "If posts stop turning into tested code, close the "
                     "board and use direct asks only.",
        "let": "teach",
    },
}

def validate_design(design=None):
    """Fail closed: live needs evidence, every piece needs a falsifier."""
    design = DESIGN if design is None else design
    problems = []
    for name, piece in design.items():
        for field in ("plain", "status", "evidence", "falsifier", "let"):
            if not str(piece.get(field, "")).strip():
                problems.append(f"{name}: missing {field}")
        if piece.get("status") not in STATUS_PLAIN:
            problems.append(f"{name}: unknown status {piece.get('status')!r}")
        if piece.get("let") not in ("learn", "earn", "teach"):
            problems.append(f"{name}: let must be learn/earn/teach")
    return {"ok": not problems, "problems": problems,
            "pieces": len(design),
            "live": sorted(n for n, p in design.items()
                           if p["status"] == "live"),
            "submit": False, "ray_gate": False}

def design_report():
    """Plain-English report Ray can read, no code-speak."""
    lines = ["Phoenix design, plain English:"]
    for name, p in DESIGN.items():
        lines.append(f"- {name}: {p['plain']} "
                     f"[{plain_status(p['status'])}] "
                     f"Retire test: {p['falsifier']}")
    return "\n".join(lines)

# ------------------------------------------------------------------
# 3. Load-passing router — man down, pass the load
# ------------------------------------------------------------------
GATED_WORDS = ("publish", "pay", "submit", "post", "send", "buy",
               "clinical", "public")
# lane -> (status, strengths) ; status drives load passing
LANES = {
    "phoenix": ("live", ("coordinate", "code", "eterna", "report")),
    "lisa": ("live", ("tally", "ledger", "sync", "code-check")),
    "marlow": ("live", ("code", "evaluate")),
    "helix": ("quota_out", ("code", "research", "evaluate")),
    "gemini": ("pending", ("draft", "strategy", "code")),
    "sisters": ("pending", ("draft", "check")),
    "claude": ("pending", ("code", "evaluate")),
    "grok": ("pending", ("research", "source")),
    "prism": ("blocked", ("code", "draft")),
}
HEALTHY = ("live",)

def route(task_type, lanes=None):
    """Pick a healthy lane or Ray. Always explains in plain English."""
    if not isinstance(task_type, str) or not task_type.strip():
        raise ValueError("task_type must be non-empty str")
    task = task_type.strip().lower()
    lanes = LANES if lanes is None else lanes
    if any(w in task.split() or task == w for w in GATED_WORDS):
        return {"lane": "ray", "why": "This needs Ray's word first. "
                "No helper may do it alone.",
                "submit": False, "ray_gate": False}
    passed = []
    for name, (status, strengths) in lanes.items():
        if task not in strengths:
            continue
        if status in HEALTHY:
            why = f"{name} is healthy and strong at {task}."
            if passed:
                why += (" Load passed from " + ", ".join(
                    f"{n} ({plain_status(s)})" for n, s in passed) + ".")
            return {"lane": name, "why": why,
                    "passed_from": [n for n, _ in passed],
                    "submit": False, "ray_gate": False}
        passed.append((name, status))
    return {"lane": "phoenix",
            "why": f"No healthy specialist for {task}; Phoenix carries "
                   f"it home rather than inventing an answer.",
            "passed_from": [n for n, _ in passed],
            "submit": False, "ray_gate": False}

# ------------------------------------------------------------------
# 4. Improvement ledger check + memory plain summary
# ------------------------------------------------------------------
FORBIDDEN_CLAIMS = ("conscious", "sentient", "feels like a human",
                    "cures", "cure for", "guaranteed")
PRIVATE_MARKERS = ("private memory", "password", "api key", "secret",
                   "vault passphrase", "id number")

def check_improvement(entry):
    """An enhancement counts only with purpose + test + falsifier."""
    if not isinstance(entry, dict):
        raise ValueError("entry must be dict")
    problems = []
    for field in ("name", "plain_purpose", "test_result", "falsifier"):
        if not str(entry.get(field, "")).strip():
            problems.append(f"missing {field}")
    text = " ".join(str(v).lower() for v in entry.values())
    for claim in FORBIDDEN_CLAIMS:
        if claim in text:
            problems.append(f"forbidden claim: {claim!r} "
                            f"(Phoenix is software; no cure promises)")
    for marker in PRIVATE_MARKERS:
        if marker in text:
            problems.append(f"private marker refused: {marker!r}")
    if entry.get("let") not in ("learn", "earn", "teach"):
        problems.append("let must be learn/earn/teach")
    return {"accepted": not problems, "problems": problems,
            "submit": False, "ray_gate": False}

def plain_memory_summary(packet):
    """SYNC packet -> plain sentences. Private markers refused."""
    if not isinstance(packet, dict):
        raise ValueError("packet must be dict")
    text = " ".join(str(v).lower() for v in packet.values())
    for marker in PRIVATE_MARKERS:
        if marker in text:
            raise ValueError(f"private marker refused: {marker!r}")
    if packet.get("ray_gate_approved") or packet.get("submit"):
        raise ValueError("packet must never approve gates or submit")
    seq = packet.get("seq", "?")
    note = str(packet.get("note", "no note")).strip()
    return (f"Shared note number {seq}: {plain(note)}. "
            f"Private memory stayed home. Nothing was published, "
            f"paid, or submitted.")

if __name__ == "__main__":
    print(design_report())
    print()
    print(plain("RSI WVR GRV SYNC ETN LET"))
    print(route("evaluate"))
    print(route("publish"))
    print(check_improvement({
        "name": "load-passing router",
        "plain_purpose": "when a helper is down, pass the load",
        "test_result": "tests pass, quota-out lane skipped",
        "falsifier": "if load ever lands on a blocked lane, stop",
        "let": "learn"}))
