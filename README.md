# FeePlan

A school fees planner for parents, built for the Open Agentic Web Challenge. Three sites:
`planner/` (the entry) and two demo schools, `mango-hill/` and `lakeview/`. All schools and fees are made up.

The planner asks each school's agents (after the parent agrees) about requirements and payment rules.
All money arithmetic is done in code (`src/plan.js`), never by the model.

Built with the agentify-website skill and runtime from
https://github.com/cognizant-ai-labs/agentic-web (see `*/runtime/LICENSE.txt`).

## Run locally (Node 22+)

    node serve.mjs          # then open http://127.0.0.1:8080/

In "AI model settings" on the page, enter your own AI provider key.

## Change something

Edit files in `src/` (school fees are in `src/generate.py`), never the generated folders. Then:

    KIT=/path/to/agentic-web/skills/agentify-website ./build.sh

## Deploy

1. Make three Vercel projects from this repo, with Root Directory `planner`, `mango-hill` and `lakeview`.
2. Put the three https addresses in `ORIGINS` in `src/generate.py`, run `build.sh`, commit and push.
3. Check: `node /path/to/agentic-web/conformance/check_site.mjs https://<planner address>/`
