# What We Did and Why — Your Agent Setup, Explained

This doc explains every step of the setup so you can repeat it yourself
for any future agent project. Read it top to bottom — nothing here is magic.

---

## The Big Picture

Every agent project has the same skeleton:

```
your-project/
├── .venv/           ← a private Python just for this project
├── .env             ← your secret keys (never shared, never committed)
├── .gitignore       ← tells git which files to NEVER save
└── test_model.py    ← smallest possible test: "can I talk to the model?"
```

You always build in this order:

1. Make a clean Python environment
2. Install the libraries
3. Put secrets in `.env`, protect them with `.gitignore`
4. Test the model connection with a tiny script — **before** building anything big
5. Only then build the real agent with tools

Step 4 is the habit that separates people who debug for 10 minutes from
people who debug for 3 hours. Test the smallest piece first.

---

## Step 1: The Virtual Environment (`.venv`)

**Command we ran:**
```
python -m venv .venv
```

**What it is:** a private copy of Python that lives inside your project folder.

**Why you need it:** if you install libraries into your main Python, every
project on your computer shares them. Project A needs version 1 of a library,
Project B needs version 2 — now both are broken. A venv gives each project
its own libraries, so projects never fight with each other.

**How to use it:** before working on the project, "activate" it in your terminal:
```
.venv\Scripts\activate
```
You'll see `(.venv)` appear at the start of your terminal line. That means
`python` and `pip` now point to the project's private copy.

---

## Step 2: Installing the Libraries

**Command we ran:**
```
pip install "strands-agents[litellm]" python-dotenv google-auth google-auth-httplib2 google-auth-oauthlib google-api-python-client slack-sdk
```

What each one does:

| Library | Job |
|---|---|
| `strands-agents` | The agent framework. Runs the loop: send prompt → model picks a tool → run tool → feed result back → repeat until done |
| `[litellm]` | An add-on for strands. LiteLLM is a translator that lets strands talk to many different LLM providers (OpenRouter, OpenAI, etc.) with the same code |
| `python-dotenv` | Reads your `.env` file and loads the keys into your program |
| `google-auth` + the 3 other google packages | Everything needed to log into Google and call the Gmail / Calendar APIs |
| `slack-sdk` | Official library for reading Slack channels |

**The pattern to remember:** framework + translator + one library per service
you want the agent to touch.

---

## Step 3: Secrets — `.env` and `.gitignore`

### `.env`
A plain text file with your keys:
```
OPENROUTER_API_KEY=sk-or-your-key-here
SLACK_BOT_TOKEN=xoxp-your-token-here
```

**Why not just put the key in the Python code?** Because code gets shared —
pushed to GitHub, sent to a classmate, pasted into a chat. If your key is in
the code, it goes with it, and anyone who has it can spend your account.
Keys live in `.env`; code reads them at runtime with:

```python
from dotenv import load_dotenv
load_dotenv()                              # reads .env into the environment
api_key = os.getenv("OPENROUTER_API_KEY")  # pulls one value out
```

### `.gitignore`
A list of files git must never commit:
```
.env            ← your keys
.venv/          ← huge, and rebuildable with pip anyway
token.json      ← your Google login (created later)
credentials.json← your Google app identity (created later)
__pycache__/    ← Python's temp files
*.pyc           ← more temp files
```

**Rule:** create `.gitignore` BEFORE your first commit. If a key ever gets
committed by accident, deleting it later is not enough — git remembers
history. You must revoke the key and make a new one.

---

## Step 4: `test_model.py` — Line by Line

This is the whole file, explained piece by piece.

```python
import os

from dotenv import load_dotenv
from strands import Agent
from strands.models.litellm import LiteLLMModel
```
Imports. `os` reads environment variables, `load_dotenv` fills them from
`.env`, `Agent` is the loop-runner, `LiteLLMModel` is the translator that
connects the agent to OpenRouter.

```python
load_dotenv()

api_key = os.getenv("OPENROUTER_API_KEY")
if not api_key or api_key.startswith("sk-or-your"):
    raise SystemExit("OPENROUTER_API_KEY is not set. ...")
```
Load the `.env` file, grab the key, and **fail early with a clear message**
if the key is missing or still the placeholder. Without this check, you'd
get a confusing error from deep inside a library instead of a plain sentence
telling you what to fix. Always fail early with clear messages — you will
thank yourself.

```python
model = LiteLLMModel(
    client_args={
        "api_key": api_key,
        "base_url": "https://openrouter.ai/api/v1",
    },
    model_id="openrouter/openrouter/free",
    params={"max_tokens": 256},
)
```
This builds the connection to the model. Three parts:

- `client_args` — WHERE to connect (OpenRouter's address) and WHO you are (your key)
- `model_id` — WHICH model. `openrouter/openrouter/free` means: "LiteLLM,
  use the openrouter provider" (first part) and "OpenRouter, use your free
  auto-router" (second part). The free router picks whatever free model has
  capacity right now.
- `params` — settings for each request. `max_tokens: 256` caps the response
  length. Note it goes INSIDE `params={}` — putting it at the top level is
  one of the most common errors in the guide's debugging table.

```python
agent = Agent(model=model, tools=[])
```
Create the agent. `tools=[]` means no tools yet — this test is ONLY checking
"can I reach the model?" One thing at a time.

```python
result = agent("Say hello and tell me what model you are, in one sentence.")
print(result)
```
Calling `agent(...)` like a function sends the prompt, runs the loop (with no
tools, the loop is just one round-trip), and returns the answer. Print it.

---

## Step 5: Milestone 1 Result — The Connection Works

We ran `python test_model.py` and got:

> "Hello, I am Command, an advanced language model."

Two things worth noticing:

- The free router picked **Command** (a Cohere model) this time. Tomorrow it
  might pick Gemma or Llama — `openrouter/free` routes to whatever free model
  has capacity. Your code doesn't change.
- Before the answer, the model printed its **reasoning** ("We need to respond
  with a single sentence that..."). That's the model thinking out loud. Some
  models stream this; it's normal, not a bug.

Also: the first paste of the API key into `.env` accidentally left the old
placeholder text stuck to the end of the real key. Lesson — when a key
"doesn't work," check for copy-paste damage first. It's the #1 cause.

---

## Step 6: `agent.py` — The Real Agent, Explained

This is the full build. Open `agent.py` side by side with this section.
It has five parts, top to bottom:

### Part 1 — Setup (top of file)

Same pattern as `test_model.py`: load `.env`, read the two keys. One new
thing — `GOOGLE_SCOPES`:

```python
GOOGLE_SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/calendar.readonly",
]
```

A **scope** is a permission you ask Google for. `readonly` means the agent
can look but never send, delete, or change anything. Always ask for the
smallest permission that does the job — if this key ever leaked, the damage
is limited to reading.

### Part 2 — `get_google_credentials()` (the OAuth helper)

The logic, in plain English:

```
If token.json exists      → use it (you already logged in before)
If it's expired           → refresh it silently
If there's no token yet   → open a browser, you log in and click Allow,
                            then save token.json for next time
```

Two files, two different jobs:

| File | What it is | Where it comes from |
|---|---|---|
| `credentials.json` | Your APP's identity ("this is the Morning Briefing Agent app") | You download it once from Google Cloud Console |
| `token.json` | YOUR permission ("this Google account said yes") | Created automatically the first time you log in |

Both are secrets. Both are already in `.gitignore`.

### Part 3 — The three tools

Each tool is a plain Python function with `@tool` on top:

```python
@tool
def check_gmail(hours_back: int = 12) -> str:
    """Fetch unread emails from the last `hours_back` hours. ..."""
```

The `@tool` decorator is how strands shows the function to the model. The
model never sees your code — it sees the function **name**, the
**docstring**, and the **parameters**. That's how it decides when to call it
and what arguments to pass. **This means the docstring is not a comment — it
is the tool's instruction manual for the model. Write it clearly.**

What each tool does:

- **`check_gmail(hours_back=12)`** — asks Gmail for unread messages newer
  than X hours (using Gmail's search syntax, `is:unread after:<timestamp>`),
  then fetches sender / subject / date / a 200-character snippet for each.
  We fetch only headers and snippets, not full email bodies — the model
  doesn't need 3 pages of email to write one briefing line.
- **`check_calendar(hours_ahead=24)`** — asks Calendar for events between
  now and now+24h, sorted by start time, with title / times / location /
  attendees.
- **`check_slack(hours_back=12, max_channels=5)`** — lists every channel
  you're a member of, pulls recent messages from each, keeps the 5 most
  recently active channels, up to 5 messages each.

Notice every tool returns a **string**. Tools take simple inputs and return
text the model can read — that's the whole contract.

Also notice each tool handles its own "nothing found" and "not set up yet"
cases with a clear message instead of crashing. If Slack isn't configured,
the tool TELLS the model that, and the model can still write a briefing from
Gmail + Calendar. Broken tools shouldn't kill the whole agent.

### Part 4 — The system prompt

```python
SYSTEM_PROMPT = """You are a Morning Briefing Agent. ..."""
```

The system prompt is the agent's job description. Ours does three things:

1. **Forces all three tools to run, in order** — without this, a lazy model
   might check email only and skip the rest.
2. **Fixes the output format** — five exact sections (URGENT, UPCOMING
   EVENTS, SLACK HIGHLIGHTS, OTHER EMAILS, SUGGESTED ACTIONS), so the
   briefing looks the same every morning.
3. **Forbids inventing data** — "Do not invent data that the tools did not
   return." Models fill gaps with plausible-sounding fiction if you let them.

Rule of thumb: the model decides HOW to say things; the system prompt decides
WHAT it must do and what shape the answer takes.

### Part 5 — `run()`

Same as `test_model.py` with three differences:

- `max_tokens` is **4096** instead of 256 — a briefing built from three data
  sources needs room (the guide's debugging table lists running out of
  tokens as a common error).
- `tools=[check_gmail, check_calendar, check_slack]` — the agent now has hands.
- `system_prompt=SYSTEM_PROMPT` — the job description goes in.

When you call `agent("What did I miss?...")`, the loop from section 1 of the
build guide actually happens: the model reads the goal → decides to call
check_gmail → strands runs your function → feeds the emails back → model
calls check_calendar → ... → after all three, it writes the briefing.

---

## Step 7: Test Each Tool Alone (before the full agent)

The guide's rule: prove each tool works with real data BEFORE running the
whole agent. Run these one at a time in the terminal (venv activated):

```
python -c "from agent import check_gmail; print(check_gmail(hours_back=24))"
python -c "from agent import check_calendar; print(check_calendar(hours_ahead=24))"
python -c "from agent import check_slack; print(check_slack(hours_back=24))"
```

If one fails, you know exactly which tool is broken — instead of guessing
from inside a five-step agent run.

The first Gmail/Calendar test will pop open a browser for the Google login
(the OAuth flow from Part 2). That's expected. After that, `token.json`
exists and it won't ask again.

---

## Step 7 Results — All Credentials Done, All Tools Tested ✅

| Step | Result |
|---|---|
| Google Cloud setup (5.1–5.4) | `credentials.json` in project folder ✅ |
| First Google login (5.5) | Browser OAuth flow worked, `token.json` saved ✅ |
| Slack app + token (6.1) | `xoxp-` user token in `.env` ✅ |
| `check_gmail` test | Worked — "No unread emails" (valid result) ✅ |
| `check_calendar` test | Worked — found the real L2 event ✅ |
| `check_slack` test | Worked — real messages from 2 channels ✅ |

---

## Step 8: The First Full Run — What Broke and What We Learned

We ran `python agent.py`. The agent called all three tools and started
writing the briefing... then crashed. Here's the debugging story, because
THIS is the part of agent-building you'll do the most.

### Bug 1: `UnicodeEncodeError: 'charmap' codec can't encode character`

**What happened:** the model's briefing contained a special space character.
Windows terminals print with an old text encoding (cp1252) that doesn't know
that character, so Python crashed while PRINTING the answer — the agent had
actually finished its job successfully.

**The fix** (top of agent.py): force UTF-8 output:
```python
if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
```

**The lesson:** read the LAST line of a traceback first — it names the real
error — then read upward to find where it happened. A scary 100-line
traceback boiled down to "your terminal can't print this character."

### Bug 2: Slack rate limit

**What happened:** Slack strictly limits how often a personal app can read
channel history. Our standalone tool test used up the quota, so one minute
later the agent's own call got rejected — and the whole tool failed.

**The fix:** catch the `ratelimited` error and return whatever was collected
before hitting the wall, plus a note, instead of dying:
```python
except SlackApiError as e:
    if e.response.get("error") == "ratelimited":
        rate_limited = True
        break
```

**The lesson:** tools should degrade, not die. A briefing from 2 of 3
sources is useful; a crash is not. External APIs WILL rate-limit you —
design for it.

### Bug 3 (the important one): the model invented data

The second run finished cleanly — but look at what it wrote about the
calendar event:

> "L2 (N/W) – 6-hour session, Gen X NRO: 14.42 gp/mn, 23.65 mph; 25
> boilrods, 6 PASS"

The calendar tool returned title, start, end, location, attendees — nothing
else. "14.42 gp/mn" and "25 boilrods" are pure fiction. The model
**hallucinated** details, even though the system prompt says "Do not invent
data that the tools did not return."

**The lessons:**

- A system prompt is a strong suggestion, not a law. Weak models ignore
  instructions more often — and `openrouter/free` routes to whatever free
  model has capacity, some of them weak.
- **Always spot-check agent output against the raw tool output**, especially
  with free/small models. Because you tested the tools alone in step 7, you
  KNEW what the real calendar data looked like — so the fake numbers jumped
  out instantly. That's the payoff of testing tools in isolation.
- If hallucination keeps happening, the options are: a stronger model, a
  stricter system prompt ("copy event details EXACTLY as returned"), or
  code that inserts the facts into the briefing directly.

### Noise you can ignore

The runs also printed `reasoningContent is not supported...` warnings and
`Failed to detach context` tracebacks from OpenTelemetry. Neither stopped
the agent. A real debugging skill: telling FATAL (the run stopped) from
NOISE (ugly but harmless). Git's `LF will be replaced by CRLF` warnings are
the same — noise.

---

## The Recipe for YOUR Next Agent

When you build your own agent from scratch, this is the checklist:

1. `mkdir my-agent && cd my-agent` — new folder
2. `python -m venv .venv` then activate it
3. `pip install` the framework + one library per service
4. Create `.gitignore` FIRST, then `.env` with your keys
5. Write a tiny `test_model.py` — no tools — and run it until it works
6. Write your tools as plain Python functions (each one does ONE thing:
   fetch emails, fetch events, etc.)
7. Test each tool alone, with real data, before wiring them together
8. Build the full agent: model + tools + a system prompt that tells the
   model when to use which tool
9. Run it. When it breaks (it will), paste the FULL error into your AI tool

The order matters. Every step proves one small thing works before you stack
the next thing on top. When something breaks, you always know the problem is
in the newest layer — because you already proved everything under it.

---

## Words You'll Keep Seeing

| Word | Meaning |
|---|---|
| **Agent** | A model in a loop with tools: it decides, acts, sees results, decides again |
| **Tool** | A Python function the model is allowed to call (its "hands") |
| **System prompt** | Standing instructions that shape how the model behaves for every request |
| **Token** | A chunk of text (~¾ of a word). Models read and write in tokens; `max_tokens` limits the answer length |
| **API key** | A password for a service. Treat it exactly like a password |
| **OAuth** | The "log in with Google and click Allow" flow — how an app gets permission to read your data without knowing your password |
| **Environment variable** | A named value that lives outside your code (loaded from `.env`) |
