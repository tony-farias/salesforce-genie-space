# Salesforce Genie Space Builder

A Claude Code skill that creates a Databricks Genie Space pre-configured for Salesforce data ingested via **Lakeflow Connect**. It wires up the standard top-10 Salesforce objects, defines joins, SQL expressions, sample questions, and benchmarks so end-users can ask natural-language questions against their CRM data immediately.

## What it does

When a user says **"build me a salesforce genie space"**, this skill:

1. Authenticates against the target Databricks workspace
2. Discovers (or prompts for) the Unity Catalog catalog/schema that holds the 10 Lakeflow Connect Salesforce tables
3. Profiles table metadata, column descriptions, and row counts
4. Generates a complete `serialized_space` JSON configuration following [prompt-to-genie](https://github.com/sean-zhang-dbx/prompt-to-genie) best practices
5. Validates the config against all known API constraints
6. Creates the Genie Space via the Databricks REST API
7. Runs benchmark questions to verify accuracy

## Supported Salesforce Objects

| Object | Description |
|--------|-------------|
| `Account` | Core B2B entity (customer/org) |
| `Contact` | People linked to Accounts |
| `Opportunity` | Sales pipeline and revenue data |
| `Lead` | Pre-qualified prospects |
| `Case` | Support tickets / service interactions |
| `Task` | To-dos and follow-ups tied to records |
| `Event` | Meetings and calendar-style activities |
| `Campaign` | Marketing initiatives |
| `CampaignMember` | Link between people (Leads/Contacts) and Campaigns |
| `User` | Salesforce user directory and ownership/attribution |

## Prerequisites

- Databricks CLI authenticated (`databricks auth login`)
- A SQL warehouse (Pro or Serverless)
- Salesforce tables already ingested via Lakeflow Connect into a Unity Catalog catalog

## Quick Start

```bash
# Inside Claude Code, just say:
> build me a salesforce genie space

# Or invoke the skill directly:
> /salesforce-genie-space
```

## Repo Structure

```
salesforce-genie-space/
├── README.md
├── skills/
│   └── salesforce-genie-space/
│       ├── SKILL.md                       # Skill definition (triggers + instructions)
│       └── resources/
│           ├── salesforce_tables.md        # Table/column reference for the 10 objects
│           ├── schema_reference.md         # serialized_space JSON schema docs
│           ├── sample_config.json          # Example Genie space config
│           └── validation_checklist.md     # Pre-creation validation checklist
├── scripts/
│   ├── discover_salesforce_tables.py       # UC table discovery & profiling
│   ├── create_genie_space.py               # Genie space creation via REST API
│   ├── validate_config.py                  # Configuration validator
│   └── manage_genie_space.py               # Retrieve/update existing spaces
├── .claude-plugin/
│   └── plugin.json
└── .gitignore
```

## Best Practices (from prompt-to-genie)

- **SQL over text** — Use SQL expressions (measures, filters, dimensions) rather than text instructions wherever possible
- **Enable prompt matching** — Turn on `enable_format_assistance` and `enable_entity_matching` for categorical columns (Stage, Status, Type, etc.)
- **Table-qualify all columns** — Every column reference in sql_snippets must use `table.column` format
- **Relationship annotations** — Join specs must include `--rt=FROM_RELATIONSHIP_TYPE_*--` annotations
- **Benchmark everything** — Include 10-20 benchmark questions with ground-truth SQL
- **Validate before creating** — Run `validate_config.py` on every config before hitting the API

## Credits

Built on patterns from [prompt-to-genie](https://github.com/sean-zhang-dbx/prompt-to-genie) by Sean Zhang.
