"""
Tools package - Modular tool implementations for the Personal AI Assistant.
All tools are automatically registered using the @tool decorator.

Import this package to register all tools with the ToolRegistry.
"""

# Import all tool modules to trigger registration
from tools import memory
from tools import todos
from tools import reminders
from tools import location
from tools import profile
from tools import calendar

# Re-export commonly used functions for convenience
from tools.memory import remember_fact, recall_fact, recall_memory
from tools.todos import add_todo, get_todos, complete_todo
from tools.reminders import add_time_reminder, get_time_reminders, cancel_time_reminder
from tools.location import add_location_reminder, lookup_coordinates
from tools.profile import update_user_profile, retrieve_all_profile_facts, verify_fact
from tools.calendar import (
    create_calendar_event,
    get_calendar_events,
    search_calendar_events,
    update_calendar_event,
    delete_calendar_event
)

__all__ = [
    # Memory
    'remember_fact', 'recall_fact', 'recall_memory',
    # Todos
    'add_todo', 'get_todos', 'complete_todo',
    # Reminders
    'add_time_reminder', 'get_time_reminders', 'cancel_time_reminder',
    # Location
    'add_location_reminder', 'lookup_coordinates',
    # Profile
    'update_user_profile', 'retrieve_all_profile_facts', 'verify_fact',
    # Calendar
    'create_calendar_event', 'get_calendar_events', 'search_calendar_events',
    'update_calendar_event', 'delete_calendar_event',
]
