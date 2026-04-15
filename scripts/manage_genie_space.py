#!/usr/bin/env python3
"""
Retrieve, inspect, and update an existing Genie Space.

Usage:
    python3 manage_genie_space.py --space-id <ID> --get
    python3 manage_genie_space.py --space-id <ID> --update --config updated_config.json
    python3 manage_genie_space.py --space-id <ID> --benchmark
"""

import argparse
import json
import subprocess
import sys
import time


def api_call(method: str, path: str, body: dict = None) -> dict:
    """Make a Databricks API call via the CLI."""
    cmd = ["databricks", "api", method.lower(), path]
    if body:
        cmd += ["--json", json.dumps(body)]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"API Error ({method} {path}): {result.stderr}", file=sys.stderr)
        return {}
    return json.loads(result.stdout) if result.stdout.strip() else {}


def get_space(space_id: str) -> dict:
    """Retrieve a Genie Space with its full config."""
    return api_call("GET", f"/api/2.0/genie/spaces/{space_id}?include_serialized_space=true")


def update_space(space_id: str, config_path: str, title: str = None, description: str = None) -> dict:
    """Update a Genie Space config via PATCH."""
    with open(config_path) as f:
        config = json.load(f)

    payload = {"serialized_space": json.dumps(config)}
    if title:
        payload["title"] = title
    if description:
        payload["description"] = description

    return api_call("PATCH", f"/api/2.0/genie/spaces/{space_id}", payload)


def summarize_space(space: dict):
    """Print a human-readable summary of a Genie Space."""
    print(f"\nGenie Space: {space.get('title', 'Unknown')}")
    print(f"  ID: {space.get('space_id', space.get('id', '?'))}")
    print(f"  Description: {space.get('description', 'N/A')}")
    print(f"  Warehouse: {space.get('warehouse_id', 'N/A')}")
    print(f"  Path: {space.get('parent_path', 'N/A')}")

    serialized = space.get("serialized_space", "")
    if isinstance(serialized, str):
        try:
            config = json.loads(serialized)
        except json.JSONDecodeError:
            print("  (Could not parse serialized_space)")
            return
    else:
        config = serialized

    print(f"  Version: {config.get('version', '?')}")

    # Tables
    tables = config.get("data_sources", {}).get("tables", [])
    print(f"\n  Tables ({len(tables)}):")
    for t in tables:
        col_count = len(t.get("column_configs", []))
        print(f"    - {t['identifier']}  ({col_count} column configs)")

    # Sample questions
    sample_qs = config.get("config", {}).get("sample_questions", [])
    print(f"\n  Sample Questions ({len(sample_qs)}):")
    for sq in sample_qs:
        q = sq.get("question", [""])[0]
        print(f"    - {q}")

    # Instructions
    instructions = config.get("instructions", {})
    text_count = len(instructions.get("text_instructions", []))
    example_count = len(instructions.get("example_question_sqls", []))
    func_count = len(instructions.get("sql_functions", []))
    join_count = len(instructions.get("join_specs", []))

    snippets = instructions.get("sql_snippets", {})
    measure_count = len(snippets.get("measures", []))
    filter_count = len(snippets.get("filters", []))
    dim_count = len(snippets.get("expressions", []))

    total_budget = text_count + example_count + func_count

    print(f"\n  Instructions (budget: {total_budget}/100):")
    print(f"    Text blocks: {text_count}")
    print(f"    Example SQLs: {example_count}")
    print(f"    SQL functions: {func_count}")
    print(f"    Join specs: {join_count}")
    print(f"    Measures: {measure_count}")
    print(f"    Filters: {filter_count}")
    print(f"    Dimensions: {dim_count}")

    # Benchmarks
    benchmarks = config.get("benchmarks", {}).get("questions", [])
    print(f"\n  Benchmarks: {len(benchmarks)}")


def run_benchmark(space_id: str):
    """Run benchmark questions against the space and report accuracy."""
    space = get_space(space_id)
    if not space:
        print("Could not retrieve space", file=sys.stderr)
        return

    serialized = space.get("serialized_space", "")
    config = json.loads(serialized) if isinstance(serialized, str) else serialized
    benchmarks = config.get("benchmarks", {}).get("questions", [])

    if not benchmarks:
        print("No benchmarks defined in this space.")
        return

    print(f"\nRunning {len(benchmarks)} benchmark questions against space {space_id}...\n")

    results = []
    for i, bm in enumerate(benchmarks):
        question = bm.get("question", [""])[0]
        print(f"  [{i + 1}/{len(benchmarks)}] {question[:80]}...")

        # Start conversation
        conv_response = api_call(
            "POST",
            f"/api/2.0/genie/spaces/{space_id}/start-conversation",
            {"content": question},
        )

        conversation_id = conv_response.get("conversation_id", "")
        message_id = conv_response.get("message_id", "")

        if not conversation_id or not message_id:
            results.append({"question": question, "status": "FAILED", "error": "No conversation started"})
            continue

        # Poll for result (max 60s)
        status = "PENDING"
        for _ in range(30):
            time.sleep(2)
            msg = api_call(
                "GET",
                f"/api/2.0/genie/spaces/{space_id}/conversations/{conversation_id}/messages/{message_id}",
            )
            status = msg.get("status", "PENDING")
            if status in ("COMPLETED", "FAILED", "CANCELLED"):
                break

        results.append({
            "question": question,
            "status": status,
            "expected_sql": "".join(bm.get("answer", [{}])[0].get("content", [])) if bm.get("answer") else "",
        })
        print(f"    → {status}")

    # Summary
    completed = sum(1 for r in results if r["status"] == "COMPLETED")
    failed = sum(1 for r in results if r["status"] == "FAILED")
    other = len(results) - completed - failed

    print(f"\n{'=' * 60}")
    print(f"Benchmark Results: {completed}/{len(results)} completed")
    print(f"  Completed: {completed}")
    print(f"  Failed: {failed}")
    print(f"  Other: {other}")

    if failed > 0:
        print(f"\nFailed questions:")
        for r in results:
            if r["status"] == "FAILED":
                print(f"  - {r['question']}")


def main():
    parser = argparse.ArgumentParser(description="Manage a Databricks Genie Space")
    parser.add_argument("--space-id", required=True, help="Genie Space ID")
    parser.add_argument("--get", action="store_true", help="Retrieve and summarize the space")
    parser.add_argument("--update", action="store_true", help="Update the space config")
    parser.add_argument("--config", help="Path to updated config JSON (for --update)")
    parser.add_argument("--title", help="New title (for --update)")
    parser.add_argument("--description", help="New description (for --update)")
    parser.add_argument("--benchmark", action="store_true", help="Run benchmark questions")
    parser.add_argument("--raw", action="store_true", help="Print raw JSON response")
    args = parser.parse_args()

    if args.get:
        space = get_space(args.space_id)
        if args.raw:
            print(json.dumps(space, indent=2))
        else:
            summarize_space(space)

    elif args.update:
        if not args.config:
            parser.error("--config required with --update")
        result = update_space(args.space_id, args.config, args.title, args.description)
        print("Space updated successfully." if result else "Update failed.")

    elif args.benchmark:
        run_benchmark(args.space_id)

    else:
        parser.error("Specify --get, --update, or --benchmark")


if __name__ == "__main__":
    main()
