# Telnyx RAG Memory

Semantic search over your Clawdbot workspace using Telnyx Storage + AI embeddings.

**Only requirement: A Telnyx API key** — [Get one free](https://portal.telnyx.com/#/app/api-keys)

## Quick Start

```bash
# 1. Set your API key
export TELNYX_API_KEY="KEY..."

# 2. Run setup
./setup.sh

# 3. Search!
./search.py "What are my communication preferences?"
```

## How It Works

```
┌─────────────────┐     ┌─────────────────────────────┐
│  Your Workspace │     │     Telnyx Cloud            │
│  ├── memory/    │────▶│  Storage: your-bucket/      │
│  ├── knowledge/ │     │     └── (your files)        │
│  └── skills/    │     │              │              │
└─────────────────┘     │              ▼ auto-embed   │
                        │     Telnyx AI Embeddings    │
        Query ─────────▶│              │              │
                        │              ▼              │
        Results ◀───────│     Similarity Search       │
                        └─────────────────────────────┘
```

## Features

- 🔍 **Semantic search** — find info by meaning, not just keywords
- 📁 **Auto-indexes** your workspace (memory/, knowledge/, skills/)
- 🧠 **Telnyx AI embeddings** — no OpenAI/Google keys needed
- ⚡ **Fast** — sub-second search across all your files
- 🔄 **Easy sync** — one command to update

## Files

| File | Description |
|------|-------------|
| `setup.sh` | One-time setup (creates bucket, enables embeddings, syncs) |
| `search.py` | Semantic search CLI |
| `sync.py` | Sync files to Telnyx Storage |
| `config.json` | Customize what gets indexed |

## Usage

```bash
# Search
./search.py "meeting notes from last week"
./search.py "how to deploy" --num 10

# Sync after changes
./sync.py

# Check status
./sync.py --status
```

## Configuration

Edit `config.json`:

```json
{
  "bucket": "clawdbot-memory",
  "patterns": ["MEMORY.md", "memory/*.md", "knowledge/*.md"],
  "priority_prefixes": ["memory/"]
}
```

## For Clawdbot Users

Add to your `TOOLS.md`:

```markdown
## Semantic Memory
cd ~/skills/telnyx-rag && ./search.py "your query"
```

## License

MIT
