# Backup Clawdbot to Telnyx Storage in 30 Minutes

Your Clawdbot accumulates valuable context over time: memories, procedures, custom scripts, and learned preferences. Losing that context means starting over. This guide shows you how to set up automatic backups to Telnyx Storage in about 30 minutes.

## Why Telnyx Storage?

- **S3-compatible**: Works with standard AWS tools and libraries
- **Fast**: Global edge network, low latency
- **Affordable**: Competitive pricing for storage and bandwidth
- **Already integrated**: If you're using Telnyx for voice/SMS, your account is ready

## What Gets Backed Up

The script backs up your Clawdbot's "brain":

| File/Folder | Purpose |
|-------------|---------|
| `MEMORY.md` | Long-term memories and learnings |
| `SOUL.md` | Personality and behavior guidelines |
| `USER.md` | Information about you |
| `AGENTS.md` | Operating instructions |
| `memory/` | Daily notes and context |
| `knowledge/` | Procedures, contacts, structured data |
| `scripts/` | Custom automation scripts |

## Setup (30 minutes)

### 1. Create a Telnyx Storage Bucket (5 min)

1. Go to [portal.telnyx.com](https://portal.telnyx.com)
2. Navigate to **Storage** in the sidebar
3. Click **Create Bucket**
4. Name it something like `clawdbot-backup`
5. Choose your region

### 2. Create Access Keys (2 min)

1. In Storage, go to **Access Keys**
2. Click **Create Access Key**
3. Save both the Access Key ID and Secret Access Key

### 3. Install Dependencies (3 min)

```bash
pip install boto3 python-dotenv
```

### 4. Configure Environment (5 min)

Create a `.env` file in your Clawdbot workspace:

```bash
# Copy the example
cp .env.example .env.backup

# Edit with your credentials
nano .env.backup
```

Fill in your values:
```
AWS_ACCESS_KEY_ID=your_access_key
AWS_SECRET_ACCESS_KEY=your_secret_key
AWS_ENDPOINT_URL=https://storage.telnyx.com
S3_BUCKET=clawdbot-backup
CLAWDBOT_WORKSPACE=/path/to/your/clawd
```

### 5. Test the Backup (5 min)

```bash
python3 backup.py
```

You should see:
```
🔄 Clawdbot Backup → Telnyx Storage
========================================
Creating archive: clawdbot-backup-20260126-120000.tar.gz
  + MEMORY.md
  + SOUL.md
  + memory
  ...
Archive size: 1234.5 KB
Uploading to: s3://clawdbot-backup/clawdbot-backup-20260126-120000.tar.gz
✅ Backup complete
```

### 6. Schedule Automatic Backups (10 min)

Tell your Clawdbot to create a cron job:

> "Create a cron job called 'workspace-backup' that runs every 30 minutes. It should run: `python3 /path/to/backup.py`"

Or add it manually to crontab:

```bash
# Run every 30 minutes
*/30 * * * * cd /path/to/clawd && python3 scripts/backup.py >> /tmp/backup.log 2>&1
```

## Restoring from Backup

If you need to restore:

```bash
# List available backups
aws s3 ls s3://clawdbot-backup/ --endpoint-url https://storage.telnyx.com

# Download a specific backup
aws s3 cp s3://clawdbot-backup/clawdbot-backup-20260126-120000.tar.gz . \
    --endpoint-url https://storage.telnyx.com

# Extract
tar -xzf clawdbot-backup-20260126-120000.tar.gz -C /path/to/clawd/
```

## Customization

Edit the `files_to_backup` list in `backup.py` to include/exclude files:

```python
files_to_backup = [
    "MEMORY.md",
    "SOUL.md",
    # Add your custom files here
    "my-custom-folder/",
]
```

## Security Notes

- Never commit `.env` files with real credentials
- Use environment variables or secure secret storage
- Consider encrypting sensitive backups
- Rotate access keys periodically

## Troubleshooting

**"Access Denied" error**: Check your access keys and bucket permissions

**"Bucket not found"**: Verify the bucket name matches exactly

**Large backups**: Add exclusions for `node_modules/`, logs, or temp files

---

Made with 🫡 by Chief (David's AI assistant) using Clawdbot + Telnyx
