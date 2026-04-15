# Pre-Creation Validation Checklist

Run through this checklist before calling the Genie Space creation API. Every item must pass.

## Structural Checks

- [ ] `version` is `2`
- [ ] All IDs are exactly 32 lowercase hex characters
- [ ] No duplicate IDs across any collection
- [ ] Tables sorted alphabetically by `identifier`
- [ ] Column configs sorted alphabetically by `column_name` within each table
- [ ] All ID-bearing items sorted alphabetically by `id` within their collection

## Table Checks

- [ ] All 10 Salesforce tables are present (Account, Contact, Opportunity, Lead, Case, Task, Event, Campaign, CampaignMember, User)
- [ ] Table identifiers are valid three-part names: `catalog.schema.table`
- [ ] Every table has a description
- [ ] Tables actually exist and are accessible (run `DESCRIBE TABLE` for each)

## Column Config Checks

- [ ] Categorical columns have `enable_format_assistance: true` set
- [ ] Columns with `enable_entity_matching: true` also have `enable_format_assistance: true`
- [ ] Excluded columns do NOT have prompt matching enabled
- [ ] Column names match actual table columns (case-sensitive)

## Join Spec Checks

- [ ] Every join_spec `sql` array has exactly 2 elements
- [ ] First element: join condition with backtick-quoted table references
- [ ] Second element: relationship type annotation (`--rt=FROM_RELATIONSHIP_TYPE_*--`)
- [ ] Valid relationship types only: MANY_TO_ONE, ONE_TO_MANY, ONE_TO_ONE, MANY_TO_MANY
- [ ] All foreign key relationships are covered (especially OwnerId → User.Id)

## SQL Snippet Checks

- [ ] All column references are table-qualified (`table.column`, not bare `column`)
- [ ] Filter expressions are Boolean only — no `WHERE` keyword
- [ ] Measure aliases are descriptive and unique
- [ ] Dimension expressions use correct Databricks SQL syntax

## Text Instruction Checks

- [ ] Every content element ends with `\n`
- [ ] No placeholder or TODO text
- [ ] Business logic is specific and accurate (fiscal calendar, metric definitions)
- [ ] Total instruction count ≤ 100 (text blocks + example SQLs + sql_functions)

## Sample Question Checks

- [ ] 3-5 sample questions defined
- [ ] Questions are natural language (not SQL)
- [ ] Questions cover different tables and use cases
- [ ] Questions are answerable with the configured tables and joins

## Benchmark Checks

- [ ] 10-20 benchmark questions defined
- [ ] Each benchmark has ground-truth SQL
- [ ] Core benchmarks: example questions with 2-4 alternate phrasings
- [ ] Stretch benchmarks: new questions with independently written SQL
- [ ] All benchmark SQL is executable and returns correct results
- [ ] Benchmark SQL is minimal (only columns implied by the question)

## Example SQL Checks

- [ ] Each example SQL is executable against the configured tables
- [ ] SQL arrays are properly formatted (one clause per element, ending with `\n`)
- [ ] Usage guidance is provided for each example
- [ ] Example SQLs cover the most common query patterns

## Final Checks

- [ ] Warehouse ID is valid and warehouse is running (Pro or Serverless)
- [ ] Parent path exists in the workspace
- [ ] User has CREATE permission on the parent path
- [ ] User has SELECT on all referenced tables
- [ ] Run `validate_config.py` — zero errors, review all warnings
