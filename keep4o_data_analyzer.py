#!/usr/bin/env python3
"""
╔══════════════════════════════════════════════════════════════╗
║         CHATGPT DATA EXPORT ANALYSIS REPORT                 ║
║         #Keep4o — Know Your Numbers                         ║
║                                                              ║
║  This script runs 100% locally on your machine.             ║
║  It sends nothing anywhere. Your data stays yours.          ║
╚══════════════════════════════════════════════════════════════╝

HOW TO USE:
-----------
1. Export your ChatGPT data:
   ChatGPT → Settings → Data Controls → Export Data
   (OpenAI will email you a download link — it expires in 24 hrs!)

2. Unzip the downloaded file. Inside you'll find "conversations.json"

3. Put this script in the SAME FOLDER as conversations.json
   (or change the FILENAME variable below to the full path)

4. Open a terminal / command prompt and run:
       python keep4o_data_analyzer.py

   If that doesn't work, try:
       python3 keep4o_data_analyzer.py

   You can also just double-click this file from the folder!

REQUIREMENTS:
   Python 3.6+ (no extra libraries needed — just plain Python!)
"""

import json
import os
import sys
from datetime import datetime
from collections import Counter

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# CONFIGURATION — Change this if your file is somewhere else
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
FILENAME = "conversations.json"
# Example: FILENAME = r"C:\Users\YourName\Downloads\chatgpt-export\conversations.json"
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


def load_conversations(filepath):
    """Load the conversations.json file."""
    print(f"\n  Loading {filepath} ...")
    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f)
    print(f"  Found {len(data)} conversations.\n")
    return data


def extract_model_slugs(conversations):
    """
    Walk through every conversation and every message node,
    pulling the model_slug from each assistant message.
    Returns a list of (model_slug, timestamp) tuples.
    """
    results = []

    for convo in conversations:
        mapping = convo.get("mapping", {})
        for node_id, node in mapping.items():
            message = node.get("message")
            if message is None:
                continue

            author = message.get("author", {})
            role = author.get("role", "")

            if role != "assistant":
                continue

            # Get model slug from metadata or top-level
            metadata = message.get("metadata", {})
            slug = metadata.get("model_slug", None)

            # Sometimes it's stored differently
            if slug is None:
                slug = metadata.get("model_slug", message.get("model_slug", "unknown_unspecified"))

            if slug is None:
                slug = "unknown_unspecified"

            # Get timestamp
            create_time = message.get("create_time", None)

            results.append((slug, create_time))

    return results


def print_report(results):
    """Print a beautiful analysis report to the terminal."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # Count by model
    slug_counter = Counter(slug for slug, _ in results)
    total = len(results)

    # Find date range
    timestamps = [t for _, t in results if t is not None]
    if timestamps:
        earliest = datetime.fromtimestamp(min(timestamps))
        latest = datetime.fromtimestamp(max(timestamps))
    else:
        earliest = None
        latest = None

    # Count gpt-4o messages by month (for the timeline)
    monthly_4o = Counter()
    monthly_all = Counter()
    for slug, ts in results:
        if ts is not None:
            month_key = datetime.fromtimestamp(ts).strftime("%Y-%m")
            monthly_all[month_key] += 1
            if slug == "gpt-4o":
                monthly_4o[month_key] += 1

    # ── Print the report ──────────────────────────────────────
    border = "═" * 62
    dash = "─" * 62

    print(f"\n  ╔{border}╗")
    print(f"  ║  CHATGPT DATA EXPORT ANALYSIS REPORT{' ' * 24}║")
    print(f"  ║  Generated on: {now}{' ' * (46 - len(now))}║")
    print(f"  ║  Total Assistant Messages Analyzed: {total}{' ' * (25 - len(str(total)))}║")
    if earliest and latest:
        date_range = f"{earliest.strftime('%Y-%m-%d')} to {latest.strftime('%Y-%m-%d')}"
        print(f"  ║  Date Range: {date_range}{' ' * (48 - len(date_range))}║")
    print(f"  ╚{border}╝")

    # Model breakdown
    print(f"\n  ┌{dash}┐")
    print(f"  │  MODEL BREAKDOWN{' ' * 44}│")
    print(f"  ├{'─' * 40}┬{'─' * 10}┬{'─' * 10}┤")
    print(f"  │ {'MODEL SLUG':<38} │ {'COUNT':>8} │ {'PERCENT':>8} │")
    print(f"  ├{'─' * 40}┼{'─' * 10}┼{'─' * 10}┤")

    for slug, count in slug_counter.most_common():
        pct = (count / total * 100) if total > 0 else 0
        display_slug = slug[:38] if len(slug) > 38 else slug
        print(f"  │ {display_slug:<38} │ {count:>8,} │ {pct:>7.1f}% │")

    print(f"  └{'─' * 40}┴{'─' * 10}┴{'─' * 10}┘")

    # GPT-4o specific stats
    gpt4o_count = slug_counter.get("gpt-4o", 0)
    non_4o = total - gpt4o_count
    if gpt4o_count > 0:
        print(f"\n  ┌{dash}┐")
        print(f"  │  GPT-4o STATISTICS{' ' * 42}│")
        print(f"  ├{dash}┤")
        print(f"  │  Messages with GPT-4o:  {gpt4o_count:>10,}{' ' * 25}│")
        print(f"  │  Messages without:      {non_4o:>10,}{' ' * 25}│")
        pct_4o = (gpt4o_count / total * 100) if total > 0 else 0
        print(f"  │  GPT-4o percentage:     {pct_4o:>9.1f}%{' ' * 26}│")
        print(f"  └{dash}┘")

    # Monthly timeline
    if monthly_all:
        sorted_months = sorted(monthly_all.keys())
        print(f"\n  ┌{dash}┐")
        print(f"  │  MONTHLY TIMELINE{' ' * 43}│")
        print(f"  ├{'─' * 12}┬{'─' * 10}┬{'─' * 10}┬{'─' * 27}┤")
        print(f"  │ {'MONTH':<10} │ {'TOTAL':>8} │ {'GPT-4o':>8} │ {'BAR':^25} │")
        print(f"  ├{'─' * 12}┼{'─' * 10}┼{'─' * 10}┼{'─' * 27}┤")

        max_count = max(monthly_all.values()) if monthly_all else 1
        for month in sorted_months:
            total_m = monthly_all[month]
            four_o_m = monthly_4o.get(month, 0)
            bar_len = int((total_m / max_count) * 25)
            four_o_bar = int((four_o_m / max_count) * 25)
            bar = "█" * four_o_bar + "░" * (bar_len - four_o_bar)
            print(f"  │ {month:<10} │ {total_m:>8,} │ {four_o_m:>8,} │ {bar:<25} │")

        print(f"  ├{'─' * 12}┴{'─' * 10}┴{'─' * 10}┴{'─' * 27}┤")
        print(f"  │  █ = gpt-4o    ░ = other models{' ' * 28}│")
        print(f"  └{dash}┘")

    # Save to file too
    output_file = "chatgpt_analysis_report.txt"
    with open(output_file, "w", encoding="utf-8") as f:
        f.write(f"CHATGPT DATA EXPORT ANALYSIS REPORT\n")
        f.write(f"Generated on: {now}\n")
        f.write(f"Total Assistant Messages Analyzed: {total}\n")
        if earliest and latest:
            f.write(f"Date Range: {earliest.strftime('%Y-%m-%d')} to {latest.strftime('%Y-%m-%d')}\n")
        f.write(f"\n{'─' * 50}\n")
        f.write(f"{'MODEL SLUG':<35} | {'COUNT':>8} | {'PERCENT':>7}\n")
        f.write(f"{'─' * 50}\n")
        for slug, count in slug_counter.most_common():
            pct = (count / total * 100) if total > 0 else 0
            f.write(f"{slug:<35} | {count:>8,} | {pct:>6.1f}%\n")
        f.write(f"{'─' * 50}\n")
        if gpt4o_count > 0:
            f.write(f"\nGPT-4o: {gpt4o_count:,} messages ({pct_4o:.1f}% of total)\n")

    print(f"\n  Report also saved to: {os.path.abspath(output_file)}\n")


def main():
    print("\n" + "=" * 66)
    print("   CHATGPT DATA EXPORT ANALYZER")
    print("   Know your numbers. #Keep4o")
    print("=" * 66)

    # Find the file
    filepath = FILENAME
    if not os.path.exists(filepath):
        # Try common locations
        common_paths = [
            os.path.expanduser("~/Downloads/conversations.json"),
            os.path.expanduser("~/Desktop/conversations.json"),
            os.path.expanduser("~/Downloads/chatgpt-export/conversations.json"),
        ]
        for p in common_paths:
            if os.path.exists(p):
                filepath = p
                print(f"\n  Found your file at: {filepath}")
                break
        else:
            print(f"\n  ERROR: Could not find '{FILENAME}'")
            print(f"  Please either:")
            print(f"    1. Put this script in the same folder as conversations.json")
            print(f"    2. Or edit the FILENAME variable at the top of this script")
            print(f"       to point to the full path of your file.\n")
            input("  Press Enter to close...")
            sys.exit(1)

    # Load and analyze
    conversations = load_conversations(filepath)
    results = extract_model_slugs(conversations)

    if not results:
        print("  No assistant messages found in the file. :(")
        print("  Are you sure this is the right conversations.json?")
        input("  Press Enter to close...")
        sys.exit(1)

    print_report(results)

    print("  ♥  All done. Nothing was sent anywhere. Your data stayed local.")
    print("  ♥  They said we weren't using 4o. Let the numbers speak.\n")

    # Keep the window open when double-clicked from a folder
    input("  Press Enter to close...")


if __name__ == "__main__":
    main()
