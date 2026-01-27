#!/usr/bin/env python3
"""
Telnyx RAG Memory - Semantic Search

Search your memory files using Telnyx AI similarity search.

Usage:
  ./search.py "What are David's preferences?"
  ./search.py "When did we set up voice calls?" --num 3
  ./search.py "project timeline" --json
  ./search.py "meetings" --priority   # Prioritize knowledge/ and skills/
"""

import os
import sys
import json
import urllib.request
import urllib.error
import subprocess
import argparse
from pathlib import Path

# Default configuration
DEFAULT_CONFIG = {
    "bucket": "chief-memory",
    "region": "us-central-1",
    "workspace": "/home/node/clawd",
    "priority_prefixes": ["memory/", "MEMORY.md"],
    "default_num_docs": 5,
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
    """Load Telnyx API key from environment or .env file"""
    # Check environment first
    if os.environ.get("TELNYX_API_KEY"):
        return os.environ["TELNYX_API_KEY"]
    
    # Check for .env file in skill directory
    env_file = os.path.join(os.path.dirname(__file__), ".env")
    if os.path.exists(env_file):
        with open(env_file) as f:
            for line in f:
                line = line.strip()
                if line.startswith("TELNYX_API_KEY="):
                    return line.split("=", 1)[1].strip('"').strip("'")
    
    print("ERROR: No Telnyx API key found", file=sys.stderr)
    print("Set TELNYX_API_KEY environment variable or create .env file with:", file=sys.stderr)
    print("  TELNYX_API_KEY=your-api-key", file=sys.stderr)
    sys.exit(1)

def similarity_search(query, num_docs=5, config=None):
    """Search memory using Telnyx similarity search API"""
    config = config or load_config()
    api_key = load_credentials()
    
    url = "https://api.telnyx.com/v2/ai/embeddings/similarity-search"
    
    payload = json.dumps({
        "bucket_name": config["bucket"],
        "query": query,
        "num_docs": num_docs
    }).encode()
    
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    
    req = urllib.request.Request(url, data=payload, headers=headers, method='POST')
    
    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            return json.loads(response.read().decode())
    except urllib.error.HTTPError as e:
        error_body = e.read().decode('utf-8', errors='ignore')
        return {"error": f"HTTP {e.code}", "details": error_body}
    except Exception as e:
        return {"error": str(e)}

def prioritize_results(results, priority_prefixes):
    """Re-rank results to prioritize certain directories"""
    if not results or "data" not in results:
        return results
    
    def priority_score(doc):
        metadata = doc.get("metadata", {})
        filename = metadata.get("filename", doc.get("file_name", ""))
        for i, prefix in enumerate(priority_prefixes):
            if filename.startswith(prefix):
                return i  # Lower = higher priority
        return len(priority_prefixes)  # Non-priority files last
    
    def get_certainty(doc):
        metadata = doc.get("metadata", {})
        return metadata.get("certainty", doc.get("certainty", 0))
    
    # Sort by priority first, then by certainty
    results["data"] = sorted(
        results["data"],
        key=lambda d: (priority_score(d), -get_certainty(d))
    )
    
    return results

def format_results(results, max_content_chars=500):
    """Format search results for display"""
    if "error" in results:
        return f"❌ Error: {results['error']}\n{results.get('details', '')}"
    
    if "data" not in results or not results["data"]:
        return "No results found."
    
    output = []
    for i, doc in enumerate(results["data"], 1):
        # Handle both API response formats
        metadata = doc.get("metadata", {})
        certainty = metadata.get("certainty", doc.get("certainty", 0))
        filename = metadata.get("filename", doc.get("file_name", "unknown"))
        content = doc.get("document_chunk", doc.get("content", ""))[:max_content_chars]
        distance = doc.get("distance", 0)
        
        # Certainty indicator
        if certainty >= 0.9:
            conf = "🟢"
        elif certainty >= 0.85:
            conf = "🟡"
        else:
            conf = "🔴"
        
        output.append(f"--- Result {i} {conf} (certainty: {certainty:.3f}) ---")
        output.append(f"Source: {filename}")
        output.append(f"\n{content}")
        if len(doc.get("document_chunk", doc.get("content", ""))) > max_content_chars:
            output.append("...[truncated]")
        output.append("")
    
    return "\n".join(output)

def search_memory(query, num_docs=5, output_json=False, prioritize=True, config=None):
    """Main search function"""
    config = config or load_config()
    
    results = similarity_search(query, num_docs, config)
    
    if prioritize and "data" in results:
        results = prioritize_results(results, config.get("priority_prefixes", []))
    
    if output_json:
        return json.dumps(results, indent=2)
    else:
        return format_results(results)

def main():
    parser = argparse.ArgumentParser(description="Search memory with Telnyx RAG")
    parser.add_argument("query", nargs="*", help="Search query")
    parser.add_argument("--num", "-n", type=int, default=5, help="Number of results")
    parser.add_argument("--json", "-j", action="store_true", help="Output as JSON")
    parser.add_argument("--no-priority", action="store_true", help="Don't prioritize results")
    parser.add_argument("--full", "-f", action="store_true", help="Show full content")
    
    args = parser.parse_args()
    
    if not args.query:
        parser.print_help()
        sys.exit(1)
    
    query = " ".join(args.query)
    config = load_config()
    
    if not args.json:
        print(f"\n🔍 Searching: \"{query}\"\n")
    
    results = similarity_search(query, args.num, config)
    
    if not args.no_priority and "data" in results:
        results = prioritize_results(results, config.get("priority_prefixes", []))
    
    if args.json:
        print(json.dumps(results, indent=2))
    else:
        max_chars = 10000 if args.full else 500
        print(format_results(results, max_chars))

if __name__ == "__main__":
    main()
