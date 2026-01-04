"""
Reminder tools - Time-based reminders for the user.
"""

import datetime
from dateutil import parser as date_parser

from database.connection import get_db_connection
from utils.logger import tools_logger as logger
from core.decorators import tool


@tool(name="add_time_reminder")
def add_time_reminder(task: str, datetime_str: str) -> str:
    """
    Create a time-based reminder that triggers at a specific date/time.
    - task: The full description of what to be reminded about (e.g., 'call mom', 'team meeting').
    - datetime_str: Natural language datetime (e.g., 'tomorrow at 3pm', '2024-12-25 10:00', 'next Monday 2pm').
    Returns a confirmation message with reminder ID.
    """
    try:
        # Parse flexible datetime string (fuzzy=True allows natural language)
        remind_at = date_parser.parse(datetime_str, fuzzy=True)
        
        # Validate reminder is not in the past
        now = datetime.datetime.now()
        if remind_at <= now:
            return f"Error: Cannot set reminder in the past. Parsed time: {remind_at.strftime('%Y-%m-%d %H:%M')}"
        
        sql = """
            INSERT INTO time_reminders (title, remind_at, created_at) 
            VALUES (?, ?, ?)
        """
        
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(sql, (task, remind_at, now))
            reminder_id = cursor.lastrowid
            conn.commit()
        
        formatted_time = remind_at.strftime('%A, %B %d, %Y at %I:%M %p')
        return f"✓ Reminder set (ID: {reminder_id}): '{task}' on {formatted_time}"
        
    except ValueError as e:
        logger.error(f"Date parsing error: {e}")
        return f"Error: Could not understand the datetime '{datetime_str}'. Try formats like 'tomorrow at 3pm' or '2024-12-25 14:00'"
    except Exception as e:
        logger.error(f"Database error adding time reminder: {e}")
        return f"Error adding time reminder: {e}"


@tool(name="get_time_reminders")
def get_time_reminders() -> list[dict]:
    """
    Retrieve all pending time-based reminders.
    Returns a list of reminder dictionaries with id, title, description, remind_at (ISO), and formatted time.
    """
    sql = """
        SELECT id, title, description, remind_at 
        FROM time_reminders 
        WHERE status = 'pending' 
        ORDER BY remind_at ASC
    """
    
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(sql)
            rows = cursor.fetchall()
            
            reminders = []
            for row in rows:
                remind_at = datetime.datetime.fromisoformat(row[3]) if isinstance(row[3], str) else row[3]
                reminders.append({
                    'id': row[0],
                    'title': row[1],
                    'description': row[2] if row[2] else '',
                    'remind_at': remind_at.isoformat(),
                    'remind_at_formatted': remind_at.strftime('%A, %B %d, %Y at %I:%M %p')
                })
            
            return reminders
            
    except Exception as e:
        logger.error(f"Database error retrieving time reminders: {e}")
        return []


@tool(name="cancel_time_reminder")
def cancel_time_reminder(reminder_id: int) -> str:
    """
    Cancel a time-based reminder by marking it as cancelled.
    - reminder_id: The ID of the reminder to cancel.
    Returns a confirmation message.
    """
    sql = "UPDATE time_reminders SET status = 'cancelled' WHERE id = ? AND status = 'pending'"
    
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(sql, (reminder_id,))
            
            if cursor.rowcount > 0:
                conn.commit()
                return f"✓ Reminder #{reminder_id} has been cancelled."
            else:
                return f"Could not find a pending reminder with ID {reminder_id}."
                
    except Exception as e:
        logger.error(f"Database error cancelling time reminder: {e}")
        return f"Error cancelling reminder: {e}"
