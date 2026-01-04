"""
Calendar tools - Google Calendar integration.
"""

import datetime
from functools import wraps
from dateutil import parser as date_parser

from config import USER_TIMEZONE
from utils.logger import tools_logger as logger
from core.decorators import tool

# Constants
SHORT_EVENT_ID_LENGTH = 8  # We display first 8 chars to users


def require_calendar(func):
    """Decorator to check calendar configuration before executing tool."""
    @wraps(func)
    def wrapper(*args, **kwargs):
        from services.google_calendar import is_calendar_configured
        if not is_calendar_configured():
            return "Error: Google Calendar not configured. Please add credentials.json to the backend folder."
        return func(*args, **kwargs)
    return wrapper


def _get_calendar_service():
    """Get the calendar service (lazy import to avoid circular dependencies)."""
    from services.google_calendar import get_calendar_service
    return get_calendar_service()


def _format_event_datetime(start_str: str) -> str:
    """Format an event datetime string for display."""
    try:
        dt = date_parser.parse(start_str)
        return dt.strftime('%a, %b %d at %I:%M %p')
    except (ValueError, TypeError):
        return start_str


def _resolve_event_id(service, short_id: str) -> tuple[str | None, str | None]:
    """Resolve a short event ID to full ID and title."""
    now = datetime.datetime.utcnow()
    time_min = (now - datetime.timedelta(days=30)).isoformat() + 'Z'
    time_max = (now + datetime.timedelta(days=365)).isoformat() + 'Z'
    
    events_result = service.events().list(
        calendarId='primary',
        timeMin=time_min,
        timeMax=time_max,
        maxResults=100,
        singleEvents=True
    ).execute()
    
    for event in events_result.get('items', []):
        if event['id'].startswith(short_id):
            return event['id'], event.get('summary', 'Event')
    
    return None, None


def _format_events_list(events: list, header: str) -> str:
    """Format a list of events for display."""
    if not events:
        return "No events found."
    
    result = f"{header}\n\n"
    for event in events:
        start = event['start'].get('dateTime', event['start'].get('date'))
        formatted = _format_event_datetime(start)
        summary = event.get('summary', 'No title')
        event_id = event.get('id', '')[:SHORT_EVENT_ID_LENGTH]
        result += f"• {formatted}: {summary} (ID: {event_id})\n"
    
    return result


@tool(name="create_calendar_event")
@require_calendar
def create_calendar_event(
    title: str, 
    start_datetime: str, 
    duration_minutes: int = 60,
    description: str = ""
) -> str:
    """
    Create a new event on the user's Google Calendar.
    - title: Event title (e.g., 'Team meeting', 'Doctor appointment')
    - start_datetime: Natural language datetime ('tomorrow at 2pm', '2024-12-25 10:00')
    - duration_minutes: Event length in minutes (default 60)
    - description: Optional event description
    Returns confirmation with event details.
    """
    try:
        start = date_parser.parse(start_datetime, fuzzy=True)
        end = start + datetime.timedelta(minutes=duration_minutes)
        
        event = {
            'summary': title,
            'description': description,
            'start': {'dateTime': start.isoformat(), 'timeZone': USER_TIMEZONE},
            'end': {'dateTime': end.isoformat(), 'timeZone': USER_TIMEZONE},
        }
        
        service = _get_calendar_service()
        service.events().insert(calendarId='primary', body=event).execute()
        
        formatted_time = start.strftime('%A, %B %d at %I:%M %p')
        return f"✓ Event created: '{title}' on {formatted_time} (Duration: {duration_minutes} min)"
        
    except ValueError as e:
        logger.warning(f"Date parsing failed: {e}")
        return f"Error: Could not understand the datetime '{start_datetime}'. Try formats like 'tomorrow at 3pm' or '2024-12-25 14:00'"
    except Exception as e:
        logger.error(f"Error creating calendar event: {e}")
        return f"Error creating event: {e}"


@tool(name="get_calendar_events")
@require_calendar
def get_calendar_events(max_results: int = 10) -> str:
    """
    Get upcoming events from the user's Google Calendar.
    - max_results: Maximum number of events to return (default 10)
    Returns a formatted list of upcoming events.
    """
    try:
        service = _get_calendar_service()
        now = datetime.datetime.utcnow().isoformat() + 'Z'
        
        events_result = service.events().list(
            calendarId='primary',
            timeMin=now,
            maxResults=max_results,
            singleEvents=True,
            orderBy='startTime'
        ).execute()
        
        events = events_result.get('items', [])
        
        if not events:
            return "No upcoming events found on your calendar."
        
        return _format_events_list(events, f"📅 Upcoming events ({len(events)}):")
        
    except Exception as e:
        logger.error(f"Error fetching calendar events: {e}")
        return f"Error fetching events: {e}"


@tool(name="search_calendar_events")
@require_calendar
def search_calendar_events(query: str, max_results: int = 10) -> str:
    """
    Search for events on the user's Google Calendar by title/keyword.
    - query: Search term to find in event titles (e.g., 'meeting', 'doctor')
    - max_results: Maximum number of events to return (default 10)
    Returns matching events.
    """
    try:
        service = _get_calendar_service()
        
        now = datetime.datetime.utcnow()
        time_min = (now - datetime.timedelta(days=30)).isoformat() + 'Z'
        time_max = (now + datetime.timedelta(days=365)).isoformat() + 'Z'
        
        events_result = service.events().list(
            calendarId='primary',
            timeMin=time_min,
            timeMax=time_max,
            maxResults=50,
            singleEvents=True,
            orderBy='startTime',
            q=query
        ).execute()
        
        events = events_result.get('items', [])[:max_results]
        
        if not events:
            return f"No events found matching '{query}'."
        
        return _format_events_list(events, f"🔍 Events matching '{query}' ({len(events)}):")
        
    except Exception as e:
        logger.error(f"Error searching calendar events: {e}")
        return f"Error searching events: {e}"


@tool(name="update_calendar_event")
@require_calendar
def update_calendar_event(
    event_id: str,
    new_title: str = None,
    new_datetime: str = None,
    new_duration_minutes: int = None,
    new_description: str = None
) -> str:
    """
    Update an existing calendar event.
    - event_id: The event ID (get this from get_calendar_events or search_calendar_events)
    - new_title: New event title (optional)
    - new_datetime: New start time in natural language (optional)
    - new_duration_minutes: New duration in minutes (optional)
    - new_description: New description (optional)
    Returns confirmation of the update.
    """
    try:
        service = _get_calendar_service()
        
        # Handle short IDs
        if len(event_id) <= SHORT_EVENT_ID_LENGTH:
            full_id, _ = _resolve_event_id(service, event_id)
            if not full_id:
                return f"Could not find event with ID starting with '{event_id}'."
            event_id = full_id
        
        event = service.events().get(calendarId='primary', eventId=event_id).execute()
        
        if new_title:
            event['summary'] = new_title
        
        if new_datetime:
            start = date_parser.parse(new_datetime, fuzzy=True)
            duration = new_duration_minutes or 60
            end = start + datetime.timedelta(minutes=duration)
            event['start'] = {'dateTime': start.isoformat(), 'timeZone': USER_TIMEZONE}
            event['end'] = {'dateTime': end.isoformat(), 'timeZone': USER_TIMEZONE}
        elif new_duration_minutes:
            start_str = event['start'].get('dateTime', event['start'].get('date'))
            start = date_parser.parse(start_str)
            end = start + datetime.timedelta(minutes=new_duration_minutes)
            event['end'] = {'dateTime': end.isoformat(), 'timeZone': USER_TIMEZONE}
        
        if new_description is not None:
            event['description'] = new_description
        
        updated_event = service.events().update(
            calendarId='primary', 
            eventId=event_id, 
            body=event
        ).execute()
        
        return f"✓ Event updated: '{updated_event.get('summary', 'Event')}'"
        
    except Exception as e:
        logger.error(f"Error updating calendar event: {e}")
        return f"Error updating event: {e}"


@tool(name="delete_calendar_event")
@require_calendar
def delete_calendar_event(event_id: str) -> str:
    """
    Delete an event from the user's Google Calendar.
    - event_id: The event ID (get this from get_calendar_events or search_calendar_events)
    Returns confirmation of deletion.
    """
    try:
        service = _get_calendar_service()
        event_title = 'Event'
        
        # Handle short IDs
        if len(event_id) <= SHORT_EVENT_ID_LENGTH:
            full_id, title = _resolve_event_id(service, event_id)
            if not full_id:
                return f"Could not find event with ID starting with '{event_id}'."
            event_id = full_id
            event_title = title or 'Event'
        else:
            try:
                event = service.events().get(calendarId='primary', eventId=event_id).execute()
                event_title = event.get('summary', 'Event')
            except HttpError:
                pass  # Use default title
        
        service.events().delete(calendarId='primary', eventId=event_id).execute()
        
        return f"✓ Event '{event_title}' has been deleted from your calendar."
        
    except Exception as e:
        logger.error(f"Error deleting calendar event: {e}")
        return f"Error deleting event: {e}"


# Import HttpError for the delete function
try:
    from googleapiclient.errors import HttpError
except ImportError:
    HttpError = Exception
