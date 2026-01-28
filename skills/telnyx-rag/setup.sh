#!/bin/bash
#
# Telnyx RAG Memory - Setup Script
#
# Quick setup for semantic search over your Clawdbot workspace.
# Only requirement: TELNYX_API_KEY
#
# Usage: ./setup.sh [bucket-name]
#

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# Generate a unique default bucket name if not provided
# S3/Telnyx bucket names must be globally unique!
if [ -z "$1" ]; then
    RANDOM_SUFFIX=$(head -c 4 /dev/urandom | xxd -p)
    BUCKET="clawdbot-memory-${RANDOM_SUFFIX}"
else
    BUCKET="$1"
fi

echo ""
echo "🧠 Telnyx RAG Memory Setup"
echo "=========================="
echo ""
echo "Bucket: $BUCKET"
echo ""

# Make scripts executable
chmod +x "$SCRIPT_DIR/sync.py" "$SCRIPT_DIR/search.py" 2>/dev/null || true

# Check for Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is required but not installed."
    exit 1
fi

# Check credentials
echo "📋 Checking credentials..."
if [ -n "$TELNYX_API_KEY" ]; then
    echo "   ✓ TELNYX_API_KEY found in environment"
elif [ -f "$SCRIPT_DIR/.env" ]; then
    echo "   ✓ .env file found"
    source "$SCRIPT_DIR/.env"
else
    echo ""
    echo "   ⚠ No Telnyx API key found."
    echo ""
    echo "   Option 1: Set environment variable"
    echo "     export TELNYX_API_KEY=\"KEY....\""
    echo ""
    echo "   Option 2: Create .env file in this directory"
    echo "     echo 'TELNYX_API_KEY=KEY....' > $SCRIPT_DIR/.env"
    echo ""
    echo "   Get your API key at: https://portal.telnyx.com/#/app/api-keys"
    echo ""
    exit 1
fi

# Update config with bucket name
echo ""
echo "📝 Updating config.json..."
python3 -c "
import json
config_path = '$SCRIPT_DIR/config.json'
with open(config_path) as f:
    config = json.load(f)
config['bucket'] = '$BUCKET'
with open(config_path, 'w') as f:
    json.dump(config, f, indent=2)
print('   ✓ Bucket set to: $BUCKET')
"

# Step 1: Create bucket
echo ""
echo "Step 1: Creating bucket..."
python3 "$SCRIPT_DIR/sync.py" --create-bucket 2>&1 || true

# Step 2: Enable embeddings
echo ""
echo "Step 2: Enabling embeddings..."
python3 "$SCRIPT_DIR/sync.py" --enable-embeddings 2>&1 || true

# Step 3: Sync files
echo ""
echo "Step 3: Syncing workspace files..."
python3 "$SCRIPT_DIR/sync.py"

# Done
echo ""
echo "✅ Setup complete!"
echo ""
echo "Usage:"
echo "  Search:  ./search.py \"What do you know about X?\""
echo "  Sync:    ./sync.py"
echo "  Status:  ./sync.py --status"
echo ""
echo "Note: Embeddings may take 1-2 minutes to index."
echo "Test with: ./search.py \"test\""
echo ""
