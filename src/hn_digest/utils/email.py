"""Email utilities for delivering HN digests via Gmail OAuth."""

import base64
import os
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from google.auth.transport.requests import Request
from google.auth.exceptions import RefreshError
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from hn_digest.config import logger

GMAIL_SCOPES = ["https://www.googleapis.com/auth/gmail.send"]


def _authorize_gmail(credentials_file: str) -> Credentials:
    """Authorize Gmail access and return user credentials."""
    flow = InstalledAppFlow.from_client_secrets_file(credentials_file, GMAIL_SCOPES)
    oauth_flow = os.getenv("GMAIL_OAUTH_FLOW", "local").strip().lower()

    if oauth_flow == "manual":
        return flow.run_local_server(
            host="127.0.0.1",
            port=0,
            open_browser=False,
            authorization_prompt_message="Open this URL in your browser:\n{url}",
            success_message="Authentication complete. You can close this tab.",
        )

    try:
        return flow.run_local_server(
            host="127.0.0.1",
            port=0,
            open_browser=True,
            success_message="Authentication complete. You can close this tab.",
        )
    except Exception:
        return flow.run_local_server(
            host="127.0.0.1",
            port=0,
            open_browser=False,
            authorization_prompt_message="Automatic browser open failed. Use this URL:\n{url}",
            success_message="Authentication complete. You can close this tab.",
        )


def _write_token(token_file: str, creds: Credentials) -> None:
    """Persist the Gmail token to disk."""
    with open(token_file, "w", encoding="utf-8") as fh:
        fh.write(creds.to_json())


def _get_credentials(credentials_file: str, token_file: str) -> Credentials:
    """Load or refresh Gmail OAuth credentials."""
    creds: Credentials | None = None
    if os.path.exists(token_file):
        creds = Credentials.from_authorized_user_file(token_file, GMAIL_SCOPES)

    if creds and creds.valid:
        return creds

    if creds and creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
            _write_token(token_file, creds)
            return creds
        except RefreshError:
            logger.warning("Gmail token refresh failed; re-authorizing.")

    creds = _authorize_gmail(credentials_file)
    _write_token(token_file, creds)
    return creds


def send_digest_email(summary: str) -> str:
    """Send the digest as a plain-text email via Gmail OAuth.

    Returns:
        Status string: "sent", "skipped", or error description.
    """
    if os.getenv("GMAIL_OAUTH_ENABLED", "false").lower() != "true":
        return "skipped: GMAIL_OAUTH_ENABLED is not 'true'"

    recipient = os.getenv("SUMMARY_EMAIL_TO", "")
    if not recipient:
        return "skipped: SUMMARY_EMAIL_TO not set"

    credentials_file = os.getenv("GMAIL_CREDENTIALS_FILE", "credentials.json")
    token_file = os.getenv("GMAIL_TOKEN_FILE", "token.json")

    try:
        creds = _get_credentials(credentials_file, token_file)
        service = build("gmail", "v1", credentials=creds)

        day_date = datetime.now().strftime("%A, %d %B %Y")
        subject = f"HN AI Digest – {day_date}"

        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["To"] = recipient
        msg.attach(MIMEText(summary, "plain", "utf-8"))

        raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
        service.users().messages().send(userId="me", body={"raw": raw}).execute()
        logger.info("Email digest sent to %s", recipient)
        return "sent"
    except Exception as exc:
        logger.error("Email send failed: %s", exc)
        return f"failed: {exc}"
