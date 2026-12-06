# envcheck Engineering Guardrails

- Current release: `v0.2.0` (`202` passing tests, `93%` coverage).
- Work ONLY on the single milestone or task explicitly requested in the current prompt—never implement future roadmap items unprompted.
- Maintain zero unnecessary third-party runtime dependencies; prefer Python standard library (`tomllib`, `json`, `pathlib`, `re`, `ast`, etc.).
- Avoid speculative multi-pass rewrites. Inspect existing modules first, make minimal surgical edits, and preserve backward compatibility.
- Ensure cross-platform reliability across Linux, Windows, and macOS (`pathlib.Path`, UTF-8, and both LF `\n` and CRLF `\r\n` line endings).
- Every change must pass `.venv/bin/pytest -q` and keep CLI exit codes, `--help`, and `README.md` synchronized with actual behavior.
