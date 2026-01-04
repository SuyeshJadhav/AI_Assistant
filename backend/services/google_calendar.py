"""
Google Calendar Service Module.
Handles OAuth2 authentication and provides the Calendar API client.
"""

from functools import lru_cache
from pathlib import Path
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from config import GOOGLE_CREDENTIALS_FILE, GOOGLE_TOKEN_FILE
from utils.logger import get_logger

logger = get_logger(__name__)

# Get the backend directory (where credentials.json should be)
BACKEND_DIR = Path(__file__).parent.parent

# Configuration
SCOPES = ['https://www.googleapis.com/auth/calendar']
CREDENTIALS_FILE = BACKEND_DIR / GOOGLE_CREDENTIALS_FILE
TOKEN_FILE = BACKEND_DIR / GOOGLE_TOKEN_FILE


def _create_calendar_service():
    """
    Authenticate and return a Google Calendar API service instance.
    
    On first run, opens a browser for OAuth2 consent.
    Subsequent runs use the saved token.json.
    
    Returns:
        googleapiclient.discovery.Resource: Authenticated Calendar API service
        
    Raises:
        FileNotFoundError: If credentials.json is not found
        Exception: If authentication fails
    """
    creds = None
    
    # Check if we have saved credentials
    if TOKEN_FILE.exists():
        try:
            creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)
            logger.info("Loaded existing credentials from token.json")
        except (ValueError, KeyError) as e:
            logger.warning(f"Could not load token.json: {e}")
            creds = None
    
    # If no valid credentials, authenticate
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            try:
                logger.info("Refreshing expired credentials...")
                creds.refresh(Request())
            except Exception as e:
                logger.warning(f"Could not refresh token: {e}. Re-authenticating...")
                creds = None
        
        if not creds:
            if not CREDENTIALS_FILE.exists():
                raise FileNotFoundError(
                    f"credentials.json not found at {CREDENTIALS_FILE}. "
                    "Please download OAuth credentials from Google Cloud Console."
                )
            
            logger.info("Starting OAuth2 authentication flow...")
            flow = InstalledAppFlow.from_client_secrets_file(
                str(CREDENTIALS_FILE), SCOPES
            )
            creds = flow.run_local_server(port=0)
            logger.info("OAuth2 authentication successful!")
        
        # Save the credentials for future runs
        with open(TOKEN_FILE, 'w') as token:
            token.write(creds.to_json())
            logger.info(f"Saved credentials to {TOKEN_FILE}")
    
    # Build and return the Calendar service
    try:
        service = build('calendar', 'v3', credentials=creds)
        logger.info("Google Calendar service initialized successfully")
        return service
    except HttpError as error:
        logger.error(f"Failed to build Calendar service: {error}")
        raise


@lru_cache(maxsize=1)
def get_calendar_service():
    """
    Get a cached Calendar service instance (thread-safe via lru_cache).
    Creates a new one if none exists or if auth is needed.
    """
    return _create_calendar_service()


def clear_calendar_cache():
    """Clear the cached calendar service (useful for re-authentication)."""
    get_calendar_service.cache_clear()


def is_calendar_configured() -> bool:
    """Check if Google Calendar credentials are configured."""
    return CREDENTIALS_FILE.exists()


# Backwards compatibility alias
get_cached_calendar_service = get_calendar_service
