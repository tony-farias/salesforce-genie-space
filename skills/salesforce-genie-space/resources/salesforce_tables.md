# Salesforce Object Reference for Genie Space

The 10 standard Salesforce objects ingested via Lakeflow Connect. Column names follow Salesforce API naming conventions (camelCase) unless the ingestion pipeline transforms them to snake_case.

## 1. Account

Core B2B entity representing customers, partners, or organizations.

| Column | Type | Description | Prompt Matching |
|--------|------|-------------|-----------------|
| `Id` | STRING | Salesforce record ID (18-char) | No |
| `Name` | STRING | Account name | Yes (entity) |
| `Type` | STRING | Customer, Partner, Prospect, etc. | Yes (format + entity) |
| `Industry` | STRING | Industry classification | Yes (format + entity) |
| `AnnualRevenue` | DOUBLE | Reported annual revenue | No |
| `NumberOfEmployees` | INT | Employee count | No |
| `BillingCity` | STRING | Billing city | Yes (entity) |
| `BillingState` | STRING | Billing state/province | Yes (format + entity) |
| `BillingCountry` | STRING | Billing country | Yes (format + entity) |
| `OwnerId` | STRING | FK to User | No |
| `CreatedDate` | TIMESTAMP | Record creation timestamp | No |
| `LastModifiedDate` | TIMESTAMP | Last modification timestamp | No |
| `IsDeleted` | BOOLEAN | Soft-delete flag | No |

**Description for Genie:** "Salesforce Account records representing customers, partners, and organizations. Each Account is owned by a User and can have related Contacts, Opportunities, and Cases."

---

## 2. Contact

People linked to Accounts.

| Column | Type | Description | Prompt Matching |
|--------|------|-------------|-----------------|
| `Id` | STRING | Record ID | No |
| `FirstName` | STRING | First name | No |
| `LastName` | STRING | Last name | No |
| `Email` | STRING | Email address | No |
| `Phone` | STRING | Phone number | No |
| `Title` | STRING | Job title | Yes (entity) |
| `Department` | STRING | Department | Yes (format + entity) |
| `AccountId` | STRING | FK to Account | No |
| `OwnerId` | STRING | FK to User | No |
| `LeadSource` | STRING | Original lead source | Yes (format + entity) |
| `CreatedDate` | TIMESTAMP | Record creation | No |
| `IsDeleted` | BOOLEAN | Soft-delete flag | No |

**Description for Genie:** "Salesforce Contact records — people associated with Accounts. Contacts can be linked to Opportunities, Cases, and Campaigns via CampaignMember."

---

## 3. Opportunity

Sales pipeline and revenue data.

| Column | Type | Description | Prompt Matching |
|--------|------|-------------|-----------------|
| `Id` | STRING | Record ID | No |
| `Name` | STRING | Opportunity name | No |
| `AccountId` | STRING | FK to Account | No |
| `Amount` | DOUBLE | Deal value | No |
| `StageName` | STRING | Pipeline stage | Yes (format + entity) |
| `Probability` | DOUBLE | Win probability (0-100) | No |
| `CloseDate` | DATE | Expected close date | No |
| `ForecastCategory` | STRING | Forecast bucket | Yes (format + entity) |
| `Type` | STRING | New Business, Expansion, Renewal | Yes (format + entity) |
| `LeadSource` | STRING | Lead origin | Yes (format + entity) |
| `OwnerId` | STRING | FK to User (sales rep) | No |
| `IsClosed` | BOOLEAN | Whether stage is closed | No |
| `IsWon` | BOOLEAN | Whether deal was won | No |
| `CreatedDate` | TIMESTAMP | Record creation | No |
| `LastModifiedDate` | TIMESTAMP | Last modification | No |
| `IsDeleted` | BOOLEAN | Soft-delete flag | No |

**Description for Genie:** "Salesforce Opportunity records representing deals in the sales pipeline. Each Opportunity belongs to an Account, is owned by a User, and progresses through stages toward close."

**Key Stages (typical):** Prospecting, Qualification, Needs Analysis, Value Proposition, Id. Decision Makers, Perception Analysis, Proposal/Price Quote, Negotiation/Review, Closed Won, Closed Lost

**Forecast Categories:** Pipeline, Best Case, Most Likely, Commit, Omitted, Closed

---

## 4. Lead

Pre-qualified prospects not yet linked to an Account.

| Column | Type | Description | Prompt Matching |
|--------|------|-------------|-----------------|
| `Id` | STRING | Record ID | No |
| `FirstName` | STRING | First name | No |
| `LastName` | STRING | Last name | No |
| `Company` | STRING | Company name | Yes (entity) |
| `Title` | STRING | Job title | Yes (entity) |
| `Email` | STRING | Email | No |
| `Phone` | STRING | Phone | No |
| `Status` | STRING | Lead status | Yes (format + entity) |
| `LeadSource` | STRING | Acquisition source | Yes (format + entity) |
| `Industry` | STRING | Industry | Yes (format + entity) |
| `AnnualRevenue` | DOUBLE | Estimated revenue | No |
| `NumberOfEmployees` | INT | Employee count | No |
| `IsConverted` | BOOLEAN | Whether converted to Contact/Opportunity | No |
| `ConvertedAccountId` | STRING | FK to Account (if converted) | No |
| `ConvertedContactId` | STRING | FK to Contact (if converted) | No |
| `ConvertedOpportunityId` | STRING | FK to Opportunity (if converted) | No |
| `ConvertedDate` | DATE | Conversion date | No |
| `OwnerId` | STRING | FK to User | No |
| `CreatedDate` | TIMESTAMP | Record creation | No |
| `IsDeleted` | BOOLEAN | Soft-delete flag | No |

**Description for Genie:** "Salesforce Lead records — pre-qualified prospects. Leads can be converted into Accounts, Contacts, and Opportunities. Linked to Campaigns via CampaignMember."

**Key Statuses (typical):** Open - Not Contacted, Working - Contacted, Closed - Converted, Closed - Not Converted

---

## 5. Case

Support tickets and service interactions.

| Column | Type | Description | Prompt Matching |
|--------|------|-------------|-----------------|
| `Id` | STRING | Record ID | No |
| `CaseNumber` | STRING | Human-readable case number | No |
| `Subject` | STRING | Case subject | No |
| `Description` | STRING | Detailed description | No |
| `Status` | STRING | Case status | Yes (format + entity) |
| `Priority` | STRING | Priority level | Yes (format + entity) |
| `Origin` | STRING | How case was opened | Yes (format + entity) |
| `Type` | STRING | Case type/category | Yes (format + entity) |
| `AccountId` | STRING | FK to Account | No |
| `ContactId` | STRING | FK to Contact | No |
| `OwnerId` | STRING | FK to User (agent) | No |
| `IsClosed` | BOOLEAN | Whether case is closed | No |
| `ClosedDate` | TIMESTAMP | When case was closed | No |
| `CreatedDate` | TIMESTAMP | Record creation | No |
| `IsDeleted` | BOOLEAN | Soft-delete flag | No |

**Description for Genie:** "Salesforce Case records representing support tickets and service interactions. Each Case is linked to an Account and Contact, owned by a support User."

**Key Statuses:** New, Working, Escalated, Closed
**Key Priorities:** Low, Medium, High, Critical
**Key Origins:** Phone, Email, Web, Chat

---

## 6. Task

To-dos and follow-ups tied to records.

| Column | Type | Description | Prompt Matching |
|--------|------|-------------|-----------------|
| `Id` | STRING | Record ID | No |
| `Subject` | STRING | Task subject | No |
| `Status` | STRING | Task status | Yes (format + entity) |
| `Priority` | STRING | Priority | Yes (format + entity) |
| `ActivityDate` | DATE | Due date | No |
| `WhoId` | STRING | FK to Contact or Lead | No |
| `WhatId` | STRING | FK to Account, Opportunity, etc. | No |
| `OwnerId` | STRING | FK to User (assignee) | No |
| `IsClosed` | BOOLEAN | Whether task is done | No |
| `CreatedDate` | TIMESTAMP | Record creation | No |
| `IsDeleted` | BOOLEAN | Soft-delete flag | No |

**Description for Genie:** "Salesforce Task records — to-dos, follow-ups, and action items tied to Contacts, Leads, Accounts, and Opportunities."

**Key Statuses:** Not Started, In Progress, Completed, Waiting on someone else, Deferred

---

## 7. Event

Meetings and calendar-style activities.

| Column | Type | Description | Prompt Matching |
|--------|------|-------------|-----------------|
| `Id` | STRING | Record ID | No |
| `Subject` | STRING | Event subject | No |
| `StartDateTime` | TIMESTAMP | Start time | No |
| `EndDateTime` | TIMESTAMP | End time | No |
| `DurationInMinutes` | INT | Duration | No |
| `Location` | STRING | Event location | No |
| `WhoId` | STRING | FK to Contact or Lead | No |
| `WhatId` | STRING | FK to Account, Opportunity, etc. | No |
| `OwnerId` | STRING | FK to User (organizer) | No |
| `IsAllDayEvent` | BOOLEAN | All-day flag | No |
| `CreatedDate` | TIMESTAMP | Record creation | No |
| `IsDeleted` | BOOLEAN | Soft-delete flag | No |

**Description for Genie:** "Salesforce Event records — meetings, calls, and calendar activities tied to Contacts, Leads, Accounts, and Opportunities."

---

## 8. Campaign

Marketing initiatives.

| Column | Type | Description | Prompt Matching |
|--------|------|-------------|-----------------|
| `Id` | STRING | Record ID | No |
| `Name` | STRING | Campaign name | Yes (entity) |
| `Type` | STRING | Campaign type | Yes (format + entity) |
| `Status` | STRING | Campaign status | Yes (format + entity) |
| `StartDate` | DATE | Campaign start | No |
| `EndDate` | DATE | Campaign end | No |
| `BudgetedCost` | DOUBLE | Planned budget | No |
| `ActualCost` | DOUBLE | Actual spend | No |
| `ExpectedRevenue` | DOUBLE | Expected revenue | No |
| `NumberOfLeads` | INT | Leads generated | No |
| `NumberOfConvertedLeads` | INT | Leads converted | No |
| `NumberOfContacts` | INT | Contacts associated | No |
| `NumberOfOpportunities` | INT | Opportunities attributed | No |
| `NumberOfWonOpportunities` | INT | Deals won | No |
| `AmountAllOpportunities` | DOUBLE | Total pipeline | No |
| `AmountWonOpportunities` | DOUBLE | Revenue won | No |
| `IsActive` | BOOLEAN | Active flag | No |
| `OwnerId` | STRING | FK to User | No |
| `CreatedDate` | TIMESTAMP | Record creation | No |
| `IsDeleted` | BOOLEAN | Soft-delete flag | No |

**Description for Genie:** "Salesforce Campaign records — marketing initiatives including email, webinar, conference, and advertising campaigns with associated costs and attribution metrics."

**Key Types:** Email, Webinar, Conference, Advertisement, Direct Mail, Partner, Referral Program
**Key Statuses:** Planned, In Progress, Completed, Aborted

---

## 9. CampaignMember

Join table linking people (Leads/Contacts) to Campaigns.

| Column | Type | Description | Prompt Matching |
|--------|------|-------------|-----------------|
| `Id` | STRING | Record ID | No |
| `CampaignId` | STRING | FK to Campaign | No |
| `LeadId` | STRING | FK to Lead (null if Contact) | No |
| `ContactId` | STRING | FK to Contact (null if Lead) | No |
| `Status` | STRING | Member status | Yes (format + entity) |
| `FirstRespondedDate` | DATE | First response date | No |
| `HasResponded` | BOOLEAN | Whether member responded | No |
| `CreatedDate` | TIMESTAMP | Record creation | No |
| `IsDeleted` | BOOLEAN | Soft-delete flag | No |

**Description for Genie:** "Salesforce CampaignMember records — the link between Campaigns and the Leads or Contacts who are members. Tracks engagement status and response."

**Key Statuses:** Sent, Responded, Attended, No Show

---

## 10. User

Salesforce user directory and ownership/attribution.

| Column | Type | Description | Prompt Matching |
|--------|------|-------------|-----------------|
| `Id` | STRING | User ID | No |
| `FirstName` | STRING | First name | No |
| `LastName` | STRING | Last name | No |
| `Name` | STRING | Full name | Yes (entity) |
| `Email` | STRING | Email | No |
| `Username` | STRING | Salesforce username | No |
| `Title` | STRING | Job title | Yes (entity) |
| `Department` | STRING | Department | Yes (format + entity) |
| `UserRoleId` | STRING | FK to UserRole | No |
| `ProfileId` | STRING | FK to Profile | No |
| `IsActive` | BOOLEAN | Active user flag | No |
| `CreatedDate` | TIMESTAMP | Record creation | No |

**Description for Genie:** "Salesforce User records — the people who own Accounts, Opportunities, Cases, Leads, and other records. Used for attribution, team performance, and ownership analysis."

---

## Standard Join Relationships

| Left Table | Right Table | Join Key | Relationship |
|------------|-------------|----------|--------------|
| Opportunity | Account | `opportunity.AccountId = account.Id` | MANY_TO_ONE |
| Opportunity | User | `opportunity.OwnerId = user.Id` | MANY_TO_ONE |
| Contact | Account | `contact.AccountId = account.Id` | MANY_TO_ONE |
| Lead | User | `lead.OwnerId = user.Id` | MANY_TO_ONE |
| Case | Account | `case.AccountId = account.Id` | MANY_TO_ONE |
| Case | Contact | `case.ContactId = contact.Id` | MANY_TO_ONE |
| Case | User | `case.OwnerId = user.Id` | MANY_TO_ONE |
| Task | User | `task.OwnerId = user.Id` | MANY_TO_ONE |
| Event | User | `event.OwnerId = user.Id` | MANY_TO_ONE |
| Account | User | `account.OwnerId = user.Id` | MANY_TO_ONE |
| CampaignMember | Campaign | `campaign_member.CampaignId = campaign.Id` | MANY_TO_ONE |
| CampaignMember | Contact | `campaign_member.ContactId = contact.Id` | MANY_TO_ONE |
| CampaignMember | Lead | `campaign_member.LeadId = lead.Id` | MANY_TO_ONE |
| Campaign | User | `campaign.OwnerId = user.Id` | MANY_TO_ONE |
