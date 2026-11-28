from db import get_connection
from security.password import generate_login, generate_password, hash_password, check_password, password_expiry_date
from security.lockout import is_locked, must_lock, lock_end_date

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

    # login inconnu, simple user (pas d'accès) ou compte bloqué
    if admin is None or admin["role"] not in ROLES_CONNEXION or is_locked(admin["locked_until"]):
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

def init_super_admin():
    try:
        conn = get_connection()
    except Exception as e:
        print(f"Erreur base de données : {e}")
        return

    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM users WHERE role = 'super_admin'")
    nombre = cursor.fetchone()[0]

    if nombre == 0:
        login = generate_login("Super", "Admin")
        mdp = generate_password()
        cursor.execute(
            "INSERT INTO users (prenom, nom, login, password_hash, role, site, password_expires_at) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s)",
            ("Super", "Admin", login, hash_password(mdp), "super_admin", "Paris", password_expiry_date()))
        conn.commit()
        print("Super admin créé (à noter, affiché une seule fois)")
        print(f"  Login : {login}")
        print(f"  Mot de passe : {mdp}")
    conn.close()

def reset_password(user_id):
    nouveau = generate_password()
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE users SET password_hash = %s, password_expires_at = %s, failed_attempts = 0, locked_until = NULL WHERE id = %s",
        (hash_password(nouveau), password_expiry_date(), user_id))
    conn.commit()
    conn.close()
    return nouveau

def unlock_user(user_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET failed_attempts = 0, locked_until = NULL WHERE id = %s", (user_id,))
    conn.commit()
    conn.close()
