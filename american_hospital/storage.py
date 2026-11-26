_users: dict[str, dict] = {}   # clé = login, valeur = dict utilisateur
_next_id: int = 1              # simule AUTO_INCREMENT


def init_db() -> None:
    """Réinitialise le stockage."""
    global _users, _next_id
    _users = {}
    _next_id = 1


def insert_user(user: dict) -> dict:
    """Ajoute un utilisateur et lui attribue un id"""
    global _next_id

    login = user["login"]
    if login in _users:
        raise ValueError(f"Le login '{login}' existe déjà")

    new_user = dict(user)   
        # test valeurs par défaut, comme les DEFAULT de init.sql
    new_user.setdefault("actif", True)
    new_user.setdefault("failed_attempts", 0)
    new_user.setdefault("locked_until", None)

    new_user["id"] = _next_id
    _next_id += 1

    _users[login] = new_user
    return dict(new_user)        


def get_user(login: str) -> dict | None:
    """Renvoie l'utilisateur, ou None s'il n'existe pas."""
    user = _users.get(login)
    return dict(user) if user is not None else None

def get_all_users(role: str | None = None, site: str | None = None) -> list[dict]:
    """Renvoie tous les utilisateurs, filtrés par rôle et/ou site si précisés."""
    result = []
    for u in _users.values():
        if role is not None and u["role"] != role:
            continue
        if site is not None and u["site"] != site:
            continue
        result.append(dict(u))
    return result

def search_users(terme: str) -> list[dict]:
    """Cherche le terme (sans tenir compte des majuscules) dans login, prénom et nom."""
    terme = terme.lower()
    result = []
    for u in _users.values():
        if (terme in u["login"].lower()
                or terme in u["prenom"].lower()
                or terme in u["nom"].lower()):
            result.append(dict(u))
    return result


def update_user_fields(login: str, champs: dict) -> None:
    """Modifie certains champs d'un utilisateur. Lève ValueError s'il n'existe pas."""
    if login not in _users:
        raise ValueError(f"L'utilisateur '{login}' n'existe pas")

    for key in ("id", "login"):
        if key in champs:
            raise ValueError(f"Le champ '{key}' ne peut pas être modifié")

    _users[login].update(champs)


def delete_user(login: str) -> None:
    """Supprime un utilisateur. Lève ValueError s'il n'existe pas."""
    if login not in _users:
        raise ValueError(f"L'utilisateur '{login}' n'existe pas")
    del _users[login]