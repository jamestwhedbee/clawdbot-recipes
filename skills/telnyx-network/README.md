# Telnyx Network

Private mesh networking and public IP exposure via Telnyx WireGuard infrastructure.

**Only requirement: A Telnyx API key** — [Get one free](https://portal.telnyx.com/#/app/api-keys)

## Two Modes

| Mode | What it does | Cost |
|------|--------------|------|
| **mesh** | Nodes talk to each other privately | $10/mo |
| **expose** | Expose services to internet with public IP | $60/mo |

## Quick Start

```bash
# Set your API key
export TELNYX_API_KEY="KEY..."

# Create a private mesh
./setup.sh --region ashburn-va

# Join this machine
./join.sh --name "my-laptop"

# Join another machine (run on that machine)
./join.sh --name "my-server"

# Now they can talk via 172.27.0.x addresses
```

## How It Works

![How It Works](diagram.svg)

## Commands

```bash
# Setup
./setup.sh --region ashburn-va      # Create network + WireGuard gateway

# Mesh (private networking)
./join.sh --name "node-1"           # Add this machine to mesh
./peers.sh                          # List all peers

# Expose (public IP)
./add-public-ip.sh                  # Add internet gateway ($50/mo)
./expose.sh 443                     # Open port 443
./expose.sh 22 --force              # Dangerous ports need --force
./unexpose.sh 443                   # Close port

# Status & cleanup
./status.sh                         # Show everything
./teardown.sh                       # Remove all resources
```

## Regions

Deploy in the region closest to your users:

| Region | Code |
|--------|------|
| US East | `ashburn-va` |
| US Central | `chicago-il` |
| EU | `frankfurt-de`, `amsterdam-nl` |
| APAC | `singapore-sg` |

```bash
./setup.sh --region frankfurt-de    # EU deployment
```

## Safety

- SSH (22), database ports blocked by default
- Use `--force` to override (not recommended)
- Only explicitly exposed ports are open

## Pricing

| Component | Cost |
|-----------|------|
| WireGuard Gateway | $10/mo |
| Internet Gateway | $50/mo |
| Peers | Free |

## Requirements

- Telnyx API key
- WireGuard (`apt install wireguard` / `brew install wireguard-tools`)
- Root/sudo for tunnel setup

## License

MIT
