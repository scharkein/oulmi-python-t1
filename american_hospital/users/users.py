from db import get_connection
from security.password import generate_login, generate_password, hash_password, password_expiry_date

CHAMPS_MODIFIABLES = ("prenom", "nom", "role", "site")
COLONNES = "id, prenom, nom, login, role, site, password_expires_at, failed_attempts, locked_until"

def create_user(prenom, nom, role, site):
    base = generate_login(prenom, nom)
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    # si le login existe déjà on ajoute un numéro (jdupont, jdupont2...)
    login = base
    compteur = 1
    cursor.execute("SELECT id FROM users WHERE login = %s", (login,))
    while cursor.fetchone() is not None:
        compteur = compteur + 1
        login = base + str(compteur)
        cursor.execute("SELECT id FROM users WHERE login = %s", (login,))

    mdp = generate_password()
    cursor.execute(
        "INSERT INTO users (prenom, nom, login, password_hash, role, site, password_expires_at) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s)",
        (prenom, nom, login, hash_password(mdp), role, site, password_expiry_date()))
    conn.commit()
    cursor.execute("SELECT " + COLONNES + " FROM users WHERE login = %s", (login,))
    user = cursor.fetchone()
    conn.close()
    return user, mdp

def list_users(site=None):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    if site is None:
        cursor.execute("SELECT " + COLONNES + " FROM users ORDER BY id")
    else:
        cursor.execute("SELECT " + COLONNES + " FROM users WHERE site = %s ORDER BY id", (site,))
    resultat = cursor.fetchall()
    conn.close()
    return resultat

def search_user(terme):
    motif = "%" + terme + "%"
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        "SELECT " + COLONNES + " FROM users WHERE login LIKE %s OR nom LIKE %s OR prenom LIKE %s ORDER BY id",
        (motif, motif, motif))
    resultat = cursor.fetchall()
    conn.close()
    return resultat

def update_user(user_id, fields):
    morceaux = []
    valeurs = []
    for champ in fields:
        if champ not in CHAMPS_MODIFIABLES:
            raise ValueError("Champ non modifiable : " + champ)
        morceaux.append(champ + " = %s")
        valeurs.append(fields[champ])
    if len(morceaux) == 0:
        raise ValueError("Rien à modifier.")
    valeurs.append(user_id)

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET " + ", ".join(morceaux) + " WHERE id = %s", valeurs)
    conn.commit()
    conn.close()

def delete_user(user_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM users WHERE id = %s", (user_id,))
    conn.commit()
    conn.close()
