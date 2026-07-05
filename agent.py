"""Morning Briefing Agent.

Checks Gmail, Google Calendar, and Slack, then synthesizes a prioritized
morning briefing. See WHAT_WE_DID_AND_WHY.md for a plain-English walkthrough.
"""

import os
import sys
from datetime import datetime, timedelta, timezone

# Windows terminals default to a legacy encoding (cp1252) that crashes on
# special characters the model may emit. Force UTF-8 output.
if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

from dotenv import load_dotenv
from strands import Agent, tool
from strands.models.litellm import LiteLLMModel

load_dotenv()

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
SLACK_BOT_TOKEN = os.getenv("SLACK_BOT_TOKEN")

GOOGLE_SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/calendar.readonly",
]


def get_google_credentials():
    """Handle the Google OAuth flow.

    Reads token.json if it exists; otherwise opens a browser so you can log
    in, then saves the token to token.json so you only log in once.
    """
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow

    creds = None
    if os.path.exists("token.json"):
        creds = Credentials.from_authorized_user_file("token.json", GOOGLE_SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists("credentials.json"):
                raise FileNotFoundError(
                    "credentials.json not found. Download it from Google Cloud "
                    "Console (APIs & Services -> Credentials) and put it in the "
                    "project folder. See section 5 of the build guide."
                )
            flow = InstalledAppFlow.from_client_secrets_file(
                "credentials.json", GOOGLE_SCOPES
            )
            creds = flow.run_local_server(port=0)
        with open("token.json", "w") as f:
            f.write(creds.to_json())

    return creds


@tool
def check_gmail(hours_back: int = 12) -> str:
    """Fetch unread emails from the last `hours_back` hours.

    Returns sender, subject, date, and a short snippet for each email.
    """
    from googleapiclient.discovery import build

    creds = get_google_credentials()
    service = build("gmail", "v1", credentials=creds)

    after = int((datetime.now(timezone.utc) - timedelta(hours=hours_back)).timestamp())
    query = f"is:unread after:{after}"

    result = (
        service.users()
        .messages()
        .list(userId="me", q=query, maxResults=25)
        .execute()
    )
    messages = result.get("messages", [])
    if not messages:
        return f"No unread emails in the last {hours_back} hours."

    lines = []
    for msg in messages:
        detail = (
            service.users()
            .messages()
            .get(
                userId="me",
                id=msg["id"],
                format="metadata",
                metadataHeaders=["From", "Subject", "Date"],
            )
            .execute()
        )
        headers = {
            h["name"]: h["value"]
            for h in detail.get("payload", {}).get("headers", [])
        }
        snippet = detail.get("snippet", "")[:200]
        lines.append(
            f"From: {headers.get('From', 'unknown')}\n"
            f"Subject: {headers.get('Subject', '(no subject)')}\n"
            f"Date: {headers.get('Date', 'unknown')}\n"
            f"Snippet: {snippet}\n"
        )

    return f"{len(lines)} unread email(s):\n\n" + "\n".join(lines)


@tool
def check_calendar(hours_ahead: int = 24) -> str:
    """Fetch upcoming calendar events for the next `hours_ahead` hours.

    Returns title, start, end, location, and attendees for each event.
    """
    from googleapiclient.discovery import build

    creds = get_google_credentials()
    service = build("calendar", "v3", credentials=creds)

    now = datetime.now(timezone.utc)
    time_min = now.isoformat()
    time_max = (now + timedelta(hours=hours_ahead)).isoformat()

    result = (
        service.events()
        .list(
            calendarId="primary",
            timeMin=time_min,
            timeMax=time_max,
            singleEvents=True,
            orderBy="startTime",
            maxResults=25,
        )
        .execute()
    )
    events = result.get("items", [])
    if not events:
        return f"No events in the next {hours_ahead} hours."

    lines = []
    for event in events:
        start = event["start"].get("dateTime", event["start"].get("date", "?"))
        end = event["end"].get("dateTime", event["end"].get("date", "?"))
        attendees = ", ".join(
            a.get("email", "?") for a in event.get("attendees", [])
        ) or "none listed"
        lines.append(
            f"Title: {event.get('summary', '(no title)')}\n"
            f"Start: {start}\n"
            f"End: {end}\n"
            f"Location: {event.get('location', 'none')}\n"
            f"Attendees: {attendees}\n"
        )

    return f"{len(lines)} upcoming event(s):\n\n" + "\n".join(lines)


@tool
def check_slack(hours_back: int = 12, max_channels: int = 5) -> str:
    """Fetch recent messages from the most recently active Slack channels.

    Looks at channels you are a member of, keeps the `max_channels` most
    recently active ones, and returns up to 5 messages per channel.
    """
    from slack_sdk import WebClient
    from slack_sdk.errors import SlackApiError

    if not SLACK_BOT_TOKEN or SLACK_BOT_TOKEN.startswith("xoxp-your"):
        return (
            "Slack is not configured yet. Add a real SLACK_BOT_TOKEN to the "
            ".env file (see section 6 of the build guide)."
        )

    client = WebClient(token=SLACK_BOT_TOKEN)
    oldest = (datetime.now(timezone.utc) - timedelta(hours=hours_back)).timestamp()

    channels = []
    cursor = None
    while True:
        response = client.conversations_list(
            types="public_channel,private_channel",
            exclude_archived=True,
            limit=200,
            cursor=cursor,
        )
        channels.extend(c for c in response["channels"] if c.get("is_member"))
        cursor = response.get("response_metadata", {}).get("next_cursor")
        if not cursor:
            break

    if not channels:
        return "You are not a member of any Slack channels."

    # Pull recent history per channel, keep only channels with fresh messages.
    # Slack rate-limits history reads heavily; if we get cut off, return what
    # we collected so far instead of failing the whole tool.
    active = []
    rate_limited = False
    for channel in channels:
        try:
            history = client.conversations_history(
                channel=channel["id"], oldest=str(oldest), limit=5
            )
        except SlackApiError as e:
            if e.response.get("error") == "ratelimited":
                rate_limited = True
                break
            raise
        messages = history.get("messages", [])
        if messages:
            active.append((channel["name"], messages))

    if not active:
        if rate_limited:
            return (
                "Slack rate limit hit before any messages could be fetched. "
                "Try again in a minute."
            )
        return f"No Slack messages in the last {hours_back} hours."

    # Most recently active channels first, capped at max_channels.
    active.sort(key=lambda item: float(item[1][0]["ts"]), reverse=True)
    active = active[:max_channels]

    lines = []
    for name, messages in active:
        lines.append(f"#{name}:")
        for msg in messages:
            user = msg.get("user", msg.get("bot_id", "unknown"))
            text = (msg.get("text") or "")[:200]
            lines.append(f"  [{user}] {text}")
        lines.append("")

    if rate_limited:
        lines.append("(Note: Slack rate limit hit — some channels were skipped.)")

    return "\n".join(lines)


SYSTEM_PROMPT = """You are a Morning Briefing Agent. When asked for a briefing:

1. ALWAYS call all three tools, in this order: check_gmail, check_calendar,
   check_slack. Call every one of them even if an earlier tool returned
   nothing or an error.
2. Then synthesize everything into a briefing with EXACTLY these sections:

URGENT
Anything time-sensitive or important: urgent emails, meetings starting soon.

UPCOMING EVENTS
Calendar events, in chronological order, with times.

SLACK HIGHLIGHTS
Notable Slack activity, grouped by channel.

OTHER EMAILS
Remaining non-urgent emails, one line each.

SUGGESTED ACTIONS
3-5 concrete next steps, most important first.

Be concise. If a section has nothing, say "Nothing here." Do not invent data
that the tools did not return."""


def run():
    model = LiteLLMModel(
        client_args={
            "api_key": OPENROUTER_API_KEY,
            "base_url": "https://openrouter.ai/api/v1",
        },
        model_id="openrouter/openrouter/free",
        params={"max_tokens": 4096},
    )

    agent = Agent(
        model=model,
        tools=[check_gmail, check_calendar, check_slack],
        system_prompt=SYSTEM_PROMPT,
    )

    result = agent("What did I miss? Give me my morning briefing.")
    print(result)


if __name__ == "__main__":
    run()
