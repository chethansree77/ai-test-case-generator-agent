import sqlite3
import json
from pathlib import Path


# =================================
# DATABASE FILE LOCATION
# =================================

DB_PATH = Path(__file__).parent / "test_case_history.db"


# =================================
# DATABASE CONNECTION
# =================================

def get_connection():

    connection = sqlite3.connect(DB_PATH)

    connection.row_factory = sqlite3.Row

    return connection


# =================================
# CREATE HISTORY TABLE
# =================================

def create_history_table():

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS test_case_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            requirement TEXT NOT NULL,
            test_cases TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    connection.commit()
    connection.close()


# =================================
# SAVE TEST CASE HISTORY
# =================================

def save_test_case_history(requirement, test_cases):

    connection = get_connection()
    cursor = connection.cursor()

    # Convert Python dictionary to JSON string
    test_cases_json = json.dumps(test_cases)

    cursor.execute("""
        INSERT INTO test_case_history (requirement, test_cases)
        VALUES (?, ?)
    """, (requirement, test_cases_json))

    connection.commit()
    connection.close()


# =================================
# GET ALL HISTORY
# =================================

def get_all_test_case_history():

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT * FROM test_case_history
        ORDER BY created_at DESC
    """)

    history = cursor.fetchall()

    connection.close()

    return history


# =================================
# SEARCH HISTORY
# =================================

def search_test_case_history(keyword):

    connection = get_connection()
    cursor = connection.cursor()

    search_keyword = f"%{keyword}%"

    cursor.execute("""
        SELECT * FROM test_case_history
        WHERE requirement LIKE ?
        ORDER BY created_at DESC
    """, (search_keyword,))

    results = cursor.fetchall()

    connection.close()

    return results


# =================================
# DELETE HISTORY
# =================================

def delete_test_case_history(history_id):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        DELETE FROM test_case_history
        WHERE id = ?
    """, (history_id,))

    connection.commit()

    deleted_rows = cursor.rowcount

    connection.close()

    return deleted_rows