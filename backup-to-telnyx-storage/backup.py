#!/usr/bin/env python3
"""
Backup Clawdbot workspace to Telnyx Storage (S3-compatible).

This script creates a compressed archive of your Clawdbot workspace
and uploads it to Telnyx Storage for safekeeping.

Setup:
1. Create a bucket in Telnyx Storage (portal.telnyx.com → Storage)
2. Create access keys (Storage → Access Keys)
3. Set environment variables (see .env.example)
4. Run this script manually or via cron

Requirements:
- Python 3.8+
- boto3: pip install boto3
- python-dotenv: pip install python-dotenv
"""

import os
import sys
import tarfile
import tempfile
from datetime import datetime
from pathlib import Path

try:
    import boto3
    from botocore.config import Config
except ImportError:
    print("Error: boto3 not installed. Run: pip install boto3")
    sys.exit(1)

try:
    from dotenv import load_dotenv
except ImportError:
    # dotenv is optional
    load_dotenv = None


def get_env(key: str, default: str = None) -> str:
    """Get environment variable with optional default."""
    value = os.environ.get(key, default)
    if value is None:
        print(f"Error: {key} environment variable not set")
        sys.exit(1)
    return value


def create_archive(workspace: Path, files_to_backup: list[str]) -> Path:
    """Create a tar.gz archive of specified files/directories."""
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    archive_name = f"clawdbot-backup-{timestamp}.tar.gz"
    archive_path = Path(tempfile.gettempdir()) / archive_name

    print(f"Creating archive: {archive_name}")
    
    with tarfile.open(archive_path, "w:gz") as tar:
        for item in files_to_backup:
            full_path = workspace / item
            if full_path.exists():
                print(f"  + {item}")
                tar.add(full_path, arcname=item)
            else:
                print(f"  - {item} (not found, skipping)")

    size_kb = archive_path.stat().st_size / 1024
    print(f"Archive size: {size_kb:.1f} KB")
    
    return archive_path


def upload_to_s3(archive_path: Path, bucket: str, endpoint: str) -> str:
    """Upload archive to S3-compatible storage."""
    s3 = boto3.client(
        "s3",
        endpoint_url=endpoint,
        aws_access_key_id=get_env("AWS_ACCESS_KEY_ID"),
        aws_secret_access_key=get_env("AWS_SECRET_ACCESS_KEY"),
        config=Config(signature_version="s3v4"),
    )

    key = archive_path.name
    print(f"Uploading to: s3://{bucket}/{key}")
    
    s3.upload_file(str(archive_path), bucket, key)
    
    return f"s3://{bucket}/{key}"


def main():
    # Load .env file if dotenv is available
    if load_dotenv:
        env_file = Path(__file__).parent / ".env"
        if env_file.exists():
            load_dotenv(env_file)
        # Also try workspace root
        workspace_env = Path(__file__).parent.parent / ".env.backup"
        if workspace_env.exists():
            load_dotenv(workspace_env)

    # Configuration
    workspace = Path(get_env("CLAWDBOT_WORKSPACE", str(Path.home() / "clawd")))
    bucket = get_env("S3_BUCKET", "clawdbot-backup")
    endpoint = get_env("AWS_ENDPOINT_URL", "https://storage.telnyx.com")

    # Files to backup (customize as needed)
    files_to_backup = [
        "AGENTS.md",
        "SOUL.md",
        "USER.md",
        "IDENTITY.md",
        "TOOLS.md",
        "MEMORY.md",
        "HEARTBEAT.md",
        "GUARDRAILS.md",
        "INTEGRATIONS.md",
        "memory",
        "knowledge",
        "scripts",
    ]

    print("🔄 Clawdbot Backup → Telnyx Storage")
    print("=" * 40)

    # Create archive
    archive_path = create_archive(workspace, files_to_backup)

    try:
        # Upload to S3
        s3_uri = upload_to_s3(archive_path, bucket, endpoint)
        print(f"✅ Backup complete: {s3_uri}")
    finally:
        # Cleanup temp file
        archive_path.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
