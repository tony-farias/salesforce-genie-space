#!/usr/bin/env python3
"""
Create a Databricks Genie Space for Salesforce data via the REST API.

Reads a validated serialized_space JSON config and creates the space.

Usage:
    python3 create_genie_space.py \
        --title "Salesforce CRM Intelligence" \
        --description "Natural-language access to Salesforce CRM data" \
        --warehouse-id <ID> \
        --parent-path /Workspace/Users/<user>/genie-spaces \
        --config salesforce_genie_config.json
"""

import argparse
import json
import subprocess
import sys


def create_space(
    title: str,
    description: str,
    warehouse_id: str,
    parent_path: str,
    config_path: str,
) -> dict:
    """Create a Genie Space via the Databricks REST API."""

    # Load and validate config
    with open(config_path) as f:
        config = json.load(f)

    if config.get("version") != 2:
        print("Error: config version must be 2", file=sys.stderr)
        sys.exit(1)

    # The API expects serialized_space as a JSON string
    serialized_space = json.dumps(config)

    payload = {
        "title": title,
        "description": description,
        "warehouse_id": warehouse_id,
        "parent_path": parent_path,
        "serialized_space": serialized_space,
    }

    cmd = [
        "databricks", "api", "post",
        "/api/2.0/genie/spaces",
        "--json", json.dumps(payload),
    ]

    print(f"Creating Genie Space: {title}")
    print(f"  Warehouse: {warehouse_id}")
    print(f"  Path: {parent_path}")
    print(f"  Tables: {len(config.get('data_sources', {}).get('tables', []))}")
    print(f"  Sample questions: {len(config.get('config', {}).get('sample_questions', []))}")
    print(f"  Joins: {len(config.get('instructions', {}).get('join_specs', []))}")
    print(f"  Benchmarks: {len(config.get('benchmarks', {}).get('questions', []))}")
    print()

    result = subprocess.run(cmd, capture_output=True, text=True)

    if result.returncode != 0:
        print(f"API Error: {result.stderr}", file=sys.stderr)
        if result.stdout:
            try:
                error_body = json.loads(result.stdout)
                print(f"Response: {json.dumps(error_body, indent=2)}", file=sys.stderr)
            except json.JSONDecodeError:
                print(f"Response: {result.stdout}", file=sys.stderr)
        sys.exit(1)

    response = json.loads(result.stdout)
    space_id = response.get("space_id", response.get("id", "unknown"))

    print(f"Genie Space created successfully!")
    print(f"  Space ID: {space_id}")
    print(f"  Title: {title}")

    # Try to construct the URL
    try:
        profiles_result = subprocess.run(
            ["databricks", "auth", "profiles", "--output", "json"],
            capture_output=True, text=True,
        )
        if profiles_result.returncode == 0:
            profiles = json.loads(profiles_result.stdout)
            if profiles:
                host = profiles[0].get("host", "")
                if host:
                    host = host.rstrip("/")
                    print(f"  URL: {host}/genie/rooms/{space_id}")
    except Exception:
        pass

    return response


def main():
    parser = argparse.ArgumentParser(description="Create a Databricks Genie Space")
    parser.add_argument("--title", required=True, help="Space title")
    parser.add_argument("--description", required=True, help="Space description")
    parser.add_argument("--warehouse-id", required=True, help="SQL warehouse ID")
    parser.add_argument("--parent-path", required=True, help="Workspace path for the space")
    parser.add_argument("--config", required=True, help="Path to serialized_space JSON config")
    parser.add_argument("--dry-run", action="store_true", help="Validate and print without creating")
    args = parser.parse_args()

    if args.dry_run:
        with open(args.config) as f:
            config = json.load(f)
        print("Dry run — would create space with:")
        print(f"  Title: {args.title}")
        print(f"  Description: {args.description}")
        print(f"  Warehouse: {args.warehouse_id}")
        print(f"  Path: {args.parent_path}")
        print(f"  Config size: {len(json.dumps(config))} bytes")
        print(f"\nConfig preview:")
        print(json.dumps(config, indent=2)[:2000])
        return

    create_space(
        title=args.title,
        description=args.description,
        warehouse_id=args.warehouse_id,
        parent_path=args.parent_path,
        config_path=args.config,
    )


if __name__ == "__main__":
    main()
