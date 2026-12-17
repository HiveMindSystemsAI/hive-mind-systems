# OpenAI models — bounded evaluation

Verified live GET /v1/models: status 200, **94 models**, $0 spend, 0 generation calls.

## By modality
- audio: 5
- code: 1
- embedding: 3
- image: 8
- moderation: 2
- realtime_audio: 11
- search: 2
- text: 39
- text_healthcare: 7
- transcription: 9
- tts: 7

## Preferred alias per crew lane (metadata only)
- art_visual: `gpt-image-2`
- biology_review_only: `gpt-6-astra-healthcare`
- coding_worker: `gpt-5.3-codex`
- live_call: `gpt-live-1`
- memory_search: `text-embedding-3-large`
- reasoning_worker: `chat-latest`
- research: `gpt-5-search-api`
- safety_gate: `omni-moderation-latest`
- voice: `gpt-audio`
- voice_in: `gpt-4o-transcribe`
- voice_out: `tts-1`

## Gate
Generation BLOCKED for all: listed != free. Needs provably-free quota proof + Ray naming the call. ray_gate_approved=false.

Registry hash `6422997ac32e362c…` · aliases 67 · dated snapshots 27
