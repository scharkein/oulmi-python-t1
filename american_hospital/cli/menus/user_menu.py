from users import create_user, list_users, search_users, update_user, delete_user,reset_password, unlock_user
from security import has_permission, allowed_roles, allowed_sites
from cli.prompts import ask_text, ask_choice, ask_confirm
from cli.display import print_title, print_success, print_error, print_info, print_users_table

# Erreurs "normales" renvoyées par la couche users (donnée invalide, droit refusé)
USER_ERRORS = (ValueError, PermissionError)


def _scope_site(admin: dict) -> str | None:
    """None = tous les sites (super admin), sinon son site uniquement."""
    return None if admin["role"] == "super_admin" else admin["site"]


def _create(admin: dict) -> None:
    prenom = ask_text("Prénom")
    nom = ask_text("Nom")
    role = ask_choice("Rôle :", allowed_roles(admin))
    sites = allowed_sites(admin)
    site = sites[0] if len(sites) == 1 else ask_choice("Site :", sites)

    try:
        user, plain_password = create_user(prenom, nom, role, site, admin)
    except USER_ERRORS as e:
        print_error(str(e))
        return

    print_success(f"Utilisateur créé : {user['login']}")
    print_info(f"Mot de passe temporaire (affiché une seule fois) : {plain_password}")


def _list(admin: dict) -> None:
    print_users_table(list_users(site=_scope_site(admin), actor=admin))


def _search(admin: dict) -> None:
    term = ask_text("Recherche (login, nom ou prénom)")
    try:
        print_users_table(search_users(term, actor=admin))
    except USER_ERRORS as e:
        print_error(str(e))


def _pick_user(admin: dict, action: str) -> dict | None:
    """Affiche les users visibles et demande un id valide."""
    visible = list_users(site=_scope_site(admin), actor=admin)
    print_users_table(visible)
    if not visible:
        return None

    raw = ask_text("ID de l'utilisateur (vide pour annuler)", allow_empty=True)
    if not raw:
        return None
    target = next((u for u in visible if str(u["id"]) == raw), None)
    if target is None:
        print_error("ID introuvable dans votre périmètre.")
        return None
    if not has_permission(admin, action, target):
        print_error("Droits insuffisants.")
        return None
    return target


def _update(admin: dict) -> None:
    target = _pick_user(admin, "update")
    if not target:
        return

    print_info("Laisser vide pour ne pas modifier.")
    fields = {}
    prenom = ask_text(f"Prénom [{target['prenom']}]", allow_empty=True)
    nom = ask_text(f"Nom [{target['nom']}]", allow_empty=True)
    if prenom:
        fields["prenom"] = prenom
    if nom:
        fields["nom"] = nom
    if ask_confirm(f"Changer le rôle (actuel : {target['role']}) ?"):
        fields["role"] = ask_choice("Nouveau rôle :", allowed_roles(admin))
    if ask_confirm(f"Changer le site (actuel : {target['site']}) ?"):
        fields["site"] = ask_choice("Nouveau site :", allowed_sites(admin))

    if not fields:
        print_info("Rien à modifier.")
        return
    try:
        update_user(target["login"], fields, admin)
        print_success("Utilisateur modifié.")
    except USER_ERRORS as e:
        print_error(str(e))


def _delete(admin: dict) -> None:
    target = _pick_user(admin, "delete")
    if not target:
        return
    if target["login"] == admin["login"]:
        print_error("Vous ne pouvez pas vous supprimer vous-même.")
        return
    if ask_confirm(f"Supprimer définitivement {target['login']} ?"):
        try:
            delete_user(target["login"], admin)
            print_success("Utilisateur supprimé.")
        except USER_ERRORS as e:
            print_error(str(e))


def _reset_password(admin: dict) -> None:
    target = _pick_user(admin, "update")
    if not target:
        return
    try:
        nouveau = reset_password(target["login"], admin)
    except USER_ERRORS as e:
        print_error(str(e))
        return
    print_success("Mot de passe réinitialisé.")
    print_info(f"Nouveau mot de passe temporaire : {nouveau}")


def _unlock(admin: dict) -> None:
    target = _pick_user(admin, "update")
    if not target:
        return
    try:
        unlock_user(target["login"], admin)
        print_success("Compte débloqué.")
    except USER_ERRORS as e:
        print_error(str(e))


ACTIONS = {
    "1": ("Créer un utilisateur", _create),
    "2": ("Lister les utilisateurs", _list),
    "3": ("Rechercher un utilisateur", _search),
    "4": ("Modifier un utilisateur", _update),
    "5": ("Supprimer un utilisateur", _delete),
    "6": ("Réinitialiser un mot de passe", _reset_password),
    "7": ("Débloquer un compte", _unlock),
}


def user_menu(admin: dict) -> None:
    while True:
        print_title("Gestion des utilisateurs")
        for key, (label, _) in ACTIONS.items():
            print(f"{key}. {label}")
        print("0. Retour")

        choice = ask_text("Choix")
        if choice == "0":
            return
        if choice in ACTIONS:
            ACTIONS[choice][1](admin)
        else:
            print_error("Choix invalide.")
