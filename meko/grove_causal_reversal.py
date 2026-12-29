"""Code reversal nodes, causal DAG cycle detection, feedback-loop untwisting,
and deterministic topological status recomputation.

Solves AI memory feedback loops:
1. Prevents circular citation / evidence cycles (CycleDetected).
2. Prevents echo-chamber bootstrapping from unverified PROPOSED memories.
3. Cascades TAINTED status deterministically down reverse-dependency edges
   when an upstream ancestor is challenged or retracted via a ReversalNode.
4. Supports non-destructive RETRACT / ROLLBACK_RESTORE provenance without erasing history.
"""

from __future__ import annotations

from collections import deque
from typing import Any, Dict, List, Set, Tuple

from grove_models import (
    Attestation,
    FeedbackLoopError,
    MemoryEntry,
    Participant,
    QuorumPolicy,
    ReversalNode,
    evaluate_entry_quorum,
)


def _entry_parents(entry: MemoryEntry) -> List[str]:
    parents = list(entry.derived_from_entry_ids)
    if entry.supersedes_entry_id is not None:
        parents.append(entry.supersedes_entry_id)
    return parents


def verify_dag_acyclic_and_toposort(entries: Dict[str, MemoryEntry]) -> List[str]:
    """Kahn's topological sort over causal dependencies (`derived_from` + `supersedes`).

    Returns entry_ids ordered from roots/ancestors -> derived children.
    Raises FeedbackLoopError('CYCLE_DETECTED') if any cycle exists.
    """
    in_degree: Dict[str, int] = {eid: 0 for eid in entries}
    children: Dict[str, List[str]] = {eid: [] for eid in entries}

    for eid in sorted(entries.keys()):
        entry = entries[eid]
        seen_parents: Set[str] = set()
        for pid in _entry_parents(entry):
            if pid not in entries:
                continue
            if pid == eid:
                raise FeedbackLoopError(
                    "SELF_REFERENCE_LOOP",
                    f"Entry {eid!r} references itself.",
                    cycle_path=[eid, eid],
                )
            if pid not in seen_parents:
                seen_parents.add(pid)
                children[pid].append(eid)
                in_degree[eid] += 1

    queue: deque[str] = deque(sorted(eid for eid, deg in in_degree.items() if deg == 0))
    order: List[str] = []
    while queue:
        cur = queue.popleft()
        order.append(cur)
        for nxt in sorted(children[cur]):
            in_degree[nxt] -= 1
            if in_degree[nxt] == 0:
                queue.append(nxt)

    if len(order) != len(entries):
        stuck = sorted(eid for eid, deg in in_degree.items() if deg > 0)
        raise FeedbackLoopError(
            "CYCLE_DETECTED",
            f"Causal dependency cycle detected involving entries: {stuck}",
            cycle_path=stuck,
        )
    return order


def validate_new_entry_causal_dag(
    existing_entries: Dict[str, MemoryEntry],
    new_entry: MemoryEntry,
) -> None:
    """Validate that inserting `new_entry` introduces no causal cycles or tainted echo loops."""
    if new_entry.entry_id == new_entry.supersedes_entry_id:
        raise FeedbackLoopError(
            "SELF_REFERENCE_LOOP",
            f"Entry {new_entry.entry_id!r} cannot supersede itself.",
            cycle_path=[new_entry.entry_id, new_entry.entry_id],
        )
    if new_entry.entry_id in new_entry.derived_from_entry_ids:
        raise FeedbackLoopError(
            "SELF_REFERENCE_LOOP",
            f"Entry {new_entry.entry_id!r} cannot derive from itself.",
            cycle_path=[new_entry.entry_id, new_entry.entry_id],
        )
    if (
        new_entry.supersedes_entry_id is not None
        and new_entry.supersedes_entry_id not in existing_entries
    ):
        raise ValueError(f"Unknown supersedes_entry_id: {new_entry.supersedes_entry_id!r}")

    for dep_id in new_entry.derived_from_entry_ids:
        dep = existing_entries.get(dep_id)
        if dep is None:
            raise ValueError(f"Unknown derived_from_entry_id: {dep_id!r}")
        if dep.status in ("RETRACTED", "CONTESTED", "TAINTED"):
            raise FeedbackLoopError(
                "TAINTED_UPSTREAM_DEPENDENCY",
                f"Refusing proposal {new_entry.entry_id!r}: upstream {dep_id!r} has status {dep.status!r}.",
                cycle_path=[dep_id, new_entry.entry_id],
            )
        if dep.status != "CANONICAL":
            raise FeedbackLoopError(
                "UNVERIFIED_DEPENDENCY_ECHO_GUARD",
                f"Refusing proposal {new_entry.entry_id!r}: upstream {dep_id!r} is {dep.status!r}, not CANONICAL.",
                cycle_path=[dep_id, new_entry.entry_id],
            )

    augmented = dict(existing_entries)
    augmented[new_entry.entry_id] = new_entry
    verify_dag_acyclic_and_toposort(augmented)


def build_reverse_dependency_index(entries: Dict[str, MemoryEntry]) -> Dict[str, List[str]]:
    """Map parent_id -> sorted list of child entry_ids that derive from parent_id."""
    rev: Dict[str, List[str]] = {eid: [] for eid in entries}
    for eid in sorted(entries.keys()):
        for dep_id in entries[eid].derived_from_entry_ids:
            if dep_id in rev and eid not in rev[dep_id]:
                rev[dep_id].append(eid)
    for k in rev:
        rev[k].sort()
    return rev


def compute_reversal_cascade(
    entries: Dict[str, MemoryEntry], target_entry_id: str
) -> Tuple[str, ...]:
    """Compute deterministic BFS list of all downstream entry_ids derived from target_entry_id."""
    if target_entry_id not in entries:
        raise ValueError(f"Unknown target_entry_id: {target_entry_id!r}")
    rev_index = build_reverse_dependency_index(entries)
    visited: Set[str] = {target_entry_id}
    cascade: List[str] = []
    queue: deque[str] = deque(rev_index.get(target_entry_id, []))
    while queue:
        cur = queue.popleft()
        if cur in visited:
            continue
        visited.add(cur)
        cascade.append(cur)
        for nxt in rev_index.get(cur, []):
            if nxt not in visited:
                queue.append(nxt)
    return tuple(cascade)


def recompute_causal_statuses(
    entries: Dict[str, MemoryEntry],
    attestations: List[Attestation],
    participants: Dict[str, Participant],
    policy: QuorumPolicy,
    reversals: List[ReversalNode],
) -> Dict[str, str]:
    """Deterministically evaluate every entry status in topological causal order.

    Priority order:
    RETRACTED > CONTESTED > TAINTED (tainted/retracted/contested upstream) >
    SUPERSEDED (if canonical & superseded by valid successor) > CANONICAL > PROPOSED.
    """
    topo_order = verify_dag_acyclic_and_toposort(entries)
    retracted_ids = {r.target_entry_id for r in reversals}
    computed: Dict[str, str] = {}

    for eid in topo_order:
        entry = entries[eid]
        q = evaluate_entry_quorum(
            entry=entry,
            attestations=attestations,
            participants=participants,
            policy=policy,
            entries=entries,
            reversals=reversals,
        )
        upstream_compromised = any(
            computed.get(dep_id, entries[dep_id].status)
            in ("RETRACTED", "CONTESTED", "TAINTED")
            for dep_id in entry.derived_from_entry_ids
            if dep_id in entries
        )

        if eid in retracted_ids:
            new_status = "RETRACTED"
        elif q["active_challenge_ids"]:
            new_status = "CONTESTED"
        elif upstream_compromised:
            new_status = "TAINTED"
        elif q["quorum_met"]:
            new_status = "CANONICAL"
        else:
            new_status = "PROPOSED"

        computed[eid] = new_status
        entry.status = new_status

    for eid in topo_order:
        entry = entries[eid]
        if (
            entry.status == "CANONICAL"
            and entry.supersedes_entry_id is not None
            and entry.supersedes_entry_id in entries
        ):
            prev = entries[entry.supersedes_entry_id]
            if prev.status == "CANONICAL":
                prev.status = "SUPERSEDED"
                computed[prev.entry_id] = "SUPERSEDED"

    return computed


def explain_causal_lineage(
    entries: Dict[str, MemoryEntry],
    reversals: List[ReversalNode],
    entry_id: str,
) -> Dict[str, Any]:
    """Return full reverse/forward causal lineage and active reversal nodes for auditing."""
    if entry_id not in entries:
        raise ValueError(f"Unknown entry_id: {entry_id!r}")
    target = entries[entry_id]
    ancestors: List[str] = []
    seen_up: Set[str] = {entry_id}
    q_up: deque[str] = deque(target.derived_from_entry_ids)
    while q_up:
        cur = q_up.popleft()
        if cur in seen_up or cur not in entries:
            continue
        seen_up.add(cur)
        ancestors.append(cur)
        q_up.extend(entries[cur].derived_from_entry_ids)

    descendants = list(compute_reversal_cascade(entries, entry_id))
    linked_reversals = [
        r.reversal_id
        for r in reversals
        if r.target_entry_id == entry_id
        or r.target_entry_id in ancestors
        or entry_id in r.affected_downstream_ids
    ]
    return {
        "entry_id": entry_id,
        "status": target.status,
        "supersedes_entry_id": target.supersedes_entry_id,
        "direct_dependencies": list(target.derived_from_entry_ids),
        "transitive_ancestors": ancestors,
        "transitive_dependents": descendants,
        "linked_reversal_ids": linked_reversals,
    }
