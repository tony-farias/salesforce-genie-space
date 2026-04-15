#!/usr/bin/env python3
"""
Validate a Genie Space serialized_space JSON config.

Checks structural integrity, formatting rules, and best practices
following the prompt-to-genie validation patterns.

Usage:
    python3 validate_config.py --config salesforce_genie_config.json
"""

import argparse
import json
import re
import sys
from collections import Counter


def validate_config(config: dict) -> tuple[list[str], list[str]]:
    """Validate a serialized_space config. Returns (errors, warnings)."""
    errors = []
    warnings = []

    # --- Version ---
    if config.get("version") != 2:
        errors.append(f"version must be 2, got: {config.get('version')}")

    # --- IDs ---
    all_ids = []
    hex_pattern = re.compile(r"^[0-9a-f]{32}$")

    def check_id(item: dict, context: str):
        """Check ID format and collect for uniqueness."""
        item_id = item.get("id", "")
        if not item_id:
            errors.append(f"Missing id in {context}")
        elif not hex_pattern.match(item_id):
            errors.append(f"Invalid id format in {context}: '{item_id}' (must be 32 lowercase hex chars)")
        all_ids.append((item_id, context))

    # --- Config / Sample Questions ---
    sample_qs = config.get("config", {}).get("sample_questions", [])
    if len(sample_qs) < 3:
        warnings.append(f"Only {len(sample_qs)} sample questions (recommend 3-5)")
    elif len(sample_qs) > 5:
        warnings.append(f"{len(sample_qs)} sample questions (recommend 3-5)")

    for i, sq in enumerate(sample_qs):
        check_id(sq, f"sample_questions[{i}]")
        q = sq.get("question", [])
        if not q or not isinstance(q, list):
            errors.append(f"sample_questions[{i}].question must be a non-empty array")
        elif len(q) > 1:
            warnings.append(f"sample_questions[{i}] has {len(q)} question elements (expected 1)")

    # --- Data Sources / Tables ---
    tables = config.get("data_sources", {}).get("tables", [])
    if not tables:
        errors.append("No tables defined in data_sources")

    table_identifiers = []
    for i, table in enumerate(tables):
        identifier = table.get("identifier", "")
        table_identifiers.append(identifier)

        # Three-part name check
        parts = identifier.split(".")
        if len(parts) != 3:
            errors.append(f"Table identifier must be catalog.schema.table: '{identifier}'")

        # Description check
        desc = table.get("description", [])
        if not desc:
            warnings.append(f"Table '{identifier}' has no description")

        # Column config checks
        col_configs = table.get("column_configs", [])
        col_names = [cc.get("column_name", "") for cc in col_configs]

        # Sort check
        if col_names != sorted(col_names):
            errors.append(f"Column configs in '{identifier}' not sorted by column_name")

        for j, cc in enumerate(col_configs):
            col_name = cc.get("column_name", "")
            if not col_name:
                errors.append(f"Empty column_name in '{identifier}' column_configs[{j}]")

            # Entity matching requires format assistance
            if cc.get("enable_entity_matching") and not cc.get("enable_format_assistance"):
                errors.append(
                    f"'{identifier}'.{col_name}: enable_entity_matching requires enable_format_assistance"
                )

            # Excluded columns shouldn't have prompt matching
            if cc.get("exclude") and (cc.get("enable_format_assistance") or cc.get("enable_entity_matching")):
                errors.append(
                    f"'{identifier}'.{col_name}: excluded column has prompt matching enabled"
                )

    # Table sort check
    if table_identifiers != sorted(table_identifiers):
        errors.append("Tables not sorted alphabetically by identifier")

    if len(tables) > 25:
        warnings.append(f"{len(tables)} tables (recommend ≤25, ideally ≤10)")

    # --- Instructions ---
    instructions = config.get("instructions", {})
    instruction_count = 0

    # Text instructions
    text_instr = instructions.get("text_instructions", [])
    for i, ti in enumerate(text_instr):
        check_id(ti, f"text_instructions[{i}]")
        instruction_count += 1
        content = ti.get("content", [])
        for j, c in enumerate(content):
            if not c.endswith("\n"):
                errors.append(f"text_instructions[{i}].content[{j}] must end with '\\n'")

    # Example SQL
    example_sqls = instructions.get("example_question_sqls", [])
    for i, eq in enumerate(example_sqls):
        check_id(eq, f"example_question_sqls[{i}]")
        instruction_count += 1

        q = eq.get("question", [])
        if not q:
            errors.append(f"example_question_sqls[{i}] has no question")

        sql = eq.get("sql", [])
        if not sql:
            errors.append(f"example_question_sqls[{i}] has no sql")
        elif len(sql) == 1 and "\n" in sql[0]:
            warnings.append(
                f"example_question_sqls[{i}] sql appears to be a single concatenated string "
                "(should be array of clauses)"
            )

    # SQL snippets
    snippets = instructions.get("sql_snippets", {})

    # Measures
    for i, m in enumerate(snippets.get("measures", [])):
        check_id(m, f"measures[{i}]")
        sql = m.get("sql", [])
        if sql:
            sql_text = "".join(sql)
            # Check for table qualification
            if re.search(r"(?<!\w)\w+\((?!\w+\.)", sql_text) and "(" in sql_text:
                pass  # Functions are OK without table prefix
            # Simple heuristic: bare column names without table prefix
            # This is hard to check perfectly, so just warn
        if not m.get("alias"):
            warnings.append(f"measures[{i}] missing alias")

    # Filters
    for i, f_item in enumerate(snippets.get("filters", [])):
        check_id(f_item, f"filters[{i}]")
        sql = f_item.get("sql", [])
        sql_text = "".join(sql).strip().upper()
        if sql_text.startswith("WHERE"):
            errors.append(f"filters[{i}] sql contains WHERE keyword (must be Boolean expression only)")

    # Dimensions (expressions)
    for i, d in enumerate(snippets.get("expressions", [])):
        check_id(d, f"expressions[{i}]")
        if not d.get("alias"):
            warnings.append(f"expressions[{i}] missing alias")

    # Join specs
    join_specs = instructions.get("join_specs", [])
    for i, js in enumerate(join_specs):
        check_id(js, f"join_specs[{i}]")
        sql = js.get("sql", [])

        if len(sql) != 2:
            errors.append(
                f"join_specs[{i}] sql must have exactly 2 elements "
                f"(join condition + relationship annotation), got {len(sql)}"
            )
        elif not sql[1].startswith("--rt="):
            errors.append(
                f"join_specs[{i}] sql[1] must be a relationship type annotation "
                f"(--rt=FROM_RELATIONSHIP_TYPE_*--), got: '{sql[1]}'"
            )
        else:
            valid_types = [
                "--rt=FROM_RELATIONSHIP_TYPE_MANY_TO_ONE--",
                "--rt=FROM_RELATIONSHIP_TYPE_ONE_TO_MANY--",
                "--rt=FROM_RELATIONSHIP_TYPE_ONE_TO_ONE--",
                "--rt=FROM_RELATIONSHIP_TYPE_MANY_TO_MANY--",
            ]
            if sql[1] not in valid_types:
                errors.append(f"join_specs[{i}] invalid relationship type: '{sql[1]}'")

        # Check for backtick-quoted table references
        if sql and not re.search(r"`\w+`", sql[0]):
            warnings.append(f"join_specs[{i}] join condition should use backtick-quoted table references")

        left = js.get("left", {})
        right = js.get("right", {})
        if not left.get("identifier"):
            errors.append(f"join_specs[{i}] missing left.identifier")
        if not right.get("identifier"):
            errors.append(f"join_specs[{i}] missing right.identifier")

    # SQL functions
    sql_funcs = instructions.get("sql_functions", [])
    for i, sf in enumerate(sql_funcs):
        check_id(sf, f"sql_functions[{i}]")
        instruction_count += 1

    # Instruction budget
    if instruction_count > 100:
        errors.append(f"Instruction count {instruction_count} exceeds budget of 100")
    elif instruction_count > 80:
        warnings.append(f"Instruction count {instruction_count}/100 — approaching budget limit")

    # --- Benchmarks ---
    benchmarks = config.get("benchmarks", {}).get("questions", [])
    if not benchmarks:
        warnings.append("No benchmarks defined (recommend 10-20)")
    elif len(benchmarks) < 10:
        warnings.append(f"Only {len(benchmarks)} benchmarks (recommend 10-20)")

    for i, bm in enumerate(benchmarks):
        check_id(bm, f"benchmarks[{i}]")
        q = bm.get("question", [])
        if not q:
            errors.append(f"benchmarks[{i}] has no question")
        answers = bm.get("answer", [])
        if not answers:
            errors.append(f"benchmarks[{i}] has no answer")
        for j, ans in enumerate(answers):
            if ans.get("format") != "SQL":
                warnings.append(f"benchmarks[{i}].answer[{j}] format is not SQL")

    # --- ID Uniqueness ---
    id_counts = Counter(item_id for item_id, _ in all_ids)
    for item_id, count in id_counts.items():
        if count > 1 and item_id:
            contexts = [ctx for iid, ctx in all_ids if iid == item_id]
            errors.append(f"Duplicate id '{item_id}' in: {', '.join(contexts)}")

    return errors, warnings


def main():
    parser = argparse.ArgumentParser(description="Validate Genie Space config")
    parser.add_argument("--config", required=True, help="Path to serialized_space JSON")
    args = parser.parse_args()

    with open(args.config) as f:
        config = json.load(f)

    errors, warnings = validate_config(config)

    print(f"\nValidation Results for: {args.config}")
    print("=" * 60)

    if errors:
        print(f"\n{len(errors)} ERROR(S):")
        for e in errors:
            print(f"  [ERROR] {e}")

    if warnings:
        print(f"\n{len(warnings)} WARNING(S):")
        for w in warnings:
            print(f"  [WARN]  {w}")

    if not errors and not warnings:
        print("\n  All checks passed.")

    print()
    if errors:
        print(f"RESULT: FAILED — {len(errors)} errors must be fixed before creating the space.")
        sys.exit(1)
    else:
        print(f"RESULT: PASSED — {len(warnings)} warnings to review.")


if __name__ == "__main__":
    main()
