from db import get_user, get_all_users, search_user, insert_user, update_user_fields, delete_user as db_delete_user
from config import ROLES, SITES
from security import generate_login, generate_password, hash_password, password_expiry_date, has_permission


# Champs qu'on a le droit de modifier avec update_user (liste blanche)
EDITABLE_FIELDS = ("prenom", "nom", "role", "site", "actif")


# ---------- Fonctions internes ----------

def _require_actor(actor: dict | None) -> None:
    """Refuse l'action si personne n'est connecté."""
    if actor is None:
        raise PermissionError("Connexion requise")


def _get_existing(login: str) -> dict:
    """Renvoie l'utilisateur ou lève ValueError s'il n'existe pas."""
    user = get_user(login)
    if user is None:
        raise ValueError(f"Utilisateur introuvable : {login}")
    return user


def _check_role_site(role: str | None, site: str | None) -> None:
    """Vérifie que le rôle et le site existent dans config."""
    if role is not None and role not in ROLES:
        raise ValueError(f"Rôle inconnu : {role}")
    if site is not None and site not in SITES:
        raise ValueError(f"Site inconnu : {site}")


def _visible_for(users: list[dict], actor: dict | None) -> list[dict]:
    """Ne garde que les utilisateurs que l'actor a le droit de voir."""
    _require_actor(actor)
    return [u for u in users if has_permission(actor, "view", u)]


def _check_name(label: str, value: str) -> None:
    """Prénom / nom : lettres uniquement, non composé (le login en dépend)."""
    if not value or not value.isalpha():
        raise ValueError(f"{label} invalide : lettres uniquement, sans espace ni tiret")


# ---------- Fonctions du contrat (4.6) ----------

def create_user(prenom: str, nom: str, role: str, site: str, actor: dict | None) -> tuple[dict, str]:
    """Crée un utilisateur. Renvoie (utilisateur, mot_de_passe_en_clair)."""
    _require_actor(actor)
    _check_name("Prénom", prenom)
    _check_name("Nom", nom)
    if not role or not site:
        raise ValueError("Rôle et site obligatoires")
    _check_role_site(role, site)

    if not has_permission(actor, "create", {"role": role, "site": site}):
        raise PermissionError("Action non autorisée")

    existing_logins = [u["login"] for u in get_all_users()]
    login = generate_login(prenom, nom, existing_logins)
    password = generate_password()

    saved = insert_user({
        "login": login,
        "prenom": prenom,
        "nom": nom,
        "role": role,
        "site": site,
        "password_hash": hash_password(password),
        "password_expires_at": password_expiry_date(),
    })
    return saved, password


def list_users(role: str | None = None, site: str | None = None, actor: dict | None = None) -> list[dict]:
    """Liste les utilisateurs (filtres optionnels), limités à ce que l'actor peut voir."""
    _check_role_site(role, site)
    users = get_all_users(role=role, site=site)
    return _visible_for(users, actor)


def search_users(terme: str, actor: dict | None = None) -> list[dict]:
    """Recherche par login, prénom ou nom, limitée à ce que l'actor peut voir."""
    terme = terme.strip()
    if not terme:
        raise ValueError("Le terme de recherche est vide")
    users = search_user(terme)
    return _visible_for(users, actor)


def update_user(login: str, champs: dict, actor: dict) -> dict:
    """Modifie un utilisateur et renvoie sa version à jour."""
    _require_actor(actor)

    for key in champs:
        if key not in EDITABLE_FIELDS:
            raise ValueError(f"Champ non modifiable : {key}")
    if "prenom" in champs:
        _check_name("Prénom", champs["prenom"])
    if "nom" in champs:
        _check_name("Nom", champs["nom"])
    _check_role_site(champs.get("role"), champs.get("site"))

    # Droits sur l'utilisateur actuel ET sur ce qu'il va devenir
    target = _get_existing(login)
    new_target = {**target, **champs}
    if not has_permission(actor, "update", target) or not has_permission(actor, "update", new_target):
        raise PermissionError("Action non autorisée")

    update_user_fields(login, champs)
    return get_user(login)


def delete_user(login: str, actor: dict) -> None:
    """Supprime un utilisateur."""
    _require_actor(actor)

    target = _get_existing(login)
    if target["login"] == actor["login"]:
        raise PermissionError("Impossible de supprimer son propre compte")
    if not has_permission(actor, "delete", target):
        raise PermissionError("Action non autorisée")

    db_delete_user(login)


def reset_password(login: str, actor: dict) -> str:
    """Génère un nouveau mot de passe, débloque le compte et renvoie le mot de passe en clair."""
    _require_actor(actor)

    target = _get_existing(login)
    if not has_permission(actor, "update", target):
        raise PermissionError("Action non autorisée")

    password = generate_password()
    update_user_fields(login, {
        "password_hash": hash_password(password),
        "password_expires_at": password_expiry_date(),
        "failed_attempts": 0,
        "locked_until": None,
    })
    return password


def unlock_user(login: str, actor: dict) -> None:
    """Débloque un compte (remet les échecs de connexion à zéro)."""
    _require_actor(actor)

    target = _get_existing(login)
    if not has_permission(actor, "update", target):
        raise PermissionError("Action non autorisée")

    update_user_fields(login, {"failed_attempts": 0, "locked_until": None})