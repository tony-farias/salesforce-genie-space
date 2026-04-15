# Genie Space serialized_space JSON Schema Reference

This document describes the complete JSON schema for the `serialized_space` field used in the Databricks Genie Space API. All fields, formatting rules, and constraints are documented here.

## Top-Level Structure

```json
{
  "version": 2,
  "config": { ... },
  "data_sources": { ... },
  "instructions": { ... },
  "benchmarks": { ... }
}
```

- `version` — **Required.** Must be `2`.

---

## config

```json
{
  "config": {
    "sample_questions": [
      {
        "id": "<32-char-hex>",
        "question": ["What are my fastest growing accounts?"]
      }
    ]
  }
}
```

- `sample_questions` — Array of 3-5 starter questions shown to users.
- Each `id` must be exactly 32 lowercase hex characters (generate with `secrets.token_hex(16)`).
- `question` is a single-element string array.

---

## data_sources

```json
{
  "data_sources": {
    "tables": [
      {
        "identifier": "catalog.schema.table_name",
        "description": ["Human-readable description of this table"],
        "column_configs": [
          {
            "column_name": "status",
            "enable_format_assistance": true,
            "enable_entity_matching": true,
            "synonyms": ["state", "condition"],
            "exclude": false
          }
        ]
      }
    ]
  }
}
```

### Tables
- `identifier` — Three-part Unity Catalog name: `catalog.schema.table`
- `description` — Single-element string array with table description
- `column_configs` — Optional. Per-column overrides.
- Tables must be sorted alphabetically by `identifier`.

### Column Configs
- `column_name` — Must match the actual column name (case-sensitive)
- `enable_format_assistance` — Enables value normalization (e.g., "closed won" → "Closed Won"). **Off by default for API-created spaces.**
- `enable_entity_matching` — Enables fuzzy value matching. **Requires `enable_format_assistance: true`.**
- `synonyms` — Alternative names users might say for this column
- `exclude` — Set `true` to hide column from Genie. Excluded columns must NOT have prompt matching enabled.
- Column configs must be sorted alphabetically by `column_name`.

---

## instructions

### text_instructions

```json
{
  "text_instructions": [
    {
      "id": "<32-char-hex>",
      "content": [
        "Revenue is calculated as Amount from Opportunity records.\n",
        "Fiscal year starts January 1st.\n",
        "Active accounts are those with at least one open Opportunity or non-closed Case.\n"
      ]
    }
  ]
}
```

- Usually a single block with multiple content elements.
- **Every content element must end with `\n`** — the API concatenates without separators.
- Counts as 1 toward the 100-instruction budget.

### example_question_sqls

```json
{
  "example_question_sqls": [
    {
      "id": "<32-char-hex>",
      "question": ["What is total pipeline by stage?"],
      "sql": [
        "SELECT\n",
        "  opportunity.StageName,\n",
        "  SUM(opportunity.Amount) AS total_pipeline\n",
        "FROM catalog.schema.opportunity\n",
        "GROUP BY opportunity.StageName\n",
        "ORDER BY total_pipeline DESC"
      ],
      "usage_guidance": ["Use this pattern for pipeline breakdowns by any categorical dimension"],
      "parameters": []
    }
  ]
}
```

- Each example SQL counts as 1 toward the 100-instruction budget.
- `sql` array: each clause on its own element, ending with `\n` (except the last).
- `usage_guidance` — When Genie should use this pattern.
- `parameters` — For parameterized queries (usually empty).

### sql_snippets

#### Measures (KPIs, aggregations)
```json
{
  "measures": [
    {
      "id": "<32-char-hex>",
      "alias": "total_pipeline",
      "sql": ["SUM(opportunity.Amount)"],
      "description": "Total dollar value of all opportunities",
      "filters": []
    }
  ]
}
```

#### Filters (Boolean conditions — NO WHERE keyword)
```json
{
  "filters": [
    {
      "id": "<32-char-hex>",
      "display_name": "open pipeline",
      "sql": ["opportunity.IsClosed = false"],
      "description": "Opportunities that are still open"
    }
  ]
}
```

**Critical:** Filter `sql` must be a Boolean expression only. Never include the `WHERE` keyword.

#### Dimensions (Grouping expressions)
```json
{
  "expressions": [
    {
      "id": "<32-char-hex>",
      "alias": "close_quarter",
      "sql": ["DATE_TRUNC('quarter', opportunity.CloseDate)"],
      "description": "Quarter in which the opportunity is expected to close"
    }
  ]
}
```

**Critical:** All column references in sql_snippets must be table-qualified: `table.column`, NOT bare `column`.

SQL snippets do NOT count toward the 100-instruction budget.

### join_specs

```json
{
  "join_specs": [
    {
      "id": "<32-char-hex>",
      "left": {
        "identifier": "catalog.schema.opportunity",
        "alias": "opportunity"
      },
      "right": {
        "identifier": "catalog.schema.account",
        "alias": "account"
      },
      "sql": [
        "`opportunity`.`AccountId` = `account`.`Id`",
        "--rt=FROM_RELATIONSHIP_TYPE_MANY_TO_ONE--"
      ],
      "instruction": ["Join opportunities to their parent account for account-level analysis"]
    }
  ]
}
```

**Critical formatting rules for join_specs:**
- `sql` array must have **exactly 2 elements**:
  1. The join condition with **backtick-quoted** table references
  2. The relationship type annotation
- **Relationship annotations are mandatory.** Omitting them causes a proto parsing error.
- Valid relationship types:
  - `FROM_RELATIONSHIP_TYPE_MANY_TO_ONE`
  - `FROM_RELATIONSHIP_TYPE_ONE_TO_MANY`
  - `FROM_RELATIONSHIP_TYPE_ONE_TO_ONE`
  - `FROM_RELATIONSHIP_TYPE_MANY_TO_MANY`

### sql_functions

```json
{
  "sql_functions": [
    {
      "id": "<32-char-hex>",
      "identifier": "catalog.schema.function_name",
      "description": "What this UDF does"
    }
  ]
}
```

---

## benchmarks

```json
{
  "benchmarks": {
    "questions": [
      {
        "id": "<32-char-hex>",
        "question": ["What is total pipeline by stage?"],
        "answer": [
          {
            "format": "SQL",
            "content": [
              "SELECT\n",
              "  opportunity.StageName,\n",
              "  SUM(opportunity.Amount) AS total_pipeline\n",
              "FROM catalog.schema.opportunity\n",
              "GROUP BY opportunity.StageName\n",
              "ORDER BY total_pipeline DESC"
            ]
          }
        ]
      }
    ]
  }
}
```

- Include 10-20 benchmark questions.
- **Core benchmarks:** Reuse example question SQL with 2-4 alternate phrasings.
- **Stretch benchmarks:** New questions with independently written SQL.
- Ground-truth SQL must be minimal — only columns directly implied by the question.

---

## Formatting Rules Summary

| Rule | Detail |
|------|--------|
| IDs | Exactly 32 lowercase hex chars (`secrets.token_hex(16)`) |
| SQL arrays | Each clause separate, ending with `\n` |
| Table qualification | All column refs: `table.column` in sql_snippets |
| Filters | Boolean only — never include `WHERE` |
| Sorting | Tables by `identifier`, columns by `column_name`, IDs alphabetically |
| Text instructions | Each element ends with `\n` |
| Join annotations | Mandatory `--rt=...--` as second SQL array element |
| Version | Must be `2` |
| Instruction budget | Max 100 total (text blocks + example SQLs + sql_functions) |

---

## API Endpoints

| Operation | Method | Endpoint |
|-----------|--------|----------|
| Create | POST | `/api/2.0/genie/spaces` |
| Retrieve | GET | `/api/2.0/genie/spaces/{space_id}?include_serialized_space=true` |
| Update | PATCH | `/api/2.0/genie/spaces/{space_id}` |

### Create Request Body

```json
{
  "title": "Salesforce CRM Intelligence",
  "description": "Natural-language access to Salesforce CRM data",
  "warehouse_id": "<warehouse-id>",
  "parent_path": "/Workspace/Users/<user>/genie-spaces",
  "serialized_space": "<JSON string of the config above>"
}
```

Note: `serialized_space` must be a **JSON-encoded string** of the config object, not the object itself.
