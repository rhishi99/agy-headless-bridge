# Changelog

All notable changes to this project are documented here. The format is based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project
adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [1.8.1] — 2027-01-02

### Fixed
- When AGY ends with an error after writing a reply, for example after a dropped
  connection, the reply is no longer lost: it is in `AgyExitError.partial`, and
  the CLI and MCP tools show it below the error.
- AGY's own print timeout, for example behind a background task, now raises
  `AgyTimeoutError` with the partial reply instead of `AgyExitError`. The CLI
  exits with 1 for it, as for other timeouts, instead of 3.

## [1.8.0] — 2027-01-01

### Removed
- The `AGY_BRIDGE_ON_QUOTA` hook. It was meant for switching accounts when
  Antigravity's quota runs out, which works around Google's usage limits.
  A spent quota now ends the run with the quota error, as before 1.7.0.
- The `flash` and `pro` model aliases. AGY renames its model families, and the
  aliases stopped matching anything. `model` is now forwarded to AGY unchanged;
  run `agy models` for the current IDs.

### Changed
- The delegation tools no longer default to a built-in model ID. Without
  `model` they use AGY's own default, which may use more quota than the
  previous low-effort model. Pass `model` to choose a cheaper one.

### Fixed
- Prompts too long for a command line (about 24,000 characters on Windows) no
  longer fail with `WinError 206`. They go to AGY through a temporary file that
  is removed after the run. Guarded execution refuses them with a clear error.
- A timeout or interrupt now stops every process AGY started, also for library
  and CLI runs without a `cancel` event. A normal finish leaves them alone.
- "AI credits balance is too low" is reported as a quota error.

## [1.7.0] — 2026-11-28

### Added
- Opt-in `AGY_BRIDGE_ON_QUOTA` hook: on a spent quota the bridge runs this
  shell command once (for example an account swap) and, if it exits 0,
  retries the run once.

### Fixed
- `uv.lock` now records the package's own version (was 1.4.0).

## [1.6.1] — 2026-11-28

### Fixed

- `agy_find_code` lists the files in scope (up to 300; hidden folders, `node_modules` and `__pycache__` skipped) in its
  prompt. Live AGY 1.5.18 plan mode can only read exact paths, so a whole-workspace
  search previously returned `partial` with no citations.
- `agy_git_diff` review keeps findings on the lines either side of a deleted
  block. The excerpt has no context lines, so risks from removed code (such as a
  dropped guard) were always discarded.

## [1.6.0] — 2026-11-28

### Added

- `agy_summarize_document` accepts `.log` and `.out` files; invalid UTF-8
  bytes are staged and verified as replacement characters.
- `agy_git_diff` takes `review: true` for findings tied to complete added
  lines in the sent excerpt, kept within the response budget.
- `agy_find_code` (`--enable-code-search`) locates code and returns
  `file:line` citations verified against the selected scope.
- `--enable-recipe ruff`, `npm-test` and `cargo-test` add fixed
  `agy_run_tests` recipes. The schema lists only enabled recipes.
- `agy_inspect_media` answers questions about up to four PNG or MP4 files
  (64 MiB combined) with image or timestamp locators. It runs alongside
  other read-only jobs.

### Fixed

- Stream progress reports observed AGY activity reliably on Windows, where
  the coarse monotonic clock could hide a step.

## [1.5.1] — 2026-11-27

### Fixed

- A slow `agy --version` start under load is reported as a startup timeout
  and retried on the next call, instead of being cached as an incompatible AGY.
- Delegation preflight checks `agy --help` once per process, so concurrent
  calls no longer pay an extra cold AGY start each.
- Progress messages carry the elapsed seconds (`Elapsed 20 s`), because
  interactive hosts show the message text but not the progress number.

## [1.5.0] — 2026-11-27

### Added

- Scoped MCP document summaries with verified source quotes, a coverage gap list,
  and on-demand AGY model preflight. The default preset is Hydrogen Low.
- An opt-in local pytest recipe that reports the observed exit code, JUnit
  counts when available, and a failing test ID. AGY synthesis of a failing
  excerpt is optional.
- Bounded delegation results and optional session-owned artifacts. The
  [delegation guide](docs/DELEGATION.md) includes Codex and Claude Code
  registration and reproducible demos.
- Catalog-backed Flash and Pro aliases, MCP cancellation and elapsed-time
  progress, and a Bearer-authenticated loopback OpenAI-compatible proxy.
- Up to two independent read-only MCP jobs and rate-limited activity updates
  from supported Antigravity CLI versions.
- Opt-in tracked Git diffs and public-source research with bounded results.
- An external isolation launcher interface and a checker for its write policy.
  Guarded execution requires a verified launcher configured by the operator.

### Fixed

- Delegated document, Git and research calls no longer report a slow AGY startup
  probe as the task deadline. The `--help` probe now has 30 seconds, and a probe
  timeout says the task never started. Concurrent cold starts hit the old
  10-second limit in the D07 Claude Code benchmark.
- On Windows, direct-mode AGY runs and the version and help probes no longer
  open a console window when the bridge has none (an MCP host or a scheduled
  task). They start with `CREATE_NO_WINDOW`, and shell commands that AGY runs
  share that hidden console.

## [1.4.0] — 2026-11-05

### Added
- **Direct mode: no pty on agy ≥ 1.2.11.** Newer agy prints to a pipe (bug #76
  is gone; checked live on 1.5.0), so the bridge now spawns it on plain pipes
  with `--output-format json`. Older or unidentifiable agy keeps the pty path.
  Force either with `AGY_BRIDGE_MODE=direct|pty`.
- **JSON results.** `run_result()` returns an `AgyResult`: `.text`,
  `.conversation_id`, `.usage` (token counts) and `.denied`. `run()` still
  returns the text. A JSON `status` other than `SUCCESS` raises with agy's own
  error text (e.g. "invalid model selection ...") instead of a bare exit code.
- **Resume, mode, effort.** `conversation` (`--conversation ID`) continues an
  earlier run; the CLI and MCP results name the id to pass back. `mode`
  (`plan` | `accept-edits` | `auto`) and `effort` (`low` … `max`) map to agy's
  flags. `plan` is read-only, and agy may answer a task with a plan instead of
  doing it (seen on 1.5.0), so it is never a default. Over MCP, any mode
  but `plan` needs `AGY_BRIDGE_ALLOW_SKIP_PERMISSIONS=1`, like
  `skip_permissions`, because those modes approve agy's edits.
- **Heartbeat liveness** (`heartbeat` / `--heartbeat`). agy appends a line per
  step to a temp progress file, and each change counts as life. The idle bound
  then stays at 300 s even with a long `timeout`: a stalled run dies in minutes,
  a working one lives to the hard wall. On timeout the last progress lines are
  added to the partial output. Refused with `mode="plan"`, which blocks the
  writes the heartbeat needs.
- **Refused-write warning.** agy exits `0` when a permission rule blocks a
  file write; the refusal only appears in its reply (or `denied_actions`). The
  bridge now flags it: `AgyResult.denied`, plus a warning note in CLI and MCP
  output.
- Quota detection also matches "exhausted your", "usage limit" and
  "out of credits" (still only on a failed run).

### Fixed
- **A caller's `timeout` no longer dies at the idle bound.** `agy -p` prints
  nothing until its answer is ready; a web research call was silent for 218 s
  and the 120 s idle timer killed it even with `timeout=600`. When `timeout` is
  given and `idle_timeout` is not, the idle bound now equals `timeout` (library,
  CLI and MCP). The default idle bound is 300 s.
- **`agy_research` could not run long at all**: it took no `timeout`. It now
  takes `timeout` (default 900 s, also its idle bound) and `model`.
- Bad timeouts (`0`, negative, `NaN`, `inf`, `true`, `"soon"`) are refused
  before agy starts, instead of an instant kill or a timer that never fires.
  The CLI exits `2`. A bad `AGY_BRIDGE_*TIMEOUT` env value warns and falls back
  instead of crashing the MCP server at import.
- `agy_ask` refuses a missing or non-string `prompt` with a tool error.

### Added
- **Output cap, so one long agy run cannot flood the caller's context.** The MCP
  tools take `brief` (default `true`: agy is asked to end with a `SUMMARY:`
  block) and `max_chars` (default `AGY_BRIDGE_MAX_CHARS` or 4000; `0` = off).
  Past the cap the result is that summary, or the reply's tail, plus the path of
  a temp file holding the full text. Timeout and error output is capped too; the
  bridge's own notes never are. CLI: `--brief`, `--max-chars N` (off by default,
  so scripts see no change). Library: `cap_output()`, `BRIEF_INSTRUCTION`.

## [1.3.0] — 2026-09-25

### Changed
- **agy's exit status is no longer thrown away.** A non-zero exit, such as an
  unknown `--model`, bad auth or a crash, used to come back as ordinary text
  (the CLI exited `0`). `run()` now raises `AgyExitError` (`.returncode`,
  `.output`). The CLI prints agy's message and exits with agy's code. Callers
  that relied on getting text back from a failed run must catch the new error.
- Pty width raised from 200 to 2000 columns. At 200, agy's hard-wraps landed
  mid-word ("handl e the") once callers re-joined lines. On POSIX, the size is
  now also set on the pty itself (`TIOCSWINSZ`), not only through `COLUMNS`.

### Added
- `AgyQuotaError` (subclass of `AgyExitError`) when agy fails with a
  quota / rate-limit message (`429`, `RESOURCE_EXHAUSTED`, ...). `.reset_seconds`
  is parsed from prose like "resets in 4 hours and 50 minutes". The CLI exits
  `75` (EX_TEMPFAIL) and MCP replies are prefixed `[agy-mcp] QUOTA:`. Quota is
  only inferred on a non-zero exit, so an answer that merely discusses 429s is
  not misread.
- `skip_permissions` (library), `--skip-permissions` (CLI) and a
  `skip_permissions` MCP argument pass `--dangerously-skip-permissions`.
  Headless agy can't answer approval prompts and otherwise silently declines
  every edit while still exiting 0. The MCP argument is refused unless the
  server was started with `AGY_BRIDGE_ALLOW_SKIP_PERMISSIONS=1`.
- README notes that upstream bug #76 no longer reproduces on agy 1.2.11.

### Fixed
- MCP server garbled non-ASCII prompts on Windows. stdin was decoded with the
  locale codec (cp1252, or cp936/GBK on Chinese Windows, where the surrogates
  then crashed pywinpty). First fixed for the MCP server by @kingofotaku
  (88dc6c1). The same UTF-8 forcing now also covers stderr and the CLI.
- CLI crashed with `UnicodeEncodeError` when printing an answer containing
  e.g. `₹` or an emoji to a Windows pipe, losing the whole result.
- MCP server replied to notifications other than `notifications/initialized`
  (e.g. `notifications/cancelled`) with an error. JSON-RPC forbids any reply.
- MCP tool failures (timeout, quota, non-zero exit, agy missing) now set
  `isError: true`, so clients can tell them from answers.
- MCP `agy_research` with an empty query no longer runs agy.

## [1.2.1] — 2026-07-02

### Fixed
- `clean()` no longer mangles returned code: it used to `.strip()` every line
  and drop blank ones, destroying indentation and blank lines in any code agy
  returned. It now only trims lines that actually carried box-drawing/spinner
  glyphs; plain lines (including indentation and blank lines) pass through
  untouched aside from trailing whitespace.
- Windows: a child that exits with zero output could hang until the idle
  timeout fired a spurious `AgyTimeoutError`, because `pywinpty`'s reader
  thread doesn't reliably unblock on a silent exit. The poll loop now also
  breaks as soon as `proc.isalive()` is false.
- `build_argv()`'s inner `--print-timeout` had a hard floor of 30s that could
  meet or exceed a small custom `timeout`, defeating the margin meant to keep
  agy from being severed mid-write. It's now always kept strictly below the
  outer timeout.
- `from agy_headless_bridge import run, AgyNotFoundError, AgyTimeoutError`
  (as shown in the README) raised `ImportError` — `AgyTimeoutError` and
  `resolve_add_dirs` were never exported from `__init__.py`. Both are now
  exported.
- Version was hardcoded in four places (three of them stale). `__version__`
  is now read from installed package metadata (single source: `pyproject.toml`),
  and the MCP `initialize` response reports it instead of a hardcoded string.
  `server.json` bumped to match.

### Added
- MCP server now answers `ping` with an empty result instead of a
  `-32601 Method not found` error, and echoes back the client's requested
  `protocolVersion` in `initialize` when it matches ours.

## [1.2.0] — 2026-06-26

### Added
- **Intent-aware workspace.** New `resolve_add_dirs()` helper. `agy_ask` (MCP)
  and the CLI now default to adding the current directory so agy sees the repo
  without the caller having to remember `--add-dir` — but **research/Q&A calls
  do not**, since a repo only pollutes their context. Opt out of the default
  with CLI `--no-workspace` or MCP `workspace: "none"`; explicit `--add-dir`
  always wins. `agy_research` never attaches a workspace.
- **Idle timeout.** New `AGY_BRIDGE_IDLE_TIMEOUT` (default 120s) and CLI
  `--idle-timeout`. The bridge kills agy only after it has emitted nothing for
  the idle window — a task that keeps streaming output stays alive regardless of
  total elapsed time, while a genuinely hung agy dies fast. This is the
  in-process "is it still printing?" check, so the caller never has to poll.
- **Partial output on timeout.** New `AgyTimeoutError(partial=...)`. On idle or
  hard timeout the bridge now returns whatever agy produced before the kill
  instead of discarding it; CLI prints it and MCP appends it, both noting the
  session can be resumed with `agy -c`.
- MCP `agy_ask` gains `workspace` (`auto`/`none`) and `timeout` arguments — the
  MCP layer previously had no way to override the timeout at all.

### Changed
- Hard timeout is now an absolute **ceiling** (default 300s → **900s**), not the
  normal stop signal; the idle timer ends stalled runs. Both `_run_posix` and
  `_run_windows` poll in ~1s slices to enforce idle + hard bounds.

## [1.1.0] — 2026-06-26

### Added
- `run()` now accepts `add_dirs`, `model`, and `extra_args`. `add_dirs` maps to
  agy's `--add-dir` so agy operates on the **caller's repo** — without it,
  `agy -p` runs blind in its own scratch workspace and any delegated coding task
  silently does nothing. New `build_argv()` helper (testable without spawning).
- CLI gains `--add-dir` (repeatable), `--model`, and `--timeout`.
- MCP `agy_ask` tool gains optional `add_dir` (array) and `model` arguments.

### Changed
- Default timeout 180s → **300s** to match agy's own `--print-timeout` (5m); a
  real edit-plus-test task needs minutes. The bridge also passes agy an inner
  `--print-timeout` ~15s under the pty hard-kill so agy emits a clean message
  instead of being severed mid-write. Override via `$AGY_BRIDGE_TIMEOUT`.

### Fixed
- Delegated coding tasks failed because the bridge never forwarded a workspace
  dir to agy. Now fixed via `--add-dir`.

## [1.0.1] — 2026-06-13

### Added
- `server.json` + MCP-registry ownership token in the README, and a registry
  publish step in CI — lists the server on the official MCP registry. No runtime
  code change.

## [1.0.0] — 2026-06-13

First public release.

### Added
- Core pty bridge `run(prompt, timeout=180, agy_path=None)` that runs `agy -p`
  through a fresh pseudo-terminal so its stdout isn't dropped in non-TTY
  contexts (upstream bug #76).
- Cross-platform pty backends behind one API: ConPTY via `pywinpty` on Windows,
  stdlib `pty` on Linux/macOS.
- `clean()` — strips ANSI CSI/OSC escapes, collapses `\r` spinner repaints, and
  removes box-drawing / spinner TUI glyphs.
- CLI entry points: `agy-bridge` and `python -m agy_headless_bridge`.
- MCP stdio server (`python -m agy_headless_bridge.mcp_server`) exposing
  `agy_ask` and `agy_research`, with no MCP SDK dependency.
- `find_agy()` binary discovery: `$AGY_PATH` → `PATH` → OS defaults.
- Test suite (10 tests): `clean()`, arg validation, `find_agy()`, a stub-driven
  pty mechanics test (verifies the pty path on Windows ConPTY and Linux CI
  without needing `agy`), and a live `agy` round-trip that auto-skips when `agy`
  is absent.
- CI on Windows + Linux across Python 3.9 and 3.12; PyPI publish via OIDC
  Trusted Publishing.

### Verified
- Windows ConPTY path end-to-end against `agy` 1.0.6.
- POSIX pty mechanics on Linux CI (stub-driven).

### Known limitations
- The real `agy` round-trip on POSIX (Linux/macOS) is **not yet verified on
  hardware** — reports welcome.
- Model selection inside `agy` is out of scope (pair with the `antigravity-cc`
  Claude Code plugin).

[Unreleased]: https://github.com/rhishi99/agy-headless-bridge/compare/v1.6.1...HEAD
[1.6.1]: https://github.com/rhishi99/agy-headless-bridge/compare/v1.6.0...v1.6.1
[1.6.0]: https://github.com/rhishi99/agy-headless-bridge/compare/v1.5.1...v1.6.0
[1.5.1]: https://github.com/rhishi99/agy-headless-bridge/compare/v1.5.0...v1.5.1
[1.2.1]: https://github.com/rhishi99/agy-headless-bridge/releases/tag/v1.2.1
[1.2.0]: https://github.com/rhishi99/agy-headless-bridge/releases/tag/v1.2.0
[1.1.0]: https://github.com/rhishi99/agy-headless-bridge/releases/tag/v1.1.0
[1.0.1]: https://github.com/rhishi99/agy-headless-bridge/releases/tag/v1.0.1
[1.0.0]: https://github.com/rhishi99/agy-headless-bridge/releases/tag/v1.0.0
