# Morning Briefing Agent

An AI agent that checks Gmail, Google Calendar, and Slack, then synthesizes a
prioritized morning briefing. Built for Pursuit L2 (AI-Native, June 2026 cohort).

## How it works

The agent runs a loop: receive goal → decide on tool → call the tool → see the
result → decide next step → synthesize answer.

- **Framework:** [Strands Agents](https://strandsagents.com) with the LiteLLM provider
- **Model:** free open-source models via [OpenRouter](https://openrouter.ai) (`openrouter/free` auto-router)
- **Tools:** `check_gmail`, `check_calendar`, `check_slack` — plain Python
  functions the model calls on its own

## Files

| File | Purpose |
|---|---|
| `agent.py` | The full agent: 3 tools, OAuth helper, system prompt, run loop |
| `test_model.py` | Milestone 1 — smallest possible "can I reach the model?" test |
| `WHAT_WE_DID_AND_WHY.md` | Plain-English walkthrough of every build step, bug, and lesson |
| `setup.ps1` | Rebuilds the virtual environment (Windows) |
| `requirements.txt` | Dependencies |

## Setup

1. `python -m venv .venv` and activate it, then `pip install -r requirements.txt`
2. Create `.env` with `OPENROUTER_API_KEY` and `SLACK_BOT_TOKEN` (never committed)
3. Put your Google OAuth `credentials.json` in the project root (never committed)
4. `python test_model.py` to verify the model connection
5. `python agent.py` — first run opens a browser for Google login, then prints your briefing

## Example output

```
URGENT
- L2 (N/W) class starts at 10:00 AM today

UPCOMING EVENTS
- L2 (N/W): July 5, 10:00 AM - 4:00 PM

SLACK HIGHLIGHTS
- #l2-ai-native-june-2026: class kickoff, PCRO project is live on GitHub

OTHER EMAILS
Nothing here.

SUGGESTED ACTIONS
1. Prepare for L2 (N/W) class starting at 10:00 AM
...
```
