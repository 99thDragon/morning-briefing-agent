

| Build Guide Morning Briefing Agent Build a working AI agent using an AI coding tool of choice |
| :---- |

| What you will build An AI agent that checks your Gmail, Google Calendar, and Slack, then synthesizes a prioritized morning briefing. | How you will build it Using an IDE or CLI of your choice |
| :---- | :---- |

# **1\. What an Agent Actually Is**

An agent receives a goal and executes a loop:

| 1\. Receive goal | 2\. Decide on tool | 3\. Call the tool | 4\. See the result | 5\. Decide next step | 6\. Synthesize answer |
| :---: | :---: | :---: | :---: | :---: | :---: |

The model is the brain. The tools are the hands. You define what the tools do. The model decides when and how to use them.

| 💡  Key insight The agentic behavior is identical whether data is live or mock. What matters is the loop — the model reasoning across multiple tool calls to accomplish a goal. |
| :---- |

# **2\. The Stack**

Five components, each with one job:

| Component | What it is | Its job |
| :---- | :---- | :---- |
| **Strands** | Agent framework | Manages the loop — feeds tool results back to the model and decides when to stop |
| **LiteLLM** | Middleware | Translates between Strands and OpenRouter’s API format |
| **OpenRouter** | LLM gateway | Routes requests to free open-source models. |
| **openrouter/free** | Model router | Automatically selects a free model that supports tool calling |
| **Tools** | Python functions | check\_gmail, check\_calendar, check\_slack — the agent’s hands |

# **3\. Project Setup**

Start here. This is the one section where you will run commands yourself in the terminal — setting up the folder, virtual environment, and dependencies. After this, your AI tool handles the rest.

## **3.1  Create the project folder**

Open your terminal and run:

| mkdir morning-briefing-agent cd morning-briefing-agent python \-m venv .venv \# Mac / Linux source .venv/bin/activate \# Windows .venv\\Scripts\\activate |
| :---- |

## **3.2  Install dependencies**

| pip install 'strands-agents\[litellm\]' python-dotenv \\     google-auth google-auth-httplib2 google-auth-oauthlib \\     google-api-python-client slack-sdk |
| :---- |

## **3.3  Create your .env and .gitignore**

Create a file called .env in the project root. This is where all your API keys live. Never commit this file.

| OPENROUTER\_API\_KEY=sk-or-your-key-here SLACK\_BOT\_TOKEN=xoxp-your-token-here |
| :---- |

Create a file called .gitignore:

| .env .venv/ token.json credentials.json \_\_pycache\_\_/ \*.pyc |
| :---- |

| ⚠️  Never commit credentials The .env, token.json, and credentials.json files contain live secrets. Always add them to .gitignore before initializing a git repo. If you accidentally commit them, revoke and regenerate the keys immediately. |
| :---- |

# **4\. OpenRouter API Key**

OpenRouter gives you access to free open-source LLMs through one API key. No credit card required.

1. Go to https://openrouter.ai and sign up

2. Click “Get API key” on the Homepage

3. Click Create and name it morning-briefing-agent

4. Copy the key — it starts with sk-or-

5. Paste it into your .env file as OPENROUTER\_API\_KEY

## **4.1  Verify the connection before building anything else**

Ask your AI tool to create a test file. Give it this prompt:

| Create a file called test\_model.py that: \- Loads OPENROUTER\_API\_KEY from a .env file \- Uses strands-agents with the LiteLLM provider \- Points to https://openrouter.ai/api/v1 as the base URL \- Uses model\_id openrouter/openrouter/free \- Sets max\_tokens to 256 inside params={} \- Creates an Agent with no tools \- Asks it to say hello and tell you what model it is in one sentence \- Prints the result |
| :---- |

Then run it:

| python test\_model.py |
| :---- |

| ✅  Expected output A one-sentence greeting from the model. It may say it is Gemma, Llama, or another model — openrouter/free auto-routes to whatever has capacity. That is fine. |
| :---- |

# **5\. Google Credentials**

You need two things from Google: a credentials.json file (downloaded from Google Cloud) and a token.json file (auto-generated the first time you run the agent). This takes about 10 minutes to set up and only needs to be done once.

## **5.1  Create a Google Cloud project**

1. Go to https://console.cloud.google.com  
2. Click Select a project at the top left next to the Google Cloud logo → New Project  
3. Name the project morning-briefing-agent and click Create  
4. Make sure the project is selected in the top dropdown in the top left before continuing

## **5.2  Enable the APIs**

1. Go to APIs & Services → Library in the left panel  
2. Search Gmail API → click it → click Enable  
3. Go back to Library, search Google Calendar API → click Enable

## **5.3  Configure the OAuth consent screen**

1. Go to APIs & Services → OAuth consent screen  
2. Choose External → Create  
3. Fill in App name (Morning Briefing Agent), user support email, developer contact email  
4. Click Save and Continue through all remaining screens without changing anything  
5. On the last screen click Back to Dashboard

## **5.4  Create the credential file**

1. Go to APIs & Services → Credentials  
2. Click \+ Create Credentials → OAuth client ID  
3. Application type: Desktop app  
4. Name it morning-briefing-agent and click Create  
5. A popup appears — click Download JSON  
6. Rename the downloaded file to credentials.json  
7. Move it into your morning-briefing-agent project folder 


## **5.5  First run — browser login**

The first time the agent runs, a browser window opens automatically. You will:

* Log in with the Google account you want to check

* See a warning: “Google hasn’t verified this app” — this is normal for personal apps. Click Continue.

* Allow access to Gmail and Calendar

* See “The authentication flow has completed” in the browser — close it

A token.json file is saved automatically. You will not be asked to log in again unless the token expires.

| 💰  This is free Google Cloud charges for server compute and data storage — not for read-only API access to your own Gmail and Calendar. |
| :---- |

# **6\. Slack Token**

This agent uses a user token rather than a bot token. A user token authenticates as you personally — it reads any channel you are already a member of, with no bot to invite and no join notifications visible to others.

## **6.1  Create the app and get your token**

1. Go to https://api.slack.com/apps  
2. Click Create New App → From scratch  
3. Name it Morning Briefing Agent, select your workspace, click Create App  
4. In the left menu click OAuth & Permissions  
5. Scroll to Scopes. Find User Token Scopes (not Bot Token Scopes)  
6. Add these four scopes: channels:read, channels:history, groups:read, groups:history  
7. Scroll back up and click Install to Workspace → Allow  
8. Copy the User OAuth Token — it starts with xoxp-  
9. Add it to your .env file as SLACK\_BOT\_TOKEN

| 🔒  Security note User tokens carry your full identity. This is appropriate for a personal tool on your own laptop. Do not use a user token in a shared or production environment. |
| :---- |

# **7\. Building the Agent**

Now you build. Everything from here is done by prompting your AI coding tool. Your job is to give clear prompts, read what comes back, and make decisions when the AI asks for them.

Open your AI tool (Claude, Cursor, Claude Code, etc.) in your project folder and work through these prompts in order.

## **7.1  Generate the main agent file**

Give your AI tool this prompt:

| Create a Python file called agent.py for a Morning Briefing Agent. It should: \- Use strands-agents with the LiteLLM provider pointed at OpenRouter \- Use model\_id openrouter/openrouter/free with max\_tokens 4096 inside params={} \- Load OPENROUTER\_API\_KEY and SLACK\_BOT\_TOKEN from a .env file \- Have three tools decorated with @tool:     1\. check\_gmail(hours\_back=12): fetches unread emails using the Gmail API,        returns sender, subject, date, and a 200-char snippet per email     2\. check\_calendar(hours\_ahead=24): fetches upcoming events using the        Google Calendar API, returns title, start, end, location, attendees     3\. check\_slack(hours\_back=12, max\_channels=5): fetches recent messages        from the top 5 most recently active channels using the Slack SDK,        returns channel name and up to 5 messages per channel \- Include a get\_google\_credentials() helper that handles OAuth flow,   reads from token.json if it exists, and saves to token.json after auth.   Scopes needed: gmail.readonly and calendar.readonly \- Have a system prompt that tells the agent to always call all three tools   in order, then synthesize a briefing with these exact sections:   URGENT, UPCOMING EVENTS, SLACK HIGHLIGHTS, OTHER EMAILS, SUGGESTED ACTIONS \- Have a run() function that creates the agent and calls it with:   'What did I miss? Give me my morning briefing.' \- Run the agent when the file is executed directly |
| :---- |

## **7.2  Read the generated file before running it**

Before you run agent.py, read through what your AI tool generated. You should be able to answer:

* Where does the agent get its API key?

* What are the three tools and what does each one do?

* Where in the code does the agent loop happen?

* What does the system prompt tell the model to do?

If you cannot answer these questions, ask your AI tool to explain the code section by section before moving on.

## **7.3  Test each tool before running the full agent**

Ask your AI tool to help you test Gmail and Calendar in isolation:

| Write me a one-liner I can run in the terminal to test just the check\_gmail tool from agent.py, passing hours\_back=24. Do the same for check\_calendar with hours\_ahead=24. And one for check\_slack with hours\_back=24. |
| :---- |

Run each one and confirm you see real data before running the full agent. This makes debugging much easier — if something is broken, you will know exactly which tool is the problem.

## **7.4  Run the full agent**

| python agent.py |
| :---- |

The agent will call all three tools, then synthesize a briefing from your real data. The model’s internal reasoning may print to the terminal before the final output. That is normal — it is the model thinking out loud.

# **8\. Debugging With Your AI Tool**

Errors are expected. The most important skill is knowing how to describe an error to your AI tool so it can fix it.

## **8.1  How to give a good error prompt**

When something breaks, give your AI tool:

* The full error message — paste the entire traceback, not just the last line

* What you were doing when it happened

* What you expected to happen

| I ran python agent.py and got this error. Please fix it: \[paste the full error traceback here\] I expected it to print a morning briefing. |
| :---- |

## **8.2  Common errors and what they mean**

| Error | Cause | Fix |
| :---- | :---- | :---- |
| **No endpoints found that support tool use** | The model does not support tool calling | Change model\_id to openrouter/openrouter/free |
| **429 Too Many Requests** | Free tier rate limit hit | Wait 1 minute and retry. Or switch to openrouter/free. |
| **Invalid configuration parameters: \['max\_tokens'\]** | max\_tokens must go inside params={}, not top-level | Ask your AI tool to move max\_tokens into params={"max\_tokens": 4096} |
| **MaxTokensReachedException** | 2048 tokens not enough for all three data sources | Ask your AI tool to set max\_tokens to 4096 inside params |
| **Got unexpected keyword argument messageId** | Google API uses id=, not messageId= | Ask your AI tool to fix the parameter name in the messages().get() call |
| **Missing credentials.json** | File not in project folder | Download from Google Cloud Console and rename to credentials.json |
| **Slack: no channels found** | Bot Token Scopes used instead of User Token Scopes | Re-add scopes under User Token Scopes and reinstall the app |

# **9\. Where to Take It Next**

The agent works. Here are prompts you can give your AI tool to extend it:

## **Improve urgency detection**

| Update the system prompt in agent.py to treat emails from these senders as always urgent: \[list your important contacts\]. Also treat any email with 'action required', 'urgent', or 'deadline' in the subject line as urgent regardless of sender. |
| :---- |

## **Filter noise before it reaches the model**

| Update the check\_gmail function to filter out emails where the sender domain is in this list: \[list marketing domains you want to skip\]. Filter them before returning the results, so they never reach the model. |
| :---- |

| 🚀  You shipped a working agent Gmail, Calendar, and Slack all wired up, a real agentic loop, real credentials, real output. Every extension from here is just a new tool and a prompt update. |
| :---- |

