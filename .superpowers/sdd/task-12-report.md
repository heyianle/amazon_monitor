# Task 12 — CLI 工具

**Status:** DONE

## Summary

Created `cli.py` with a Click-based CLI tool for the Amazon Monitor system.

## Commands implemented

| Command | Description |
|---------|-------------|
| `add --url/-u --interval/-i` | Add a monitoring task (product or store URL) |
| `status` | List all active monitoring rules |
| `remove --rule-id` | Remove a monitor rule (stub — needs implementation) |
| `daemon` | Start the monitoring daemon process |

## Architecture

- `create_context()` bootstraps DB, store service, and `AgentContext`
- `add` parses the URL via `parse_amazon_url()`, distinguishes product vs store, creates DB records
- `status` queries `get_enabled_rules()` and prints rule details
- `daemon` creates a `SchedulerAgent`, starts it, and runs the asyncio event loop until Ctrl+C

## Verification

- `python cli.py --help` — shows all commands
- `python cli.py add --url "https://www.amazon.com/dp/B0DEMOASIN" --interval 60` — creates rule
- `python cli.py status` — lists active rules
- `python cli.py daemon --help` — shows daemon help
- `python cli.py remove --help` — shows remove help

## Commit

`e0f97e3` — `feat: add CLI tool with add/status/daemon commands`
