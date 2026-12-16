# Compatibility

**Pinned runtime:** OpenCode v2.5.1
**Script runtime:** Python 3.9+ (stdlib only)
**Verified on:** 2026-12-11
**Scope:** the native surfaces this framework uses. Re-check after every upgrade.

## Discovery paths used

| Kind | Global | Project |
|---|---|---|
| Agents | `~/.config/opencode/agents/paf-*.md` | `.opencode/agents/` |
| Skills | `~/.config/opencode/skills/paf-*/SKILL.md` | `.opencode/skills/` |
| Commands | `~/.config/opencode/commands/paf/*.md` → `/paf/*` | `.opencode/commands/` |
| Config | `~/.config/opencode/opencode.json(c)` | `opencode.json(c)` or `.opencode/opencode.json(c)` |

## Native behavior relied on

- Markdown agents support `description`, `mode`, `steps`, `permissions`, and a prompt body.
- Subagents run with fresh context in child sessions and always run in the background. The parent receives a report when the child goes idle.
- `experimental.subagent_depth` defaults to 1, so a subagent cannot launch another subagent.
- `subagent` is a permission action; `explore` and `general` are built-in subagents.
- The built-in `explore` policy permits `shell`. It is not a hard read-only boundary.
- Commands support `description`, `agent`, `model`, `subagent`, `$ARGUMENTS` and `$1`-style arguments.
- Permissions are ordered rules (`action`, `resource`, `effect`); the last matching rule wins.
- `policies` can hard-deny an action after permission rules.
- `default_agent` selects the primary agent for new sessions; existing sessions keep their agent.
- OpenCode v2.5.1 config schema defines `agents` map entries as `Config.AgentEncoded`, whose `model` is either shorthand matching `^[^/#]+\/[^#]+(?:#[^#]+)?$` (`provider/model#variant`) or an object `{providerID, model, variant}`. For `opencode-go/deepseek-v4.1-flash` the models list declares effort variants `low`, `high` and `max`. The `request` overlay caveat below still applies: pin effort with the model variant, not a request overlay.

## Known caveats

- A background child that hits an `ask` permission can stall a phase. Pre-authorize routine test commands in project config.
- `default_agent` does not change sessions that already exist.
- V2 agent `request` overlays are preserved but not sent with model requests; set model settings on the provider or model instead.
- Project `.opencode` definitions can override global ones with the same ID. The `paf-` prefix makes that visible.

## Upgrade checklist

1. Install the candidate version.
2. Confirm agents, skills and commands are discovered.
3. Confirm subagent background behavior and depth.
4. Run `tests/phase1-smoke.sh`.
5. Record the new version here before changing the pin.
