# Product rules and limits

This fictional catalogue demonstrates a supplier workflow. Package entitlements, extras, organisations, units, prices and terms are examples, not supplier commitments.

A bundle adds missing products. Buyers resolve conflicting packages and quantities before the estimate changes. A product can appear once per draft. Prices are whole USD. Extras specify a billing period and unit. Flat charges apply once per product selection, while per-unit charges scale with quantity. Monitoring is monthly per site and migration is a one-time project charge. Hardware and individual clinic visits are billed once. Managed support and software are monthly. A single optional site setup costs $85. Taxes, discounts and proration are outside the demo. The PDF uses a sample 14-day validity period. Expiry is informational.

## Review process

A staff member starts review and can approve, request changes or decline. Feedback on a decision is customer-visible. Staff notes use a separate private field. Resubmitting a requested revision preserves the previous estimate and links the new record. Approval moves to onboarding, implementation and handover. Support accepts one active issue per request. Staff can claim or reassign it. Only the current assignee can resolve it. The history retains issue descriptions and resolution notes.

## Data and hosting

Use fictional data only. Customers access their ten most recent requests through a browser session. Staff accounts see all records. Closing the browser or changing the signing key may end access. Local debug mode is for development only.

The optional Render blueprint targets a free, disposable customer demo. SQLite data and staff accounts can disappear on restart, spin-down or redeploy. No staff credentials are seeded. Demonstrate the staff journey locally. The blueprint requires a Render external hostname and generated signing key. Before any real pilot, add persistent storage, customer identity, organisation-level permissions, retention policies, abuse controls and formal supplier pricing. No payments, notifications or provisioning occur.
## Access and revision boundaries

The public tour uses a fixed retail scenario. It never reads supplier records. Staff open the paginated queue to see real demo submissions. Their decision notes are public to that customer unless entered in the private notes field.

Removing every product during revision keeps the link to the prior estimate. Cancel revision discards the revised draft only. Submitting creates a new reference, and the PDF identifies the previous quotation. The original is retained as superseded.

## Ownership

No open-source licence is granted with this sample. Contact the project owner before reusing or redistributing it.
