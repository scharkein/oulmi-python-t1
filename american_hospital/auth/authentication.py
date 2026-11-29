from db import get_connection
from security import check_password, is_locked, must_lock, lock_end_date

ROLES_CONNEXION = ("super_admin", "admin")

def authenticate_admin(login, password):
    try:
        conn = get_connection()
    except Exception as e:
        print(f"Erreur base de données : {e}")
        return None

    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM users WHERE login = %s", (login,))
    admin = cursor.fetchone()

    # login inconnu, simple user (pas d'accès), compte désactivé ou compte bloqué
    if (admin is None
            or admin["role"] not in ROLES_CONNEXION
            or not admin["actif"]
            or is_locked(admin["locked_until"])):
        conn.close()
        return None

    if not check_password(password, admin["password_hash"]):
        echecs = admin["failed_attempts"] + 1
        if must_lock(echecs):
            cursor.execute("UPDATE users SET failed_attempts = 0, locked_until = %s WHERE id = %s",
                           (lock_end_date(), admin["id"]))
        else:
            cursor.execute("UPDATE users SET failed_attempts = %s WHERE id = %s",
                           (echecs, admin["id"]))
        conn.commit()
        conn.close()
        return None

    cursor.execute("UPDATE users SET failed_attempts = 0, locked_until = NULL WHERE id = %s",
                   (admin["id"],))
    conn.commit()
    conn.close()
    del admin["password_hash"]
    return admin
