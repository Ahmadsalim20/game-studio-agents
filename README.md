# Game Studio Agents

**English** · [العربية](README.ar.md)

A lightweight multi-agent game studio built with [Google ADK](https://google.github.io/adk-docs/) and Gemini. Give it a game idea and its agents design it, balance its numbers with real simulations, and write a playable Python prototype.

## Agents

| Agent | Role | Tools |
|---|---|---|
| `studio_director` | Coordinator: routes each request to the right agent | — |
| `creative_designer` | Game concept, mechanics, levels, story and characters | `save_file` |
| `balance_lab` | Balance analysis, battle and economy simulations | `analyze_unit_balance`, `simulate_battle`, `simulate_economy`, `roll_dice` |
| `dev_qa` | Writes and checks a Python prototype | `check_python_code`, `save_file` |
| `quick_production` | Full pipeline: design → balance → code | The three agents above, in order |

```
studio_director
├── creative_designer
├── balance_lab
├── dev_qa
└── quick_production  (SequentialAgent)
    ├── pipe_creative_designer
    ├── pipe_balance_lab
    └── pipe_dev_qa
```

Simulations run as real Python code (Monte Carlo) in `game_studio/tools.py`, so the model never guesses the numbers. Agents can only write files inside `game_output/`.

## Getting started

Requirements: Python 3.10 or newer (tested on 3.13) and a Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey).

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy game_studio\.env.example game_studio\.env
```

On macOS or Linux, activate with `source .venv/bin/activate` and copy with `cp`.

Open `game_studio/.env` and replace `your_key_here` with your key.

**Web UI** (then open http://localhost:8000):

```powershell
adk web game_studio
```

**Terminal:**

```powershell
python run_studio.py
```

## Example prompts

- "Design a desert strategy game with 4 unit types"
- "Simulate a battle between a knight (200 HP, 25 damage) and an archer (70 HP, 12 damage) and suggest a balance"
- "Build me a complete pirate game"

Agents reply in Arabic by default. To change the reply language, edit the `COMMON` rules in `game_studio/agent.py`.

## Quota usage

The default model is `gemini-3.5-flash-lite`, which has higher free-tier limits. A typical request uses 2 to 4 model calls, and a full production run about 6 to 8. When a rate limit (HTTP 429) is hit, the client waits and retries automatically. To change the model, set `GAME_STUDIO_MODEL` in `.env`.

## Project structure

```
game_studio/
├── __init__.py
├── agent.py        # Agent and coordinator definitions
├── tools.py        # Simulation, analysis and file tools
└── .env.example    # Settings template (copy to .env)
run_studio.py       # Terminal runner
requirements.txt
```

> Never commit your `.env` file: it holds your API key. `.gitignore` already excludes it.
