# Plannotator: outbound features off by default (2026-12-16)

User decision: turn off every Plannotator feature that sends data out (sharing above all), and telemetry, as the default.

## Settings (outside the repo; backups in ~/.claude/backups/)
- `~/.zshenv`: `PLANNOTATOR_SHARE=disabled`; `PLANNOTATOR_SHARE_URL`, `PLANNOTATOR_PASTE_URL`, `PLANNOTATOR_GUIDE_SHARE_URL` = `http://127.0.0.1:9` (second lock); `PLANNOTATOR_AI=disabled`; `PLANNOTATOR_JINA=0`; `PLANNOTATOR_UPDATE_CHECK=0`; `PLANNOTATOR_AUTO_UPDATE=0`; `PLANNOTATOR_SKIP_CLAUDE_PLUGIN_UPDATE=1`; `PLANNOTATOR_GIT_REMOTE_CHECK=0`; `PLANNOTATOR_PACKAGE_LOOKUP=0`; `PLANNOTATOR_ICON_SETS_URL=off`; `DO_NOT_TRACK=1`; `NO_ANON_PING=1`; `DISABLE_TELEMETRY=1`; `HF_HUB_DISABLE_TELEMETRY=1`.
- `~/.plannotator/config.json`: `share: "disabled"`, `jina/updateCheck/autoUpdate/gitRemoteCheck/usageMetrics: false`, `packageChanges.lookup: false` (applies even when a process does not read ~/.zshenv; the daily ping has no config key, only env).

## Sources
- plannotator 0.29.29 binary: `resolveSharingEnabled` (env `PLANNOTATOR_SHARE` then `config.share`), `dailyPingEndpoint` = `https://ping.plannotator.ai/ping`, `dailyPingOff` → `parseTelemetryEnvOff` (`NO_ANON_PING`, CI vars), `usageMetricsOff` (`DO_NOT_TRACK`, `NO_ANON_PING`, `config.usageMetrics === false`), `resolveUpdateCheck` (env, `config.updateCheck`, default true), `resolveAIEnabled` (`PLANNOTATOR_AI !== "disabled"`).
- The official privacy page (https://docs.plannotator.ai/open-source/reference/privacy-and-data-flow.md, verified Aug 2026) says the OSS build sends no telemetry and the release check cannot be disabled; the 0.29.29 binary has a daily ping and an update-check switch, so the page is older than the binary.
- Self-hosting: https://docs.plannotator.ai/open-source/self-hosting.md: "Plannotator has two self-hostable services for the deprecated OSS share-link flow" (static share portal, paste service with Bun filesystem or Cloudflare Worker targets; no authentication). Not needed for local or LAN review.

## Checks (fresh zsh, test file, port 19450/19451)
- `/api/plan`: `sharingEnabled: false`, `shareBaseUrl`/`pasteApiUrl` `http://127.0.0.1:9`, `serverConfig.updateCheck/autoUpdate: false`, `packageChanges.lookup: false`.
- `/api/ai/capabilities`: `{"available":false,"providers":[]}`; with `PLANNOTATOR_AI` emptied on 19451 it lists `claude-agent-sdk` (control).
- `lsof -a -p <pid> -i` after ~20 s: no non-loopback connections.

## Limits
- Settings apply to processes started from zsh after the change, or that read `~/.plannotator/config.json`. Sessions already running keep their old environment.
- Content the reviewed HTML or Markdown references itself (remote images, fonts, scripts) is still fetched by the browser; choosing a hosted code-review font contacts Google Fonts.
