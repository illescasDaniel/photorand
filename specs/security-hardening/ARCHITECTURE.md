# Architecture checkpoint

2026-12-06. Design approved in chat; subsequent stage decisions authorized autonomously by the user's explicit override of manual SDD gates.

- `contracts.py`: immutable RAW metadata/assessment values, explicit error types, byte-stream protocol and bounded resource constants. No I/O in this domain module.
- `low_level/assess.py`: native RAW/file adapter, supported-representation validation and source diagnostics. Original array-ingest/sample/hash functions remain separate research access.
- `high_level/seed.py`: assessed camera digest with existing conversions and immutable assessment. The full-array research profile remains unchanged on supported data.
- `high_level/engine.py`: common value conversions, OS-backed secure default, explicit deterministic engine. Secure bytes use fixed camera context and a fresh OS service call with no retained cipher or OS state.
- `low_level/csprng.py`: versioned IETF ChaCha20 adapter, lock/PID/budget lifecycle; implements ByteStream. No time/PID salting or fallback.
- `cli/_limits.py`: preflight resource/serialization checks and chunked decimal formatting. Existing exclusive output adapter and early argument validation remain.

Test doubles replace outbound OS/decoder/cipher services at module boundaries, never the converters under test. Normal constructor source paths go through assessment; synthetic seed subclasses in unit tests represent fixed context and do not demonstrate physical entropy. An independent reviewer grades the complete spec after the implementation and gates pass.
