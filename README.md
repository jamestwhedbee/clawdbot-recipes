# Clawdbot Recipes

Skills and recipes for [Clawdbot](https://github.com/clawdbot/clawdbot) — your AI assistant platform.

## Skills

| Skill | Description | Requirements |
|-------|-------------|--------------|
| [telnyx-rag](skills/telnyx-rag/) | Semantic search over workspace files using Telnyx AI embeddings | Telnyx API Key |
| [telnyx-network](skills/telnyx-network/) | Private mesh networking + public IP exposure via WireGuard | Telnyx API Key |

## Installation

```bash
# Copy a skill to your Clawdbot workspace
cp -r skills/telnyx-rag ~/clawd/skills/

# Or use clawdhub (when available)
clawdhub install telnyx-rag
```

## Contributing

PRs welcome! Each skill should have:
- `README.md` — Quick overview
- `SKILL.md` — Full documentation  
- `setup.sh` — One-command setup

## License

MIT
