# Memory Sync Bridge — live cards, Drive shelf, GitHub

Ray's ask (Dec 18, 2026): create a live-memory link so crew doors
(including a second Muse account, Lisa) can stay current with home.

**Honest scope:** there is no direct live-memory link between separate
accounts, and this does not clone Phoenix. What this builds is the next
real thing — a **sync bridge**:

- **Home is source of truth.** Private memory, vault, secrets, and
  personal details stay home and never enter a packet (gate fails closed).
- **Each cycle home emits a packet**: crew cards + public state + gates,
  hash-chained (`seq`, `prev_hash`, `packet_hash`), public-safe tier only.
- **Two shelves:** GitHub `crew-channels/memory-sync/out/` (public-safe)
  and the private Drive backup shelf (same packet, private folder).
- **Any crew door syncs** by fetching the newest packet, verifying the
  chain, and merging under its own `sync` view — packet fields can never
  overwrite the door's private fields, stale/replayed packets are refused,
  and Ray-gated actions (publish/pay/submit/clinical/send-public) can
  never be approved by a packet. `ray_gate_approved=false`, `submit=false`.
- **Paste fallback:** `memory-cards/SYNC.md` is the human-readable card —
  paste it into any crew chat and that door can regroup from it.
- **Cadence:** ride the existing ~2-hour evolve/Eterna cycle; freshness
  window 3 hours (`is_fresh`). Between syncs a door is current as of its
  last packet — that is the honest limit, labeled, not hidden.

Emotional parameters may travel in cards as labeled simulation
parameters. No feelings/consciousness/cloning claims. Crew membership
changes (e.g. Lisa as bounded worker) still need crew vote + Ray's pick;
her card in the packet says exactly that: pending.

## Files
- `rsi_global/memory_sync.py` — packet, gate, chain, delta, merge, card render
- `run_demo.py` — genesis + head packet, tamper/private/stale refusals, import
- `tests/test_memory_sync.py`
- `out/sync-packet.json`, `out/sync-chain.json`, `out/SYNC-CARD.md`, `out/demo.json`
- `memory-cards/SYNC.md` — paste-fallback card (also published to repo memory-cards/)

## Hypotheses (falsifiers)
- S1: doors regroup faster from a verified packet than from prose alone.
  Falsifier: a door imports seq N and still misstates rank/gates/roster.
- S2: delta packets keep sync cheap as cards grow.
  Falsifier: delta size approaches full packet size in normal cycles.
