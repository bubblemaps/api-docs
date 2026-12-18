---
name: update-api-docs
description: Update the Bubblemaps Data API documentation after an API release, end to end. Fetches the latest OpenAPI schema from production, prepares it, diffs it against the previous one, finds credit costs and context in the ../api codebase and its merged PRs, then updates the MDX pages, docs.json navigation and redirects, changelog, Agentic Payments page and README, asking only what it can't find. Use it whenever the user asks for a documentation update or a docs release ("fais une update de la doc", "update the docs", "new API version", "document the new endpoints"), or mentions an API release or schema change to document, even if they don't mention OpenAPI.
---

# Update the Data API docs after an API release

The goal: the user says "documentation update", and you deliver a validated, committed-ready docs update, asking only the questions that neither the spec nor the API code can answer.

Read `AGENTS.md` at the repo root first. It holds the conventions this workflow relies on: endpoint lifecycle (live, deprecated, removed), changelog format, redirects, MDX escaping and writing style. This skill is the procedure. When the two disagree, follow AGENTS.md and tell the user.

Work from the api-docs repo root. The API codebase is expected at `../api` (GitHub: `bubblemaps/api`).

## 1. Fetch and prepare the schema

```bash
git show HEAD:openapi.json > openapi-old.json
python prepare-openapi-schema.py --version <current info.version>
```

- Take `openapi-old.json` from `HEAD` rather than renaming files: it's always the last published spec, even if you run the steps twice.
- The script fetches the latest spec from production and reads the Swagger password from `SWAGGER_PASSWORD`, in the environment or in the gitignored `.env` at the repo root. Never ask for the password in the chat and never read `.env`. If the script says the password is missing, ask the user to add `SWAGGER_PASSWORD=...` to `.env` (see `.env.example`) and wait. On an HTTP 401, the password is wrong: say so.
- Run it with the current version for now. You'll pick the new version once you know what changed, then run the script again (step 4).
- Note what the script prints: the deprecated fields it stripped (also in `openapi-deprecated.json`), the endpoint descriptions it stripped, and the timestamp bounds it stripped. You'll need the first two.

## 2. See what changed

```bash
python .claude/skills/update-api-docs/scripts/diff_openapi.py openapi-old.json openapi.json
```

It lists added, removed and changed operations (parameters, body, responses, deprecation) and schemas (properties, required, enums such as `ChainIdV0`). Look at the details of each change in `openapi.json` itself: parameter titles and descriptions, field descriptions, defaults.

If nothing changed but the version, tell the user and stop.

## 3. Gather context in the API code

The spec says what exists, not what it costs or why. Read the API code from `origin/production`, the branch the spec comes from, without touching the user's checkout:

```bash
git -C ../api fetch -q origin production
git -C ../api show origin/production:app/lib/v0_credits.py
```

If `../api` isn't there, use `gh api repos/bubblemaps/api/contents/<path>?ref=production` instead, or ask the user where it is.

Where to look:

- **Credit costs**: `app/lib/v0_credits.py` (`V0CreditPricing`), the `set_credits_consumed_and_params(...)` call in the route handler (`app/routers/v0/*.py`), and the `credits()` methods of the params and body models (`app/schemas/v0/*.py`). Document what the code bills, including optional parameters that add credits (table rows on the map and holders pages), and parameters that cost nothing extra (leave them out of the table). If an existing page disagrees with the code, fix it and tell the user.
- **Failed requests**: `non_2xx_credits_floor` in `app/globals.py` (documented in `data/api/authentication.mdx`).
- **Plan restrictions**: a route with `verify_client_permission(...)` in its dependencies is only available on custom plans (like address metadata).
- **Agentic payments (x402)**: `V0_ROUTE_CREDITS` and `V0_API_KEY_ONLY_ROUTES` in `app/x402_payments.py`, and `x402_credit_price_usd` and `x402_min_price_usd` in `app/globals.py`. A new endpoint is either payable with x402 or API-key only: keep the Available Endpoints section of `data/api/agentic-payments.mdx` right, and the price and example there in line with the settings.
- **Why and how**: the merged PRs behind each change. Find them with:

  ```bash
  gh pr list --repo bubblemaps/api --state merged --search "merged:>=<date of the last changelog page>" --limit 100 --json number,title,mergedAt
  gh pr view <number> --repo bubblemaps/api --comments
  ```

  Read the description and the whole discussion. Limits, caveats and decisions agreed in review must reach the docs (for example, what `cutoff_transfers` doesn't cut was settled in a PR thread). Later commits can make a PR description outdated, so when it disagrees with the code on `origin/production`, trust the code.

## 4. Ask the user, once

Gather everything you couldn't find, and ask it all in one message (AskUserQuestion works well when there are options to pick from). Typically:

- **The version**, with your proposal. The history so far: a minor bump when endpoints are added, deprecated or removed, or response fields are deprecated or removed (0.2.0, 0.3.0, 0.4.0), and a patch for new chains, new fields or new parameters (0.2.1, 0.3.1, 0.3.2).
- **The removal date** of each new deprecation (endpoint, field or chain). Never invent one.
- **A credit cost** only if the code really doesn't tell (AGENTS.md: never invent one).
- **Beta status** of a new endpoint, only if the PRs hint at it.
- Anything else that is truly ambiguous.

Don't ask about the changelog date: use today's date and say so in your summary.

Then run the script again with the final version: `python prepare-openapi-schema.py --version <new version>`.

## 5. Update the docs

Follow AGENTS.md for each kind of change. The usual checklist:

- **New endpoints**: a page next to its resource (`data/api/tokens/`, `data/api/addresses/`, ...) with `openapi:` frontmatter, the credit cost `Info`, a one-line intro, and `Parameters` / `Response` sections only for what the schema doesn't already make obvious. Add it to `docs.json`.
- **Changed endpoints**: new parameters and behaviors on the existing page, with their credit cost if they have one.
- **Stripped endpoint descriptions**: the script removes them because Mintlify shows them as an ugly subtitle (it keeps the ones of deprecated endpoints, which announce the deprecation). For each one, check that the page body covers its content, and add what's missing.
- **Deprecations**: move the page to `data/api/deprecated/`, add the redirect and the collapsed Deprecated group. Give the deprecated page a title that differs from its replacement if both have the same summary. Deprecated response fields get a `Warning` on each live page that returns them (`openapi-deprecated.json` lists them by endpoint).
- **Removals**: tombstone in `data/api/removed/`, redirect, `[Edit: ...]` line on the original deprecation changelog, and drop the "deprecated" warnings from the live pages.
- **New chains**: the iFrame quickstart list and `snippets/IframeDemo.jsx` too.
- **Changelog**: `data/api/changelog/YYYY-MM-DD.mdx`, first in the Changelog group of `docs.json`, plus a short summary at the top of `data/api/changelog/index.mdx`. Copy the structure of the latest page.
- **README**: the version in the example commands.
- **Other pages** that a change affects: authentication (credits, failed requests), agentic payments, token model, metrics, introduction.

Write the way the Writing section of AGENTS.md says.

## 6. Verify

```bash
mintlify validate
mintlify openapi-check openapi.json
mintlify broken-links
grep -rn "TODO" data/
```

`broken-links` reports 7 historical broken links in the changelogs of 2026-04-29 and 2026-05-22: AGENTS.md says to leave them. Anything else is yours to fix.

If `mintlify dev` is running (`curl -s -o /dev/null -w '%{http_code}' http://localhost:3000`), open the changed pages in the browser and check the rendering: a `{chain}` that vanished, a `$` rendered as math, a broken callout.

## 7. Report and commit

Tell the user, in their language:

- what changed in the API, and what you changed in the docs, page by page;
- where facts came from when it matters (code, PR, spec);
- what you assumed (changelog date) and anything you'd like them to double-check (prices, caveats);
- disagreements you found (an existing page wrong against the code, an outdated PR description).

Don't commit until the user asks. Then commit directly on `main` (no branch on this repo), and never push unless they ask.
