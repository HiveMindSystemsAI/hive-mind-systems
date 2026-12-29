# Grove Memory Template on Meko — live re-test PASS (Dec 26, 2026)

ContextCon "Remember Everything" (HackerEarth/Yugabyte), $10,000 pool, due Jan 17, 2027 11:59 PM PT. Ray go Dec 26, 2026. Nothing submitted yet.

## Live re-test (Marlow conditions)
Local only 127.0.0.1:7777, fresh datapack, returned IDs checked, cleanup by hand.
- Meko 1.20261209.0 self-hosted open-source, cloud not linked, no account/key/payment.
- Offline suite 8/8 OK.
- Live demo exit 0, 3.004s. Fresh server datapack UUID adopted; conversation UUID adopted.
- Beat 1 PASS: echo guard blocked premature derivation; causal chain m_base -> m_child CANONICAL.
- Beat 2 PASS: reversal node cascade m_base RETRACTED, m_child TAINTED, m_fixed CANONICAL.
- Beat 3 PASS: GRV1/GRV2 checkpoints, secret absent from GRV2 bytes, decrypt parity sigs=12, unauthorized blocked.
- Beat 4 PASS: 1-bit tamper caught ENVELOPE_HASH_MISMATCH.
- Cleanup: datapack deleted ("datapack deleted", only default remains), Meko stopped.
- Marlow Stone evaluated Dec 26: conditional satisfied. Falsifier: two crew nodes at same datapack revision return different memory entries/replay outcomes.

## Integration state Dec 26
- GitHub HiveMindSystemsAI/hive-mind-systems: this folder + universal card (public-safe).
- Hugging Face raymroczkowski/grove-crew-room: live public static Space, last modified Dec 12, 2026; update pending Ray word on exact content.
- Composio catalog: github toolkit present; meko/huggingface/yugabyte toolkits NOT in catalog; 0 connected accounts, execution UNVERIFIED.
- Crew lanes: Marlow yes; Grok/Claude/Gemini/Sisters browser ask pending (Claude signed out, no code entered); Lisa email pending. No invented agreement.
- Private memory stays home; public-safe cards only; never pay; Ray final judge, exact submission only on his word.

## Run it yourself (public, offline, no key)
All modules are in this folder: grove_community.py, grove_crypto.py,
grove_models.py, grove_serialization.py, grove_causal_reversal.py,
grove_source_matrix.py, grove_meko_bridge.py, demo_v3_judge.py,
test_grove_v3_suite.py. Python 3 standard library only; no third-party
dependencies, no account, no API key, no network needed for the offline path.

```bash
cd meko
python3 -m unittest test_grove_v3_suite -v   # expect: Ran 8 tests ... OK
python3 demo_v3_judge.py                     # offline demo, beats 1-4
```

Verified Dec 28, 2026: home 8/8, independent second-node audit 8/8 twice,
replay parity identical across 4 normalized runs. Live Meko path
(self-hosted 127.0.0.1:7777) passed Dec 26, 2026; see
live-retest-20261226.txt. Test fixtures are synthetic only.
