"""
Tools package - Modular tool implementations for the Personal AI Assistant.
All tools are automatically registered using the @tool decorator.

Import this package to register all tools with the ToolRegistry.
"""

import importlib
import logging

# Tool modules to load
TOOL_MODULES = ['memory', 'todos', 'reminders', 'location', 'profile', 'calendar']

# Load all tool modules with graceful error handling
_loaded_modules = []
for module_name in TOOL_MODULES:
    try:
        module = importlib.import_module(f'tools.{module_name}')
        _loaded_modules.append(module_name)
    except ImportError as e:
        logging.warning(f"Could not load tools.{module_name}: {e}")

# Re-export commonly used functions for convenience
# Only import if modules loaded successfully
try:
    from tools.memory import remember_fact, recall_fact, recall_memory
except ImportError:
    pass

try:
    from tools.todos import add_todo, get_todos, complete_todo
except ImportError:
    pass

try:
    from tools.reminders import add_time_reminder, get_time_reminders, cancel_time_reminder
except ImportError:
    pass

try:
    from tools.location import add_location_reminder, lookup_coordinates
except ImportError:
    pass

try:
    from tools.profile import update_user_profile, retrieve_all_profile_facts, verify_fact
except ImportError:
    pass

try:
    from tools.calendar import (
        create_calendar_event,
        get_calendar_events,
        search_calendar_events,
        update_calendar_event,
        delete_calendar_event
    )
except ImportError:
    pass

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
