"""
Todo tools - Task management for the user's to-do list.
"""

import datetime

from database.connection import get_db_connection
from utils.logger import tools_logger as logger
from core.decorators import tool


@tool(name="add_todo")
def add_todo(task: str) -> str:
    """
    Add a new task to the user's ongoing to-do list.
    - task: The full description of the task (e.g. 'Buy groceries', 'Call mom')
    Returns a confirmation message.
    """
    sql = "INSERT INTO todos (task, created_at) VALUES (?, ?)"
    timestamp = datetime.datetime.now()

    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(sql, (task, timestamp))
            conn.commit()
        return f"Okay, I've added '{task}' to your to-do list."
    except Exception as e:
        logger.error(f"Database error adding todo: {e}")
        return f"Sorry, I had an error adding the task: {e}"


@tool(name="get_todos")
def get_todos() -> list[str]:
    """
    Retrieve all 'pending' tasks from the user's to-do list.
    Returns a list of task strings.
    """
    sql = "SELECT task FROM todos WHERE status = 'pending' ORDER BY created_at ASC"

    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(sql)
            tasks = [row[0] for row in cursor.fetchall()]
            return tasks
    except Exception as e:
        logger.error(f"Database error retrieving todos: {e}")
        return []


@tool(name="complete_todo")
def complete_todo(task: str) -> str:
    """
    Mark a task on the to-do list as 'complete'.
    - task: The exact (or very similar) text of the task to be marked as complete.
    Returns a confirmation message.
    """
    sql = "UPDATE todos SET status = 'complete', completed_at = ? WHERE LOWER(task) = ? AND status = 'pending'"
    timestamp = datetime.datetime.now()

    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(sql, (timestamp, task.lower()))
            if cursor.rowcount > 0:
                conn.commit()
                return f"Great, I've marked '{task}' as complete."
            else:
                return f"I couldn't find a pending to-do that matches '{task}'."
    except Exception as e:
        logger.error(f"Database error completing todo: {e}")
        return f"Sorry, I couldn't update your to-do list right now: {e}"
