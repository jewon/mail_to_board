import os
from dotenv import load_dotenv

load_dotenv()

# IMAP
IMAP_SERVER = os.environ["IMAP_SERVER"]
IMAP_PORT = int(os.environ.get("IMAP_PORT", "993"))
IMAP_USER = os.environ["IMAP_USER"]
IMAP_AUTH_METHOD = os.environ.get("IMAP_AUTH_METHOD", "basic")  # basic | oauth2
IMAP_PASSWORD = os.environ.get("IMAP_PASSWORD", "")

# OAuth2
IMAP_OAUTH2_CLIENT_ID = os.environ.get("IMAP_OAUTH2_CLIENT_ID", "")
IMAP_OAUTH2_CLIENT_SECRET = os.environ.get("IMAP_OAUTH2_CLIENT_SECRET", "")
IMAP_OAUTH2_TENANT_ID = os.environ.get("IMAP_OAUTH2_TENANT_ID", "common")
IMAP_OAUTH2_TOKEN_FILE = os.environ.get("IMAP_OAUTH2_TOKEN_FILE", "oauth2_token.json")

# Anthropic
ANTHROPIC_API_KEY = os.environ["ANTHROPIC_API_KEY"]

# Notion
NOTION_API_KEY = os.environ["NOTION_API_KEY"]
NOTION_DATABASE_ID = os.environ.get("NOTION_DATABASE_ID", "")

# Schedule
SCHEDULE_INTERVAL_MINUTES = int(os.environ.get("SCHEDULE_INTERVAL_MINUTES", "30"))
