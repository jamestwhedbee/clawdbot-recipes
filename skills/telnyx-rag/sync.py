#!/usr/bin/env python3
"""
Telnyx RAG Memory - Sync Script

Syncs workspace files to Telnyx Storage for semantic search.
Files are auto-embedded by Telnyx AI when embeddings are enabled on the bucket.

Usage:
  ./sync.py                 # Sync all configured files
  ./sync.py --watch         # Watch for changes and sync in real-time
  ./sync.py --list          # List files in bucket
  ./sync.py --create-bucket # Create the memory bucket
  ./sync.py --status        # Check bucket and embedding status
"""

import os
import sys
import json
import hashlib
import hmac
import datetime
import urllib.request
import urllib.error
import subprocess
import time
import argparse
from pathlib import Path

# Default configuration (override via environment or config file)
DEFAULT_CONFIG = {
    "bucket": "chief-memory",
    "region": "us-central-1",
    "workspace": "/home/node/clawd",
    "patterns": [
        "MEMORY.md",
        "USER.md",
        "SOUL.md",
        "AGENTS.md",
        "TOOLS.md",
        "GUARDRAILS.md",
        "memory/*.md",
        "knowledge/*.json",
        "knowledge/*.md",
        "skills/*/SKILL.md",
        "docs/*.md",
    ],
    "exclude": [
        "*.tmp",
        "*~",
        ".git/*",
        "__pycache__/*",
    ],
    "priority_prefixes": ["memory/", "MEMORY.md"],  # Memory files prioritized in retrieval
}

def load_config():
    """Load configuration from file or defaults"""
    config_path = os.path.join(os.path.dirname(__file__), "config.json")
    if os.path.exists(config_path):
        with open(config_path) as f:
            user_config = json.load(f)
            return {**DEFAULT_CONFIG, **user_config}
    return DEFAULT_CONFIG

def load_credentials():
    """Load Telnyx API key from environment"""
    api_key = os.environ.get("TELNYX_API_KEY")
    if api_key:
        return api_key
    
    # Check for .env file in skill directory
    env_file = os.path.join(os.path.dirname(__file__), ".env")
    if os.path.exists(env_file):
        with open(env_file) as f:
            for line in f:
                line = line.strip()
                if line.startswith("TELNYX_API_KEY="):
                    return line.split("=", 1)[1].strip('"').strip("'")
    
    return None


def _load_credentials_legacy():
    """Legacy: Load from 1Password (kept for backward compat)"""
    workspace = os.environ.get("CLAWD_HOME", "/home/node/clawd")
    env_file = os.path.join(workspace, ".env.1password")
    
    if os.path.exists(env_file):
        with open(env_file) as f:
            for line in f:
                line = line.strip()
                if line.startswith("OP_SERVICE_ACCOUNT_TOKEN="):
                    token = line.split("=", 1)[1].strip('"').strip("'")
                    os.environ["OP_SERVICE_ACCOUNT_TOKEN"] = token
                    break
    
    if os.environ.get("OP_SERVICE_ACCOUNT_TOKEN"):
        try:
            result = subprocess.run(
                ["op", "read", "op://Shared-Chief-Secrets/Telnyx Storage API/TELNYX_API_KEY"],
                capture_output=True, text=True
            )
            if result.returncode == 0:
                return result.stdout.strip()
        except Exception as e:
            print(f"Warning: Could not load from 1Password: {e}")
    
    return None

# AWS Signature V4 helpers
def sign(key, msg):
    return hmac.new(key, msg.encode('utf-8'), hashlib.sha256).digest()

def get_signature_key(key, date_stamp, region_name, service_name):
    k_date = sign(('AWS4' + key).encode('utf-8'), date_stamp)
    k_region = sign(k_date, region_name)
    k_service = sign(k_region, service_name)
    k_signing = sign(k_service, 'aws4_request')
    return k_signing

def make_s3_request(method, bucket, key, payload=b'', content_type=None, config=None):
    """Make S3 API request with AWS Sig V4"""
    config = config or load_config()
    api_key = load_credentials()
    
    if not api_key:
        # Try legacy 1Password method
        api_key = _load_credentials_legacy()
    
    if not api_key:
        print("ERROR: No Telnyx API key found.")
        print("Set TELNYX_API_KEY environment variable or create .env file with:")
        print("  TELNYX_API_KEY=your-api-key")
        sys.exit(1)
    
    region = config["region"]
    
    # Telnyx uses API key as access key, placeholder for secret
    access_key = api_key
    secret_key = "placeholder"
    
    host = f"{bucket}.{region}.telnyxcloudstorage.com" if bucket else f"{region}.telnyxcloudstorage.com"
    path = f"/{key}" if key else "/"
    
    t = datetime.datetime.utcnow()
    amz_date = t.strftime('%Y%m%dT%H%M%SZ')
    date_stamp = t.strftime('%Y%m%d')
    
    payload_hash = hashlib.sha256(payload).hexdigest()
    
    canonical_headers = f'host:{host}\nx-amz-content-sha256:{payload_hash}\nx-amz-date:{amz_date}\n'
    signed_headers = 'host;x-amz-content-sha256;x-amz-date'
    canonical_request = f"{method}\n{path}\n\n{canonical_headers}\n{signed_headers}\n{payload_hash}"
    
    algorithm = 'AWS4-HMAC-SHA256'
    credential_scope = f"{date_stamp}/{region}/s3/aws4_request"
    string_to_sign = f"{algorithm}\n{amz_date}\n{credential_scope}\n{hashlib.sha256(canonical_request.encode()).hexdigest()}"
    
    signing_key = get_signature_key(secret_key, date_stamp, region, 's3')
    signature = hmac.new(signing_key, string_to_sign.encode(), hashlib.sha256).hexdigest()
    
    auth = f"{algorithm} Credential={access_key}/{credential_scope}, SignedHeaders={signed_headers}, Signature={signature}"
    
    headers = {
        'x-amz-date': amz_date,
        'x-amz-content-sha256': payload_hash,
        'Authorization': auth
    }
    if content_type:
        headers['Content-Type'] = content_type
    if payload:
        headers['Content-Length'] = str(len(payload))
    
    url = f"https://{host}{path}"
    req = urllib.request.Request(url, data=payload if payload else None, headers=headers, method=method)
    
    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            return response.status, response.read().decode('utf-8', errors='ignore')
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode('utf-8', errors='ignore')

def make_api_request(method, endpoint, payload=None):
    """Make Telnyx API request (for embeddings)"""
    api_key = load_credentials()
    
    url = f"https://api.telnyx.com/v2/{endpoint}"
    data = json.dumps(payload).encode() if payload else None
    
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    
    try:
        with urllib.request.urlopen(req, timeout=60) as response:
            return response.status, json.loads(response.read().decode())
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode('utf-8', errors='ignore')

def create_bucket(config):
    """Create the memory bucket"""
    bucket = config["bucket"]
    region = config["region"]
    
    print(f"Creating bucket: {bucket}")
    
    bucket_config = f'''<?xml version="1.0" encoding="UTF-8"?>
<CreateBucketConfiguration xmlns="http://s3.amazonaws.com/doc/2006-03-01/">
  <LocationConstraint>{region}</LocationConstraint>
</CreateBucketConfiguration>'''
    
    # For bucket creation, use regional endpoint without bucket prefix
    api_key = load_credentials()
    host = f"{region}.telnyxcloudstorage.com"
    path = f"/{bucket}"
    
    t = datetime.datetime.utcnow()
    amz_date = t.strftime('%Y%m%dT%H%M%SZ')
    date_stamp = t.strftime('%Y%m%d')
    
    payload = bucket_config.encode()
    payload_hash = hashlib.sha256(payload).hexdigest()
    
    canonical_headers = f'host:{host}\nx-amz-content-sha256:{payload_hash}\nx-amz-date:{amz_date}\n'
    signed_headers = 'host;x-amz-content-sha256;x-amz-date'
    canonical_request = f"PUT\n{path}\n\n{canonical_headers}\n{signed_headers}\n{payload_hash}"
    
    algorithm = 'AWS4-HMAC-SHA256'
    credential_scope = f"{date_stamp}/{region}/s3/aws4_request"
    string_to_sign = f"{algorithm}\n{amz_date}\n{credential_scope}\n{hashlib.sha256(canonical_request.encode()).hexdigest()}"
    
    signing_key = get_signature_key("placeholder", date_stamp, region, 's3')
    signature = hmac.new(signing_key, string_to_sign.encode(), hashlib.sha256).hexdigest()
    
    auth = f"{algorithm} Credential={api_key}/{credential_scope}, SignedHeaders={signed_headers}, Signature={signature}"
    
    headers = {
        'x-amz-date': amz_date,
        'x-amz-content-sha256': payload_hash,
        'Authorization': auth,
        'Content-Type': 'application/xml',
        'Content-Length': str(len(payload))
    }
    
    url = f"https://{host}{path}"
    req = urllib.request.Request(url, data=payload, headers=headers, method='PUT')
    
    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            status = response.status
    except urllib.error.HTTPError as e:
        status = e.code
    
    if status in [200, 204]:
        print(f"✅ Bucket '{bucket}' created successfully")
        return True
    elif status == 409:
        print(f"ℹ️  Bucket '{bucket}' already exists")
        return True
    else:
        print(f"❌ Failed to create bucket: {status}")
        return False

def list_bucket_files(config):
    """List files in the bucket"""
    bucket = config["bucket"]
    status, body = make_s3_request('GET', bucket, '', config=config)
    
    if status == 200:
        import re
        files = re.findall(r'<Key>([^<]+)</Key>', body)
        sizes = re.findall(r'<Size>([^<]+)</Size>', body)
        
        print(f"\n📁 Files in {bucket} ({len(files)}):\n")
        for i, f in enumerate(files):
            size = int(sizes[i]) if i < len(sizes) else 0
            size_str = f"{size/1024:.1f}KB" if size > 1024 else f"{size}B"
            print(f"  {f} ({size_str})")
        return files
    elif status == 404:
        print(f"❌ Bucket '{bucket}' not found. Run: ./sync.py --create-bucket")
        return []
    else:
        print(f"❌ Error listing bucket: {status}")
        return []

def get_files_to_sync(config):
    """Get list of files to sync based on patterns"""
    workspace = Path(config["workspace"])
    files = []
    
    for pattern in config["patterns"]:
        for path in workspace.glob(pattern):
            if path.is_file():
                rel_path = path.relative_to(workspace)
                
                # Check exclusions
                excluded = False
                for excl in config.get("exclude", []):
                    if path.match(excl):
                        excluded = True
                        break
                
                if not excluded:
                    files.append((path, str(rel_path)))
    
    return files

def upload_file(local_path, s3_key, config):
    """Upload a single file to S3"""
    with open(local_path, 'rb') as f:
        payload = f.read()
    
    # Determine content type
    if s3_key.endswith('.md'):
        content_type = 'text/markdown'
    elif s3_key.endswith('.json'):
        content_type = 'application/json'
    else:
        content_type = 'text/plain'
    
    status, _ = make_s3_request('PUT', config["bucket"], s3_key, payload, content_type, config)
    return status in [200, 204]

def sync_files(config, verbose=True):
    """Sync all configured files to the bucket"""
    files = get_files_to_sync(config)
    
    if verbose:
        print(f"\n🔄 Syncing {len(files)} files to {config['bucket']}\n")
    
    success = 0
    failed = 0
    
    for local_path, s3_key in files:
        if upload_file(local_path, s3_key, config):
            success += 1
            if verbose:
                print(f"  ✓ {s3_key}")
        else:
            failed += 1
            if verbose:
                print(f"  ✗ {s3_key}")
    
    if verbose:
        print(f"\n✅ Synced: {success} | Failed: {failed}")
    
    return success, failed

def enable_embeddings(config):
    """Enable embeddings on the bucket"""
    print(f"\n🧠 Enabling embeddings on bucket: {config['bucket']}")
    
    status, response = make_api_request('POST', 'ai/embeddings', {
        "bucket_name": config["bucket"]
    })
    
    if status in [200, 201, 202]:
        print("✅ Embeddings enabled/triggered successfully")
        if isinstance(response, dict):
            print(f"   Status: {response.get('data', {}).get('status', 'processing')}")
        return True
    else:
        print(f"❌ Failed to enable embeddings: {status}")
        print(f"   Response: {response}")
        return False

def check_status(config):
    """Check bucket and embedding status"""
    print(f"\n📊 Status for bucket: {config['bucket']}\n")
    
    # Check bucket exists
    status, _ = make_s3_request('HEAD', config["bucket"], '', config=config)
    if status == 200:
        print("  ✓ Bucket exists")
    else:
        print("  ✗ Bucket not found")
        return
    
    # List files
    files = list_bucket_files(config)
    print(f"\n  📁 Files indexed: {len(files)}")
    
    # Check embedding status (via similarity search test)
    print("\n  🧠 Testing embeddings...")
    test_status, test_response = make_api_request('POST', 'ai/embeddings/similarity-search', {
        "bucket_name": config["bucket"],
        "query": "test",
        "num_docs": 1
    })
    
    if test_status == 200:
        print("  ✓ Embeddings active and searchable")
    elif test_status == 404:
        print("  ⚠ Embeddings not enabled. Run: ./sync.py --enable-embeddings")
    else:
        print(f"  ? Embedding status unclear: {test_status}")

def watch_files(config):
    """Watch for file changes and sync in real-time"""
    print(f"\n👁 Watching for changes in {config['workspace']}")
    print("   Press Ctrl+C to stop\n")
    
    # Track file modification times
    mtimes = {}
    
    try:
        while True:
            files = get_files_to_sync(config)
            changed = []
            
            for local_path, s3_key in files:
                mtime = local_path.stat().st_mtime
                if s3_key not in mtimes or mtimes[s3_key] != mtime:
                    if s3_key in mtimes:  # Don't sync on first pass
                        changed.append((local_path, s3_key))
                    mtimes[s3_key] = mtime
            
            for local_path, s3_key in changed:
                if upload_file(local_path, s3_key, config):
                    print(f"  ↑ {s3_key}")
                else:
                    print(f"  ✗ {s3_key}")
            
            time.sleep(2)  # Check every 2 seconds
    except KeyboardInterrupt:
        print("\n\n👋 Stopped watching")

def main():
    parser = argparse.ArgumentParser(description="Telnyx RAG Memory Sync")
    parser.add_argument("--watch", "-w", action="store_true", help="Watch for changes")
    parser.add_argument("--list", "-l", action="store_true", help="List bucket files")
    parser.add_argument("--create-bucket", action="store_true", help="Create the bucket")
    parser.add_argument("--enable-embeddings", action="store_true", help="Enable embeddings")
    parser.add_argument("--status", "-s", action="store_true", help="Check status")
    parser.add_argument("--config", "-c", help="Path to config file")
    
    args = parser.parse_args()
    config = load_config()
    
    print("\n🧠 Telnyx RAG Memory Sync\n" + "="*40)
    
    if args.create_bucket:
        create_bucket(config)
    elif args.enable_embeddings:
        enable_embeddings(config)
    elif args.list:
        list_bucket_files(config)
    elif args.status:
        check_status(config)
    elif args.watch:
        # Initial sync then watch
        sync_files(config)
        watch_files(config)
    else:
        sync_files(config)

if __name__ == "__main__":
    main()
