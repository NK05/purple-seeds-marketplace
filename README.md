# Purple Seeds Marketplace

[Live demo](https://marketplace.purpleseeds.tech/) · [Supplier tour](https://marketplace.purpleseeds.tech/supplier/demo/) · [Purple Seeds](https://purpleseeds.tech/)

A shop owner opening a second branch has two questions. How much will it cost to open the doors, and how much will the shop pay each month?

I built Purple Seeds to help businesses put together a request for software, equipment and support before they speak to a supplier. The supplier can review the same breakdown and follow the job through setup and handover.

**Django · Python · SQLite · ReportLab** &nbsp; · &nbsp; [Run locally](#run-locally) · [Sample PDF](docs/estimate.pdf) · [Supplier queue](docs/desk.png) · [Guided tour](docs/tour.png)

![Four starting points for a business estimate](docs/catalogue.png)

## Try the retail example

Choose **Open a second branch** and add installation. With the sample prices, the first month costs **$833**. From the second month the shop pays **$108** for the two point of sale packages.

| Selection | Paid once | Each month |
| --- | ---: | ---: |
| Two Counter packages with Gift Cards | — | $108 |
| Two retail hardware kits | $520 | — |
| Onsite IT clinic | $120 | — |
| Installation at one site | $85 | — |
| **Total** | **$725** | **$108** |

Edit the point of sale package and untick Gift Cards. Each till costs $15 less per month. The first month drops to $803 and the monthly bill falls to $78.

[Cost breakdown](docs/estimate.png) · [Compare packages](docs/packages.png) · [Mobile view](docs/mobile.png) · [Support request](docs/support.png)

If you already have a till in your estimate, adding the retail bundle opens a [side-by-side comparison](docs/conflict.png). You can keep your till or adopt the two-till setup. Both options show the full first-month cost.

## Follow a request

For a quick walkthrough, choose **Supplier tour**. It uses a fictional order and works without an account. To try both roles yourself, follow these steps.


1. Choose a starter bundle for retail, education, professional services or a small office. You can also browse the 17 products individually.
2. Review quantities, packages and extras. Choose **Request a demo quote**, then download the itemised PDF in **My requests**.
3. In a separate browser session, sign in to **Staff** with a local staff account. Start review. Approve the request, begin setup and complete handover. To try a revision instead, enter feedback and request changes. The customer can edit and resubmit without losing the original estimate.
4. Refresh **My requests** in the customer session. Describe an issue and set its priority. Claim the ticket at the supplier desk, record a resolution and refresh the customer history.

## Supplier queue

A supplier can filter requests by organisation, reference or stage, then open a request to review the estimate and record a decision. The [guided tour](docs/tour.png) follows the same customer through a revision and a support call.

![Supplier queue with five fictional requests at different stages](docs/desk.png)

## Run locally

Use Python 3.12 in a virtual environment. From the repository root, run

```sh
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py test
python manage.py createsuperuser
python manage.py runserver
```

Open [the local marketplace](http://127.0.0.1:8000/). Creating a user is optional for the customer walkthrough. Use a dedicated local account for the supplier demonstration.

## How it works

![Customer estimates become saved quotes and PDFs. Staff can request revisions or approve setup and support.](docs/flow.svg)
- [Package rules](marketplace/services/packages.py) define the bundles and billing periods. The [catalogue](marketplace/services/catalog.py) defines features and extras. Each product appears once. Conflicting choices require an explicit decision. [Pricing](marketplace/services/pricing.py) splits one-time and monthly charges before adding installation.
- [Django views](marketplace/views.py) validate selections against the catalogue and recalculate totals on the server. The browser provides an immediate preview.
- [Request records](marketplace/models.py) keep the submitted prices and quantities. A unique draft revision prevents duplicate submissions. A supplier action only applies at the expected stage.
- [PDF generation](marketplace/services/document.py) uses the stored snapshot so later catalogue edits do not reprice an existing request.
- [Tests](marketplace/tests.py) cover all catalogue tiers, invalid inputs, bundles, pricing, duplicate actions, session access, support and multi-page document generation.

## Working across tabs

Changing the demo business saves it with the draft. If another tab has since changed your estimate, an older form returns you to the latest selection with a warning. See the [education example](docs/academy.pdf) and [outdated tab warning](docs/stale.png).

## Verification

The [browser walkthrough](tests/browser.cjs) uses a temporary Django test database and separate browser sessions. To run it with Node.js 22 or 24 installed, use

```sh
npm install --no-save --no-package-lock playwright@1.62.1
npx playwright install chromium
python manage.py test marketplace.browser_checks
```

Screenshots and sample PDFs go to `browser-output/`. The walkthrough covers conflicting quantities, a supplier decision, support resolution and replacing every item in a revision.


Run `python manage.py test` to check the catalogue, price calculations, access controls, revision history, private notes and ticket ownership. The [CI workflow](.github/workflows/check.yml) also checks migrations and static asset collection.

The [free Render demo](render.yaml) may take a minute to wake up after inactivity. Local SQLite records and accounts disappear when the instance is replaced or spins down. Keep supplier testing local and use synthetic data.

## Demo boundaries

Package entitlements, bundle contents, billing periods and installation fees are illustrative. Each extra has its own billing unit and frequency. For example, migration is a single project fee while monitoring recurs monthly per site. Taxes are excluded. The supplier desk records progress manually. Choose a fictional business and use only sample details. Staff can leave private notes and filter by status, organisation or reference. No messages, payments or provisioning leave the demo.

The customer session links to the ten most recent requests. Staff can see all saved requests in the local database. Closing the browser or restarting the server can end customer access. The local development server uses debug mode and a temporary key unless DJANGO_SECRET_KEY is set.

[Product decisions and verification](docs/review.md)
