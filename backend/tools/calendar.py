"""
Calendar tools - Google Calendar integration.
"""

import datetime
from dateutil import parser as date_parser

from utils.logger import tools_logger as logger
from core.decorators import tool


@tool(name="create_calendar_event")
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
        from services.google_calendar import get_cached_calendar_service, is_calendar_configured
        
        if not is_calendar_configured():
            return "Error: Google Calendar not configured. Please add credentials.json to the backend folder."
        
        start = date_parser.parse(start_datetime, fuzzy=True)
        end = start + datetime.timedelta(minutes=duration_minutes)
        
        event = {
            'summary': title,
            'description': description,
            'start': {
                'dateTime': start.isoformat(),
                'timeZone': 'America/New_York',
            },
            'end': {
                'dateTime': end.isoformat(),
                'timeZone': 'America/New_York',
            },
        }
        
        service = get_cached_calendar_service()
        service.events().insert(calendarId='primary', body=event).execute()
        
        formatted_time = start.strftime('%A, %B %d at %I:%M %p')
        return f"✓ Event created: '{title}' on {formatted_time} (Duration: {duration_minutes} min)"
        
    except ValueError:
        return f"Error: Could not understand the datetime '{start_datetime}'. Try formats like 'tomorrow at 3pm' or '2024-12-25 14:00'"
    except Exception as e:
        logger.error(f"Error creating calendar event: {e}")
        return f"Error creating event: {e}"


@tool(name="get_calendar_events")
def get_calendar_events(max_results: int = 10) -> str:
    """
    Get upcoming events from the user's Google Calendar.
    - max_results: Maximum number of events to return (default 10)
    Returns a formatted list of upcoming events.
    """
    try:
        from services.google_calendar import get_cached_calendar_service, is_calendar_configured
        
        if not is_calendar_configured():
            return "Error: Google Calendar not configured. Please add credentials.json to the backend folder."
        
        service = get_cached_calendar_service()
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
        
        result = f"📅 Upcoming events ({len(events)}):\n\n"
        for event in events:
            start = event['start'].get('dateTime', event['start'].get('date'))
            try:
                dt = date_parser.parse(start)
                formatted = dt.strftime('%a, %b %d at %I:%M %p')
            except:
                formatted = start
            
            summary = event.get('summary', 'No title')
            event_id = event.get('id', '')[:8]
            result += f"• {formatted}: {summary} (ID: {event_id})\n"
        
        return result
        
    except Exception as e:
        logger.error(f"Error fetching calendar events: {e}")
        return f"Error fetching events: {e}"


@tool(name="search_calendar_events")
def search_calendar_events(query: str, max_results: int = 10) -> str:
    """
    Search for events on the user's Google Calendar by title/keyword.
    - query: Search term to find in event titles (e.g., 'meeting', 'doctor')
    - max_results: Maximum number of events to return (default 10)
    Returns matching events.
    """
    try:
        from services.google_calendar import get_cached_calendar_service, is_calendar_configured
        
        if not is_calendar_configured():
            return "Error: Google Calendar not configured. Please add credentials.json to the backend folder."
        
        service = get_cached_calendar_service()
        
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
        
        result = f"🔍 Events matching '{query}' ({len(events)}):\n\n"
        for event in events:
            start = event['start'].get('dateTime', event['start'].get('date'))
            try:
                dt = date_parser.parse(start)
                formatted = dt.strftime('%a, %b %d at %I:%M %p')
            except:
                formatted = start
            
            summary = event.get('summary', 'No title')
            event_id = event.get('id', '')[:8]
            result += f"• {formatted}: {summary} (ID: {event_id})\n"
        
        return result
        
    except Exception as e:
        logger.error(f"Error searching calendar events: {e}")
        return f"Error searching events: {e}"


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


@tool(name="update_calendar_event")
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
        from services.google_calendar import get_cached_calendar_service, is_calendar_configured
        
        if not is_calendar_configured():
            return "Error: Google Calendar not configured. Please add credentials.json to the backend folder."
        
        service = get_cached_calendar_service()
        
        # Handle short IDs
        if len(event_id) <= 10:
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
            event['start'] = {'dateTime': start.isoformat(), 'timeZone': 'America/New_York'}
            event['end'] = {'dateTime': end.isoformat(), 'timeZone': 'America/New_York'}
        elif new_duration_minutes:
            start_str = event['start'].get('dateTime', event['start'].get('date'))
            start = date_parser.parse(start_str)
            end = start + datetime.timedelta(minutes=new_duration_minutes)
            event['end'] = {'dateTime': end.isoformat(), 'timeZone': 'America/New_York'}
        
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
def delete_calendar_event(event_id: str) -> str:
    """
    Delete an event from the user's Google Calendar.
    - event_id: The event ID (get this from get_calendar_events or search_calendar_events)
    Returns confirmation of deletion.
    """
    try:
        from services.google_calendar import get_cached_calendar_service, is_calendar_configured
        
        if not is_calendar_configured():
            return "Error: Google Calendar not configured. Please add credentials.json to the backend folder."
        
        service = get_cached_calendar_service()
        
        # Handle short IDs
        if len(event_id) <= 10:
            full_id, event_title = _resolve_event_id(service, event_id)
            if not full_id:
                return f"Could not find event with ID starting with '{event_id}'."
            event_id = full_id
        else:
            try:
                event = service.events().get(calendarId='primary', eventId=event_id).execute()
                event_title = event.get('summary', 'Event')
            except:
                event_title = 'Event'
        
        service.events().delete(calendarId='primary', eventId=event_id).execute()
        
        return f"✓ Event '{event_title}' has been deleted from your calendar."
        
    except Exception as e:
        logger.error(f"Error deleting calendar event: {e}")
        return f"Error deleting event: {e}"
