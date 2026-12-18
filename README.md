# Mintlify Starter Kit

Click on `Use this template` to copy the Mintlify starter kit. The starter kit contains examples including

- Guide pages
- Navigation
- Customizations
- API Reference pages
- Use of popular components

### Development

Install the [Mintlify CLI](https://www.npmjs.com/package/mintlify) to preview the documentation changes locally. To install, use the following command

```
npm i -g mintlify
```

Run the following command at the root of your documentation (where docs.json is)

```
mintlify dev
```

### Publishing Changes

Install our Github App to auto propagate changes from your repo to your deployment. Changes will be deployed to production automatically after pushing to the default branch. Find the link to install on your dashboard. 

#### Troubleshooting

- Mintlify dev isn't running - Run `mintlify install` it'll re-install dependencies.
- Page loads as a 404 - Make sure you are running in a folder with `docs.json`

# Updating the docs after an API release

With Claude Code, just ask for a documentation update ("fais une update de la doc"). The `update-api-docs` skill (`.claude/skills/update-api-docs/SKILL.md`) runs the whole workflow: it fetches the latest spec from production, diffs it, finds credit costs and context in the API codebase (`../api`), updates the pages, and only asks what it can't find. Other agents can follow the same file.

## Swagger password

The script fetches the spec from production with the Swagger password. Put it in a `.env` file at the repo root, which is gitignored (see `.env.example`):

```
SWAGGER_PASSWORD=...
```

An exported `SWAGGER_PASSWORD` environment variable works too, and wins over `.env`.

## Open API schema preparation

Start from the last published spec, then create the new filtered one. Deprecated **properties** are removed from the published spec (deprecated **endpoints** are kept as-is). Endpoint descriptions (shown as an ugly subtitle by Mintlify) and timestamp bounds are removed too. Update the version number before running the command.

```
git show HEAD:openapi.json > openapi-old.json
python prepare-openapi-schema.py --version "0.4.0"
```

By default the script writes `openapi.json` and keeps the `/v0/*` endpoints (change with `--pattern`, repeatable). You can pass the password with `--password`, or a local file instead of fetching production:

```
python prepare-openapi-schema.py --input-file ~/Downloads/input.json --version "0.4.0"
```

Be careful not to put the input file at the root of the project, it can be detected and used by mintlify instead of `openapi.json`

The script also writes a structured JSON report of removed fields to `openapi-deprecated.json`. Use it to add MDX callouts on endpoint pages. See `AGENTS.md` for the documentation conventions.
