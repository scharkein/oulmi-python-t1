from datetime import date, timedelta

import auth
import config
import security
import storage

# Champs qu'on a le droit de modifier avec update_user (liste blanche)
EDITABLE_FIELDS = ("prenom", "nom", "role", "site", "actif")


# ---------- Fonctions internes ----------

def _require_actor(actor: dict | None) -> None:
    """Refuse l'action si personne n'est connecté."""
    if actor is None:
        raise PermissionError("Connexion requise")


def _get_existing(login: str) -> dict:
    """Renvoie l'utilisateur ou lève ValueError s'il n'existe pas."""
    user = storage.get_user(login)
    if user is None:
        raise ValueError(f"Utilisateur introuvable : {login}")
    return user


def _check_role_site(role: str | None, site: str | None) -> None:
    """Vérifie que le rôle et le site existent dans config."""
    if role is not None and role not in config.ROLES:
        raise ValueError(f"Rôle inconnu : {role}")
    if site is not None and site not in config.SITES:
        raise ValueError(f"Site inconnu : {site}")


def _visible_for(users: list[dict], actor: dict | None) -> list[dict]:
    """Ne garde que les utilisateurs que l'actor a le droit de voir."""
    _require_actor(actor)
    return [u for u in users if auth.can(actor, "view", u)]


def _password_expiry() -> date:
    """Date d'expiration d'un mot de passe créé aujourd'hui."""
    return date.today() + timedelta(days=config.PASSWORD_VALIDITY_DAYS)


# ---------- Fonctions du contrat (4.6) ----------

def create_user(prenom: str, nom: str, role: str, site: str, actor: dict | None) -> tuple[dict, str]:
    """Crée un utilisateur. Renvoie (utilisateur, mot_de_passe_en_clair)."""
    _check_role_site(role, site)

    target = {"role": role, "site": site}
    if actor is None:
        # Seul cas sans acteur : créer le tout premier super admin
        if storage.get_all_users() or role != "super_admin":
            raise PermissionError("Action non autorisée")
    elif not auth.can(actor, "create", target):
        raise PermissionError("Action non autorisée")

    existing_logins = [u["login"] for u in storage.get_all_users()]
    login = security.generate_login(prenom, nom, existing_logins)
    password = security.generate_password()

    user = {
        "login": login,
        "prenom": prenom,
        "nom": nom,
        "role": role,
        "site": site,
        "password_hash": security.hash_password(password),
        "created_at": date.today(),
        "password_expires_at": _password_expiry(),
    }
    saved = storage.insert_user(user)
    return saved, password


def list_users(role: str | None = None, site: str | None = None, actor: dict | None = None) -> list[dict]:
    """Liste les utilisateurs (filtres optionnels), limités à ce que l'actor peut voir."""
    _check_role_site(role, site)
    users = storage.get_all_users(role=role, site=site)
    return _visible_for(users, actor)


def search_users(terme: str, actor: dict | None = None) -> list[dict]:
    """Recherche par login, prénom ou nom, limitée à ce que l'actor peut voir."""
    terme = terme.strip()
    if not terme:
        raise ValueError("Le terme de recherche est vide")
    users = storage.search_users(terme)
    return _visible_for(users, actor)


def update_user(login: str, champs: dict, actor: dict) -> dict:
    """Modifie un utilisateur et renvoie sa version à jour."""
    _require_actor(actor)

    for key in champs:
        if key not in EDITABLE_FIELDS:
            raise ValueError(f"Champ non modifiable : {key}")
    _check_role_site(champs.get("role"), champs.get("site"))

    # Droits sur l'utilisateur actuel ET sur ce qu'il va devenir
    target = _get_existing(login)
    new_target = {**target, **champs}
    if not auth.can(actor, "update", target) or not auth.can(actor, "update", new_target):
        raise PermissionError("Action non autorisée")

    storage.update_user_fields(login, champs)
    return storage.get_user(login)


def delete_user(login: str, actor: dict) -> None:
    """Supprime un utilisateur."""
    _require_actor(actor)

    target = _get_existing(login)
    if target["login"] == actor["login"]:
        raise PermissionError("Impossible de supprimer son propre compte")
    if not auth.can(actor, "delete", target):
        raise PermissionError("Action non autorisée")

    storage.delete_user(login)


def reset_password(login: str, actor: dict) -> str:
    """Génère un nouveau mot de passe, débloque le compte et renvoie le mot de passe en clair."""
    _require_actor(actor)

    target = _get_existing(login)
    if not auth.can(actor, "update", target):
        raise PermissionError("Action non autorisée")

    password = security.generate_password()
    storage.update_user_fields(login, {
        "password_hash": security.hash_password(password),
        "password_expires_at": _password_expiry(),
        "failed_attempts": 0,
        "locked_until": None,
    })
    return password