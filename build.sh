#!/bin/sh
# Regenerates the three sites. Usage: KIT=/path/to/agentic-web/skills/agentify-website ./build.sh
set -e
cd "$(dirname "$0")"
: "${KIT:?Set KIT to the agentify-website skill folder of the starter repo}"
python3 src/generate.py
for s in mango-hill:mango_hill lakeview:lakeview planner:feeplan; do
  node "$KIT/scripts/build_network.mjs" "${s%:*}/${s#*:}.hocon" --manifest "${s%:*}/agent-manifest.json"
done
