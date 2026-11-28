from datetime import datetime, timedelta
from config.settings import MAX_FAILED_ATTEMPTS, LOCKOUT_MINUTES

def is_locked(locked_until):
    if locked_until is None:
        return False
    return datetime.now() < locked_until

def must_lock(failed_attempts):
    return failed_attempts >= MAX_FAILED_ATTEMPTS

def lock_end_date():
    return datetime.now() + timedelta(minutes=LOCKOUT_MINUTES)
