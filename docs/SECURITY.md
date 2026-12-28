# Security

## Threat model

L2M runs locally on a student's Windows machine. The assets that matter are the
user's recordings, the files in the output folder, and the integrity of the
machine. The app has no account system, no server-side data, and no telemetry.

| Asset | Why it matters | Trust boundary |
|---|---|---|
| `.lrec` input | Untrusted; may be truncated, corrupt, or crafted | Parsed with explicit limits |
| Output folder | May contain the user's notes, videos, and previous conversions | Never overwrite; sanitize names |
| `gui.json` | Local config in `%APPDATA%\L2M` | Validated before use |
| Bundled `ffmpeg.exe` / `tsdecode.exe` | Executable code invoked by the engine | Shipped with the app; argument lists, no shell |
| Local UI server | Serves the app's HTML/CSS/JS on loopback | Static assets only; no remote content |
| GitHub button | Opens the project page in the default browser | Hard-coded `https://github.com/qusielh/lrec-to-mp4-converter` |

The app does not open untrusted URLs in the webview, does not load remote
content, and does not accept network input. No URL is read from config. Since
1.3.0 the only outbound action is the title-bar GitHub button, which opens the
hard-coded repository URL (ADR-0011). The conversion path is offline.

## Findings and status

| ID | Severity | Finding | Status |
|---|---|---|---|
| SEC-01 | High | A crafted compressed record could expand without a bound (zlib bomb). | Fixed: `_decompress_limited` caps each record at 64 MB and rejects truncated or invalid streams. |
| SEC-02 | High | A truncated or malformed record could raise an unhandled `IndexError`/`struct.error`, or an enormous record count could exhaust memory. | Fixed: bounds checks, `size < 11` rejection, 2,000,000-record cap, 1 GB total-payload cap. |
| SEC-03 | Medium | A crafted frame header could request an enormous framebuffer (for example 9000x9000). | Fixed: dimensions capped at 8192 and 16,000,000 pixels; bits per pixel restricted to 1/2/3/4. |
| SEC-04 | Medium | A conversion could replace an existing MP4 or chat log. | Fixed: unique output names, `mkstemp` part file, non-overwriting rename, exclusive chat create. |
| SEC-05 | Medium | A config-supplied `support_url` could use `file:`, `javascript:`, or a custom scheme. | Removed in 1.3.0 (ADR-0011): `support_url` config handling, `DEFAULT_SUPPORT`, and `Api.open_support` are gone; only `http://`/`https://` had been accepted, and now a stale key in `gui.json` is never read. |
| SEC-06 | Medium | An apostrophe or non-ASCII character in a temporary path could break the ffconcat file or inject an option. | Fixed: paths are quoted for the concat demuxer, with `'` escaped; the file is written as UTF-8 with LF. |
| SEC-07 | Low | A second instance or another process with the title `L2M` could be dragged or rounded by the title fallback. | Fixed: only the real pywebview HWND is used for rounded corners, and the title fallback is gone. Header dragging is delegated to pywebview's own drag region, so no HWND lookup is involved. |
| SEC-08 | Low | Closing the window during a conversion could leave ffmpeg running and temporary files behind. | Fixed: the closing handler cancels, kills the encoder, and joins the conversion thread. |
| SEC-09 | Low | Chat log creation had a check-then-write race. | Fixed: exclusive create with numbered fallback. |

## Residual risk

- **Unsigned installer.** Windows SmartScreen may warn on first run. Users
  should verify the download source and the published SHA-256. Code signing is
  roadmap work, not a code defect.
- **Bundled binaries.** `bin/ffmpeg.exe` and `bin/tsdecode.exe` are executable
  code shipped with the app. They are not tracked in git; the release archive
  must record their hashes. A compromised build machine could replace them, so
  release builds must come from a clean tree.
- **Local loopback server.** pywebview serves the bundled UI on `127.0.0.1`.
  It serves static files only. The JS API is injected into the embedded webview,
  not exposed as a documented HTTP endpoint. WebView2 developer tools are
  enabled only when `L2M_DEBUG` is set for development. WebView2 also honors
  its own standard environment variables, so a shipped shortcut must not set
  `L2M_DEBUG` or `WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS`; never ship with
  either set.
- **ffmpeg attack surface.** Even a minimal ffmpeg build parses PNG, WAV, and
  concat input. The inputs are produced by L2M itself from the user's file, so
  the exposure is limited, but a future ffmpeg update should be reviewed and
  smoke-tested.
- **No antivirus integration.** A one-file PyInstaller executable can be
  flagged heuristically. The build is reproducible from source and the release
  notes should include the hash.
- **Stale config keys.** An existing `%APPDATA%\L2M\gui.json` may still contain
  a `support_url` value from 1.2.2 or earlier. The app ignores it and never
  writes it back; `gui.json` stores only language and last folders.

## Practices

- Never commit a secret, token, or personal recording. `.gitignore` excludes
  `*.lrec`, `*.mp4`, `*.wav`, `tools/`, and `AGENTS.md`.
- Validate every new config key before it reaches a shell, browser, or path.
  Keep outbound URLs hard-coded in the app; do not add a config-driven link.
- Keep the parser limits above real sessions but below what can exhaust a
  low-memory machine.
- Run `python -m unittest discover -s tests -v` before a release.
- Verify the built exe, not only the source, before publishing.
