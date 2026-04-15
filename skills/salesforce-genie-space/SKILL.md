---
name: salesforce-genie-space
description: >
  Build a Databricks Genie Space for Salesforce CRM data ingested via Lakeflow Connect.
  Triggers on: "build me a salesforce genie space", "salesforce genie", "genie space for salesforce",
  "create a genie room for salesforce", "sfdc genie", "CRM genie space", "salesforce natural language",
  "genie for sales data", "lakeflow connect genie". Use this whenever the user wants to create a Genie
  Space backed by Salesforce tables in Unity Catalog.
---

# Salesforce Genie Space Builder

Create a Databricks Genie Space pre-configured for the top 10 Salesforce objects ingested via Lakeflow Connect. The space enables natural-language questions against Account, Contact, Opportunity, Lead, Case, Task, Event, Campaign, CampaignMember, and User data.

## Prerequisites

Before starting, ensure:
1. **Databricks CLI is authenticated** — use the `databricks-authentication` skill if needed
2. **A SQL warehouse exists** — Pro or Serverless (the skill will help discover one)
3. **Salesforce tables are ingested** — via Lakeflow Connect into a Unity Catalog catalog

## Workflow

### Step 1 — Authenticate and Discover Resources

```bash
# Verify authentication
databricks auth profiles

# List available SQL warehouses (need Pro or Serverless)
databricks warehouses list --output json | python3 -c "
import json, sys
wh = json.load(sys.stdin)
for w in wh.get('warehouses', wh) if isinstance(wh, dict) else wh:
    wt = w.get('warehouse_type', 'UNKNOWN')
    if wt in ('PRO', 'TYPE_UNSPECIFIED') or w.get('enable_serverless_compute'):
        print(f\"{w['id']:20s}  {w['name']:30s}  {w.get('state','?'):10s}  {wt}\")
"
```

Ask the user to select a warehouse, or use the first running one.

### Step 2 — Find the Salesforce Catalog/Schema

The 10 required tables (from Lakeflow Connect) are:
- `account`, `contact`, `opportunity`, `lead`, `case_table` (or `case`), `task`, `event`, `campaign`, `campaign_member`, `user_table` (or `user`)

**Strategy A — User provides catalog.schema:**
```bash
databricks tables list <catalog>.<schema> --output json
```

**Strategy B — Search Unity Catalog:**
```bash
# Search for catalogs/schemas containing "salesforce" or "sfdc"
databricks tables search --query "account" --output json | python3 -c "
import json, sys
results = json.load(sys.stdin)
schemas = set()
for t in results.get('tables', []):
    fqn = t['full_name']
    parts = fqn.split('.')
    if len(parts) == 3:
        schemas.add(f'{parts[0]}.{parts[1]}')
for s in sorted(schemas):
    print(s)
"
```

Once the catalog.schema is identified, verify all 10 tables exist:

```bash
python3 scripts/discover_salesforce_tables.py --catalog <CATALOG> --schema <SCHEMA>
```

**CHECKPOINT: Pause here.** Confirm with the user:
- Which catalog.schema to use
- Which warehouse to use
- Whether any tables are named differently (e.g., `case_sf` instead of `case`)

### Step 3 — Profile Tables and Columns

For each table, collect:
- Row count
- Column names, types, and descriptions
- Distinct value counts for categorical columns (Stage, Status, Type, etc.)
- Date ranges for temporal columns (CreatedDate, CloseDate, etc.)

```bash
# Profile a table
databricks api post /api/2.0/sql/statements/ --json '{
  "warehouse_id": "<WAREHOUSE_ID>",
  "statement": "DESCRIBE TABLE EXTENDED <catalog>.<schema>.<table>",
  "wait_timeout": "30s"
}'
```

Key columns to profile for entity matching:
- `opportunity.stagename` — Prospecting, Qualification, Proposal, Negotiation, Closed Won, Closed Lost
- `opportunity.forecastcategory` — Pipeline, Best Case, Commit, Omitted, Closed
- `lead.status` — Open, Working, Closed, Converted
- `case.status` — New, Working, Escalated, Closed
- `case.priority` — Low, Medium, High, Critical
- `campaign.type` — Email, Webinar, Conference, Advertisement, etc.
- `task.status` — Not Started, In Progress, Completed, Deferred

**CHECKPOINT: Pause here.** Share the table profiles with the user. Ask:
- Are there custom fields that should be included?
- Are there business-specific metric definitions (e.g., ARR calculation, fiscal year start)?
- Should any columns be excluded (PII, internal-only)?

### Step 4 — Generate the Genie Space Configuration

Read the full schema reference: `resources/schema_reference.md`
Read the table definitions: `resources/salesforce_tables.md`

Use the template in `resources/sample_config.json` as a starting point and customize based on profiling results.

**Key configuration elements:**

#### Sample Questions (5 required)
```json
[
  "What are my fastest growing accounts by opportunity revenue?",
  "Show me open opportunities closing this quarter by stage",
  "Which leads converted to opportunities in the last 90 days?",
  "What is our case resolution rate by priority?",
  "How effective are our campaigns by type and member count?"
]
```

#### Join Specifications
Define all relationships between the 10 tables. Critical joins:
- Account ← Opportunity (ONE_TO_MANY)
- Account ← Contact (ONE_TO_MANY)
- Account ← Case (ONE_TO_MANY)
- Contact ← CampaignMember (ONE_TO_MANY)
- Lead ← CampaignMember (ONE_TO_MANY)
- Campaign ← CampaignMember (ONE_TO_MANY)
- User → Opportunity (owner), Account (owner), Case (owner), Lead (owner)

#### SQL Expressions
Define measures, filters, and dimensions:
- **Measures**: Total pipeline, win rate, avg deal size, case resolution time, conversion rate
- **Filters**: Open pipeline, high-priority cases, converted leads, active campaigns
- **Dimensions**: Fiscal quarter, deal size band, account tier, lead source

#### Text Instructions
Include Salesforce-specific business logic:
- Stage progression definitions
- Fiscal calendar rules
- Metric calculation formulas
- Common terminology mappings

**CHECKPOINT: Pause here.** Present the full configuration to the user for review before creating.

### Step 5 — Validate the Configuration

```bash
python3 scripts/validate_config.py --config /tmp/salesforce_genie_config.json
```

Fix any errors or warnings before proceeding. Common issues:
- Missing relationship type annotations on join specs
- Bare column names (must be table-qualified)
- Filter expressions containing `WHERE` keyword
- Text instructions not ending with `\n`
- IDs not sorted alphabetically

### Step 6 — Create the Genie Space

```bash
python3 scripts/create_genie_space.py \
  --title "Salesforce CRM Intelligence" \
  --description "Ask natural-language questions about Accounts, Opportunities, Contacts, Leads, Cases, Campaigns, and more — powered by Lakeflow Connect." \
  --warehouse-id <WAREHOUSE_ID> \
  --parent-path /Workspace/Users/$USER/genie-spaces \
  --config /tmp/salesforce_genie_config.json
```

### Step 7 — Test with Benchmark Questions

After creation, run the benchmark questions to verify accuracy:

```bash
python3 scripts/manage_genie_space.py --space-id <SPACE_ID> --benchmark
```

Test these questions manually:
1. "What are my fastest growing accounts?"
2. "Show me open opportunities closing this quarter"
3. "Which leads converted to opportunities recently?"
4. "What is our average deal size by stage?"
5. "How many open cases do we have by priority?"

Report results to the user with accuracy scores.

## Configuration Reference

For the complete JSON schema and field reference, read: `resources/schema_reference.md`
For the Salesforce table/column reference, read: `resources/salesforce_tables.md`
For a complete example config, read: `resources/sample_config.json`
For the pre-creation validation checklist, read: `resources/validation_checklist.md`

## Troubleshooting

| Issue | Fix |
|-------|-----|
| `proto parsing error` | Missing `--rt=...--` annotation in join_specs SQL array |
| `table not found` | Verify catalog.schema.table path; Lakeflow Connect may use different casing |
| `permission denied` | User needs SELECT on tables and USE on catalog/schema |
| `warehouse not eligible` | Must be Pro or Serverless warehouse |
| Entity matching not working | Set both `enable_format_assistance: true` AND `enable_entity_matching: true` on column |
