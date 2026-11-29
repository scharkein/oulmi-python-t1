import secrets
import string
import unicodedata
import bcrypt
from datetime import datetime, timedelta
from config.settings import PASSWORD_LENGTH, PASSWORD_VALIDITY_DAYS

def generate_login(prenom, nom, existing_logins=()):
    """1re lettre du prénom + nom, sans accents ni espaces. Ajoute 2, 3... si le login existe déjà."""
    texte = prenom.strip()[0] + nom.strip()
    texte = unicodedata.normalize("NFD", texte)
    base = ""
    for c in texte:
        if c.isalpha() and ord(c) < 128:
            base = base + c.lower()

    login = base
    numero = 2
    while login in existing_logins:
        login = f"{base}{numero}"
        numero += 1
    return login

def generate_password(length=PASSWORD_LENGTH):
    caracteres = string.ascii_letters + string.digits + string.punctuation
    return "".join(secrets.choice(caracteres) for _ in range(length))

def hash_password(password):
    hashe = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt())
    return hashe.decode("utf-8")

def check_password(password, hashe):
    return bcrypt.checkpw(password.encode("utf-8"), hashe.encode("utf-8"))

def password_expiry_date():
    return datetime.now() + timedelta(days=PASSWORD_VALIDITY_DAYS)

def is_expired(date_expiration):
    return datetime.now() > date_expiration
