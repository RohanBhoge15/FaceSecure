"""
Database Package Initialization
Exports database connector and helper functions
"""

from database.db_connector import (
    DatabaseConnector,
    insert_user,
    get_user_by_username,
    get_user_by_id,
    update_last_login,
    log_login_attempt,
    get_failed_login_count,
    lock_user_account,
    unlock_user_account,
    check_account_locked,
    insert_file,
    get_user_files,
    get_file_by_id,
    unlock_file,
    lock_file,
    log_file_access,
    delete_file,
    get_all_users
)

__all__ = [
    'DatabaseConnector',
    'insert_user',
    'get_user_by_username',
    'get_user_by_id',
    'update_last_login',
    'log_login_attempt',
    'get_failed_login_count',
    'lock_user_account',
    'unlock_user_account',
    'check_account_locked',
    'insert_file',
    'get_user_files',
    'get_file_by_id',
    'unlock_file',
    'lock_file',
    'log_file_access',
    'delete_file',
    'get_all_users'
]
