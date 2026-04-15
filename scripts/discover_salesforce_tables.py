#!/usr/bin/env python3
"""
Discover and profile Salesforce tables in Unity Catalog.

Searches for the 10 standard Salesforce objects ingested via Lakeflow Connect
and profiles their metadata, columns, and data quality.

Usage:
    python3 discover_salesforce_tables.py --catalog <CATALOG> --schema <SCHEMA>
    python3 discover_salesforce_tables.py --search salesforce
"""

import argparse
import json
import subprocess
import sys
from typing import Optional

SALESFORCE_OBJECTS = [
    "account",
    "contact",
    "opportunity",
    "lead",
    "case",
    "task",
    "event",
    "campaign",
    "campaign_member",
    "user",
]

# Common alternate names from Lakeflow Connect ingestion
ALTERNATE_NAMES = {
    "case": ["case_table", "case_sf", "sf_case", "cases"],
    "user": ["user_table", "user_sf", "sf_user", "users"],
    "campaign_member": ["campaignmember", "campaign_members"],
    "account": ["accounts"],
    "contact": ["contacts"],
    "opportunity": ["opportunities"],
    "lead": ["leads"],
    "task": ["tasks"],
    "event": ["events"],
    "campaign": ["campaigns"],
}


def run_databricks_cli(args: list[str]) -> dict:
    """Run a databricks CLI command and return parsed JSON."""
    cmd = ["databricks"] + args + ["--output", "json"]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"Error running: {' '.join(cmd)}", file=sys.stderr)
        print(result.stderr, file=sys.stderr)
        sys.exit(1)
    return json.loads(result.stdout) if result.stdout.strip() else {}


def run_sql(warehouse_id: str, sql: str) -> dict:
    """Execute SQL via the Databricks SQL Statements API."""
    payload = {
        "warehouse_id": warehouse_id,
        "statement": sql,
        "wait_timeout": "30s",
    }
    cmd = [
        "databricks", "api", "post",
        "/api/2.0/sql/statements/",
        "--json", json.dumps(payload),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"SQL Error: {result.stderr}", file=sys.stderr)
        return {}
    return json.loads(result.stdout) if result.stdout.strip() else {}


def list_tables(catalog: str, schema: str) -> list[str]:
    """List all tables in a catalog.schema."""
    result = run_databricks_cli(["tables", "list", f"{catalog}.{schema}"])
    tables = result if isinstance(result, list) else result.get("tables", [])
    return [t.get("name", t.get("full_name", "")).split(".")[-1].lower() for t in tables]


def find_salesforce_tables(catalog: str, schema: str) -> dict[str, Optional[str]]:
    """Match Salesforce object names to actual table names in the schema."""
    actual_tables = list_tables(catalog, schema)
    mapping = {}

    for obj in SALESFORCE_OBJECTS:
        # Try exact match first
        if obj in actual_tables:
            mapping[obj] = obj
            continue

        # Try alternate names
        found = False
        for alt in ALTERNATE_NAMES.get(obj, []):
            if alt in actual_tables:
                mapping[obj] = alt
                found = True
                break

        if not found:
            # Try partial match
            for table in actual_tables:
                if obj.replace("_", "") in table.replace("_", ""):
                    mapping[obj] = table
                    found = True
                    break

        if not found:
            mapping[obj] = None

    return mapping


def profile_table(catalog: str, schema: str, table: str, warehouse_id: Optional[str] = None) -> dict:
    """Profile a single table: columns, types, descriptions."""
    fqn = f"{catalog}.{schema}.{table}"

    # Get column info via DESCRIBE
    if warehouse_id:
        result = run_sql(warehouse_id, f"DESCRIBE TABLE EXTENDED {fqn}")
        status = result.get("status", {}).get("state", "")
        if status == "SUCCEEDED":
            columns = []
            for row in result.get("result", {}).get("data_array", []):
                if row and row[0] and not row[0].startswith("#"):
                    columns.append({
                        "name": row[0],
                        "type": row[1] if len(row) > 1 else "UNKNOWN",
                        "comment": row[2] if len(row) > 2 else "",
                    })
            return {"table": fqn, "columns": columns}

    # Fallback: use CLI
    try:
        result = run_databricks_cli(["tables", "get", fqn])
        columns = []
        for col in result.get("columns", []):
            columns.append({
                "name": col.get("name", ""),
                "type": col.get("type_name", "UNKNOWN"),
                "comment": col.get("comment", ""),
            })
        return {"table": fqn, "columns": columns}
    except Exception as e:
        return {"table": fqn, "columns": [], "error": str(e)}


def profile_categorical_column(
    catalog: str, schema: str, table: str, column: str, warehouse_id: str
) -> list[str]:
    """Get distinct values for a categorical column."""
    fqn = f"{catalog}.{schema}.{table}"
    sql = f"SELECT DISTINCT `{column}` FROM {fqn} WHERE `{column}` IS NOT NULL ORDER BY `{column}` LIMIT 50"
    result = run_sql(warehouse_id, sql)
    if result.get("status", {}).get("state") == "SUCCEEDED":
        return [row[0] for row in result.get("result", {}).get("data_array", []) if row]
    return []


def search_catalogs(query: str) -> list[str]:
    """Search Unity Catalog for schemas containing Salesforce tables."""
    result = run_databricks_cli(["tables", "search", "--query", query])
    schemas = set()
    for t in result.get("tables", []):
        fqn = t.get("full_name", "")
        parts = fqn.split(".")
        if len(parts) == 3:
            schemas.add(f"{parts[0]}.{parts[1]}")
    return sorted(schemas)


def main():
    parser = argparse.ArgumentParser(description="Discover Salesforce tables in Unity Catalog")
    parser.add_argument("--catalog", help="Unity Catalog catalog name")
    parser.add_argument("--schema", help="Schema name within the catalog")
    parser.add_argument("--search", help="Search query to find Salesforce catalogs")
    parser.add_argument("--warehouse-id", help="SQL warehouse ID for profiling")
    parser.add_argument("--profile", action="store_true", help="Profile columns and distinct values")
    parser.add_argument("--json-output", action="store_true", help="Output as JSON")
    args = parser.parse_args()

    if args.search:
        print(f"\nSearching Unity Catalog for '{args.search}'...\n")
        schemas = search_catalogs(args.search)
        if schemas:
            print("Found schemas with matching tables:")
            for s in schemas:
                print(f"  - {s}")
        else:
            print("No matching schemas found. Try searching for 'account' or 'opportunity'.")
        return

    if not args.catalog or not args.schema:
        parser.error("--catalog and --schema are required (or use --search)")

    print(f"\nDiscovering Salesforce tables in {args.catalog}.{args.schema}...\n")
    mapping = find_salesforce_tables(args.catalog, args.schema)

    # Report findings
    found = {k: v for k, v in mapping.items() if v is not None}
    missing = {k: v for k, v in mapping.items() if v is None}

    print(f"Found {len(found)}/10 Salesforce objects:\n")
    for obj, table in sorted(found.items()):
        marker = f" (mapped to '{table}')" if table != obj else ""
        print(f"  [OK] {obj}{marker}")

    if missing:
        print(f"\nMissing {len(missing)} objects:")
        for obj in sorted(missing.keys()):
            alts = ", ".join(ALTERNATE_NAMES.get(obj, []))
            print(f"  [!!] {obj}  (tried: {alts})")

    # Profile tables if requested
    if args.profile and args.warehouse_id:
        print("\n--- Table Profiles ---\n")
        categorical_columns = {
            "opportunity": ["StageName", "ForecastCategory", "Type", "LeadSource"],
            "lead": ["Status", "LeadSource", "Industry"],
            "case": ["Status", "Priority", "Origin", "Type"],
            "task": ["Status", "Priority"],
            "campaign": ["Type", "Status"],
            "campaign_member": ["Status"],
            "account": ["Type", "Industry"],
            "contact": ["LeadSource", "Department"],
        }

        profiles = {}
        for obj, table in sorted(found.items()):
            profile = profile_table(args.catalog, args.schema, table, args.warehouse_id)
            profiles[obj] = profile
            print(f"\n{obj} ({profile['table']})")
            print(f"  Columns: {len(profile['columns'])}")
            for col in profile["columns"][:5]:
                desc = f" — {col['comment']}" if col["comment"] else ""
                print(f"    {col['name']:30s} {col['type']:15s}{desc}")
            if len(profile["columns"]) > 5:
                print(f"    ... and {len(profile['columns']) - 5} more")

            # Profile categorical columns
            if obj in categorical_columns:
                for col_name in categorical_columns[obj]:
                    values = profile_categorical_column(
                        args.catalog, args.schema, table, col_name, args.warehouse_id
                    )
                    if values:
                        print(f"    {col_name} values: {', '.join(values[:10])}")

        if args.json_output:
            print("\n--- JSON Output ---")
            print(json.dumps(profiles, indent=2))
    elif args.profile:
        print("\nNote: --warehouse-id required for full profiling (categorical values, row counts)")

    # Summary
    print(f"\n{'=' * 60}")
    if len(found) == 10:
        print("All 10 Salesforce objects found. Ready to create Genie Space.")
    elif len(found) >= 7:
        print(f"{len(found)}/10 objects found. Can proceed with partial coverage.")
    else:
        print(f"Only {len(found)}/10 objects found. Check Lakeflow Connect ingestion.")


if __name__ == "__main__":
    main()
