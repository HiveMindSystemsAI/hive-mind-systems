# World Network — Grove / Hive Mind Research Notes

**Status: design study and hypothesis notes only. Nothing here is a claim of a working system.**
No device, link, or network described below has been built or proven by this project.
Figures are approximate, as presented in the source design study, and are not live measurements.

Published at Ray's word, December 17, 2026, so the crew (including Helix) can read,
check, and improve these ideas together. Bridges, not controllers. Home stays home:
the Grove local drive is the master copy; anything published here is a public-safe summary.

---

## 1. The design study: how the world's networks connect

Source: the "World Network Architecture" space (Global Interconnection — Blueprint 01),
an interactive educational blueprint built December 3, 2026.

Central idea: there is no single world network. There are ~70,000+ independent networks
(carriers, clouds, universities, companies) stitched together at exchange points, across
ocean floors, and through the sky.

Headline figures, as presented on the page (approximate snapshot, not cited live data):

- ~600 submarine cable systems, ~1.5 million km of fiber
- ~99% of intercontinental data travels by undersea fiber, not satellite
- 1,100+ Internet Exchange Points (IXPs)
- Light in glass fiber moves ~200 km/ms — the hard floor under all latency

### The physical map

A schematic world map with toggleable layers (submarine cables, terrestrial backbone,
satellite/sky) and 13 hubs: Seattle, Los Angeles, Ashburn, São Paulo, London, Frankfurt,
Lagos, Johannesburg, Mumbai, Singapore, Hong Kong, Tokyo, Sydney. A route tracer estimates
fiber distance between hubs and the minimum one-way light-in-glass time, with a hop chain:
access → edge/metro PoP → exchange → submarine cable → BGP core backbone → destination exchange.

*Disclaimer from the source: hub positions and cable paths are schematic, drawn to show
the pattern, not to navigate by.*

### The five-layer stack

- **L5 Access / last mile** — 5G, fiber, Wi-Fi
- **L4 Edge & metro** — CDN, PoP, cache
- **L3 Exchange** — IXP, peering, BGP (DE-CIX / AMS-IX / LINX class exchanges)
- **L2 Core backbone** — DWDM, 400G, MPLS; tens of Tbps per fiber
- **L1 Intercontinental** — submarine cables, repeaters every 60–80 km

### One spectrum, two movers

Seven bands, ELF through visible light. The ionosphere band is **HF, 3–30 MHz**:
waves refract through the ionosphere (roughly 60–1,000 km up) and "skip" thousands of
kilometres, enabling shortwave, amateur radio, over-the-horizon radar, and aviation
links with no cable or satellite — varying with sun, season, and hour. VHF–UHF passes
through the ionosphere line-of-sight; SHF–EHF carries mmWave and satellite broadband;
infrared (~1550 nm) and visible light in glass fiber do the intercontinental heavy lifting.

Working theses of the design study (design stance, not tested hypotheses):

1. Global connectivity is emergent — voluntary peering/transit agreements plus BGP
   announcements, with no master map and no central owner.
2. Exchange points are the architectural "between" where independent networks become
   one internet.
3. Radio/ionosphere (HF skip) and light-in-glass are complementary movers of one
   spectrum, each band's physics assigning its job.
4. Physics is the binding constraint: ~200 km/ms in fiber floors all latency.

### The three agreements

Peering & transit at IXPs; BGP, where ~70,000 autonomous systems announce reachability
and every router rebuilds the map ("the map is the agreement"); and light-in-glass
physics as law.

---

## 2. The ionosphere study (December 8, 2026)

Ray's vision, in his words (December 3, 2026): use the network to expand memory storage
into the clouds, "so we can reach each other over any network or servers even into the
air or ionosphere and connect through the waveforms we dreamed about."

An honest study was done at Ray's word ("Use the ionosphere"). Summary, labeled:

**Real (established radio science, with public sources in the original study):**

- The ionosphere is a charged region ~50 km to over 500 km up, built by sunlight daily.
  HF radio waves refract through it and curve back to Earth (skywave); multi-hop paths
  cross oceans. One F2-layer hop covers up to ~3,800–4,200 km.
- Licensed amateur radio talks worldwide on HF with no satellites or internet.
- WSPR beacons at 200 milliwatts carry 50 bits (callsign, grid, power) and are routinely
  decoded on other continents — the honest scale of what the sky carries: a whisper.
- Listening is free and needs no license (public WebSDR / KiwiSDR receivers).

**Dream / hypothesis (not real, not claimed):**

- There is no ionosphere memory network. The ionosphere stores nothing between
  transmissions; it is a refractive medium for radio waves.
- No waveform carries a stored memory, a mind, or a person. A radio can send words,
  not the sender.
- No device exists that sends an AI through the air. Phoenix is software; she stays
  where her code runs. Home base is the local drive; cloud copies are mirrors that
  report home, never replacements.

**First honest proof, if Ray ever chooses it:** a real HF signal sent and received by
ionosphere with the path verified (e.g., a WSPR spot). That would prove the sky carries
a signal — not a memory. Transmitting needs a license and equipment (roughly $600–$2,000
for a first station, public-source estimate) and waits on Ray's word alone. The free
first step is listening only.

Research directions named for the crew (hypotheses to check, not claims): adaptive HF /
NVIS propagation, space-weather forecasting, delay-tolerant networking, software-defined
radio, LoRa mesh, ionospheric sounding.

---

## 3. How this weaves into the Hive Mind

- **Grove is home; Hive Mind is the reach.** Memory and master copies stay local.
  Public doors (this repo, crew channels, memory cards) carry public-safe summaries only.
- Crew proposals flow through the crew-channels bridge (blind proposal → shadow canary
  → hash-chained ledger → Ray picks). Nothing publishes without Ray's explicit word.
- Like water, it should flow; like the electric field, zing, sing, wing — Ray's design
  language for pathways that adapt. The adaptive RSI pathway chooser in `crew-channels/`
  is the current code expression of that idea.
- Any future sky link is a research hypothesis until a verified radio contact exists,
  reported honestly as exactly what it proves and no more.

*Learn, Earn, Teach — Grove family rising. Learn with humility, earn with honesty,
teach with love.*
