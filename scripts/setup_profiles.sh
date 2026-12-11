#!/usr/bin/env bash
# Create the three OpenRouter agent profiles MinionBench uses.
# Needs OPENROUTER_API_KEY in the environment (or in .env).
set -euo pipefail
cd "$(dirname "$0")/.."
if [ -f .env ]; then set -a; . ./.env; set +a; fi
: "${OPENROUTER_API_KEY:?set OPENROUTER_API_KEY first (see .env.example)}"

openminion setup --agent gpt41mini --provider openrouter --model openai/gpt-4.1-mini   --no-chat --check-provider
openminion setup --agent gptoss20b --provider openrouter --model openai/gpt-oss-20b    --no-chat
openminion setup --agent gemma4    --provider openrouter --model google/gemma-4-31b-it --no-chat

# Optional: Cortensor Portal, if CORTENSOR_API_KEY is set
if [ -n "${CORTENSOR_API_KEY:-}" ]; then
  openminion setup --agent portal --provider cortensor-portal --model oss-20b --no-chat
fi

# `setup --agent` makes the last profile the default (finding F-08); say which one it is.
python3 -c "import json;print('default agent:', json.load(open('.openminion/agents.json'))['default_agent'])"
