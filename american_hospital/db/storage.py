"""Seul fichier (avec connection.py) qui parle SQL. Aucune règle métier ici."""
from mysql.connector import IntegrityError
from .connection import get_connection

# Colonnes autorisées (liste blanche : les noms de colonnes sont insérés dans le SQL)
COLUMNS = ("prenom", "nom", "login", "password_hash", "role", "site",
           "password_expires_at", "actif", "failed_attempts", "locked_until")


def _select(sql: str, params: tuple = ()) -> list[dict]:
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(sql, params)
        return cursor.fetchall()
    finally:
        conn.close()


def _write(sql: str, params: tuple = ()) -> None:
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(sql, params)
        conn.commit()
    finally:
        conn.close()


def _check_columns(champs: dict) -> None:
    for key in champs:
        if key not in COLUMNS:
            raise ValueError(f"Colonne inconnue ou non modifiable : {key}")


def insert_user(user: dict) -> dict:
    """Ajoute un utilisateur et le renvoie (avec son id)."""
    _check_columns(user)
    colonnes = list(user)
    sql = (f"INSERT INTO users ({', '.join(colonnes)}) "
           f"VALUES ({', '.join(['%s'] * len(colonnes))})")
    try:
        _write(sql, tuple(user[c] for c in colonnes))
    except IntegrityError:
        raise ValueError(f"Le login '{user['login']}' existe déjà")
    return get_user(user["login"])


def get_user(login: str) -> dict | None:
    """Renvoie l'utilisateur, ou None s'il n'existe pas."""
    rows = _select("SELECT * FROM users WHERE login = %s", (login,))
    return rows[0] if rows else None


def get_all_users(role: str | None = None, site: str | None = None) -> list[dict]:
    """Renvoie tous les utilisateurs, filtrés par rôle et/ou site si précisés."""
    conditions, params = [], []
    if role is not None:
        conditions.append("role = %s")
        params.append(role)
    if site is not None:
        conditions.append("site = %s")
        params.append(site)
    where = f" WHERE {' AND '.join(conditions)}" if conditions else ""
    return _select(f"SELECT * FROM users{where} ORDER BY id", tuple(params))


def search_user(terme: str) -> list[dict]:
    """Cherche le terme (sans tenir compte des majuscules) dans login, prénom et nom."""
    # on neutralise % et _ pour que le terme soit cherché tel quel
    echappe = terme.replace("!", "!!").replace("%", "!%").replace("_", "!_")
    motif = f"%{echappe}%"
    return _select(
        "SELECT * FROM users "
        "WHERE login LIKE %s ESCAPE '!' OR prenom LIKE %s ESCAPE '!' OR nom LIKE %s ESCAPE '!' "
        "ORDER BY id",
        (motif, motif, motif))


def update_user_fields(login: str, champs: dict) -> None:
    """Modifie certains champs d'un utilisateur. Lève ValueError s'il n'existe pas."""
    _check_columns(champs)
    if "login" in champs:
        raise ValueError("Le login ne peut pas être modifié")
    if get_user(login) is None:
        raise ValueError(f"L'utilisateur '{login}' n'existe pas")
    if not champs:
        return

    affectations = ", ".join(f"{c} = %s" for c in champs)
    _write(f"UPDATE users SET {affectations} WHERE login = %s", tuple(champs.values()) + (login,))


def delete_user(login: str) -> None:
    """Supprime un utilisateur. Lève ValueError s'il n'existe pas."""
    if get_user(login) is None:
        raise ValueError(f"L'utilisateur '{login}' n'existe pas")
    _write("DELETE FROM users WHERE login = %s", (login,))
