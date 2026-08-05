#!/usr/bin/env python
import sys
import argparse
from pathlib import Path
import json

from scraper import ScraperOrchestrator
from utils import get_logger, load_config

def main():
    parser = argparse.ArgumentParser(
        description="Tischtennis Training Content Scraper"
    )
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose logging")
    parser.add_argument("--dry-run", action="store_true", help="Don't write files")

    subparsers = parser.add_subparsers(dest="command", help="Command to execute")

    # scrape command
    scrape_parser = subparsers.add_parser("scrape", help="Scrape content sources")
    scrape_parser.add_argument("--all", action="store_true", help="Scrape all sources")
    scrape_parser.add_argument("--source", type=str, help="Scrape specific source")

    # update command
    update_parser = subparsers.add_parser("update", help="Update with new content")

    # search command
    search_parser = subparsers.add_parser("search", help="Search archive")
    search_parser.add_argument("--query", type=str, help="Search query")
    search_parser.add_argument("--technik", type=str, help="Filter by technique")

    # stats command
    stats_parser = subparsers.add_parser("stats", help="Show archive statistics")

    # check-duplicates command
    dup_parser = subparsers.add_parser("check-duplicates", help="Show duplicate tracking")

    args = parser.parse_args()

    # Setup logging
    if args.verbose:
        config = load_config()
        config["logging"]["level"] = "DEBUG"

    logger = get_logger("cli")

    if not args.command:
        parser.print_help()
        return 0

    # Execute commands
    try:
        if args.command == "scrape":
            return cmd_scrape(args)
        elif args.command == "update":
            return cmd_update(args)
        elif args.command == "search":
            return cmd_search(args)
        elif args.command == "stats":
            return cmd_stats(args)
        elif args.command == "check-duplicates":
            return cmd_check_duplicates(args)
        else:
            print(f"Unknown command: {args.command}")
            return 1

    except Exception as e:
        logger.error(f"Error: {e}", exc_info=True)
        return 1

def cmd_scrape(args):
    """Scrape command"""
    logger = get_logger("scraper")
    orchestrator = ScraperOrchestrator()

    logger.info("Starting scrape...")
    stats = orchestrator.scrape_all()

    print(f"\n✓ Scrape complete:")
    print(f"  New items: {stats['new']}")
    print(f"  Duplicates: {stats['duplicates']}")
    print(f"  Errors: {stats['errors']}")

    return 0

def cmd_update(args):
    """Update command (alias for scrape for now)"""
    return cmd_scrape(args)

def cmd_search(args):
    """Search archive"""
    logger = get_logger("search")

    index_path = Path("data/archive/index.json")
    if not index_path.exists():
        print("Error: Archive index not found. Run 'scrape' first.")
        return 1

    with open(index_path, 'r', encoding='utf-8') as f:
        index = json.load(f)

    items = index.get("items", [])

    # Filter
    if args.query:
        query_lower = args.query.lower()
        items = [i for i in items if query_lower in i["title"].lower() or query_lower in i.get("tags", [])]

    if args.technik:
        items = [i for i in items if args.technik in i["categories"].get("technik", [])]

    # Display
    print(f"Found {len(items)} items:")
    for item in items[:10]:
        print(f"  - {item['title']} ({item['source']})")

    if len(items) > 10:
        print(f"  ... and {len(items) - 10} more")

    return 0

def cmd_stats(args):
    """Show archive statistics"""
    logger = get_logger("stats")

    index_path = Path("data/archive/index.json")
    if not index_path.exists():
        print("Error: Archive index not found. Run 'scrape' first.")
        return 1

    with open(index_path, 'r', encoding='utf-8') as f:
        index = json.load(f)

    metadata = index.get("metadata", {})
    items = index.get("items", [])

    print("\n📊 Archive Statistics:")
    print(f"  Total items: {metadata.get('total_items', len(items))}")
    print(f"  Last updated: {metadata.get('last_update', 'Never')}")

    # Category breakdown
    categories = metadata.get("categories", {})
    print(f"\n  Techniques: {', '.join(categories.get('technik', []))}")
    print(f"  Phases: {', '.join(categories.get('trainingsphase', []))}")

    return 0

def cmd_check_duplicates(args):
    """Check duplicates"""
    logger = get_logger("dedup")

    dup_path = Path("data/archive/duplicates.json")
    if not dup_path.exists():
        print("No duplicates file found.")
        return 0

    with open(dup_path, 'r', encoding='utf-8') as f:
        dups = json.load(f)

    content_hashes = dups.get("content_hashes", {})
    duplicates = [h for h in content_hashes.values() if h["count"] > 1]

    if duplicates:
        print(f"Found {len(duplicates)} content hashes with multiple sources:")
        for dup in duplicates[:5]:
            print(f"  - {dup['id']}: {dup['sources']} (seen {dup['count']}x)")
    else:
        print("No duplicates detected.")

    return 0

if __name__ == "__main__":
    sys.exit(main())
