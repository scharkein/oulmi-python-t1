from config.settings import SITES

ACTIONS = ("view", "create", "update", "delete")

def allowed_roles(admin):
    if admin["role"] == "super_admin":
        return ("admin", "user")
    return ("user",)

def allowed_sites(admin):
    if admin["role"] == "super_admin":
        return SITES
    return (admin["site"],)

def has_permission(actor, action, target):
    if actor is None or action not in ACTIONS:
        return False
    if action == "create" and target["role"] == "super_admin":
        return False
    if actor["role"] == "super_admin":
        return True
    if actor["role"] != "admin":
        return False
    if target["site"] != actor["site"]:
        return False
    if action == "view":
        return True
    return target["role"] == "user"
