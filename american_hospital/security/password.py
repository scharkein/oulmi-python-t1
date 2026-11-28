import random
import string
import unicodedata
import bcrypt
from datetime import datetime, timedelta
from config.settings import PASSWORD_LENGTH, PASSWORD_VALIDITY_DAYS

def generate_login(prenom, nom):
    # première lettre du prénom + nom, sans accents ni espaces
    texte = prenom.strip()[0] + nom.strip()
    texte = unicodedata.normalize("NFD", texte)
    login = ""
    for c in texte:
        if c.isalpha() and ord(c) < 128:
            login = login + c.lower()
    return login

def generate_password(length=PASSWORD_LENGTH):
    caracteres = string.ascii_letters + string.digits + string.punctuation
    mdp = ""
    for i in range(length):
        mdp = mdp + random.choice(caracteres)
    return mdp

def hash_password(password):
    hashe = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt())
    return hashe.decode("utf-8")

def check_password(password, hashe):
    return bcrypt.checkpw(password.encode("utf-8"), hashe.encode("utf-8"))

def password_expiry_date():
    return datetime.now() + timedelta(days=PASSWORD_VALIDITY_DAYS)

def is_expired(date_expiration):
    return datetime.now() > date_expiration
