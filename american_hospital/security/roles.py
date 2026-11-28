from config.settings import SITES

def allowed_roles(admin):
    # seul le super admin (Paris) peut créer des admins
    if admin["role"] == "super_admin":
        return ("admin", "user")
    return ("user",)

def allowed_sites(admin):
    if admin["role"] == "super_admin":
        return SITES
    return (admin["site"],)

def has_permission(admin, action, site, target_role=None):
    if admin["role"] == "super_admin":
        return True
    if admin["role"] != "admin":
        return False
    if site != admin["site"]:
        return False
    # un admin régional ne touche qu'aux simples users
    if target_role is not None and target_role != "user":
        return False
    return action in ("create", "update", "delete")
