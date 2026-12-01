#!/usr/bin/env python3
"""
Demostración práctica (Actividad 3): verifica que las contraseñas en Django
se almacenan con hashing seguro (Argon2id/PBKDF2) + salt, nunca en texto plano.

Uso (desde la raíz o backend/):
    python scripts/verify_password_hash.py [username]
"""
from pathlib import Path
import sys

BASE_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = BASE_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import os  # noqa: E402
import django  # noqa: E402

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.conf import settings  # noqa: E402
from django.contrib.auth import get_user_model  # noqa: E402
from django.db import connection  # noqa: E402


def main():
    username = sys.argv[1] if len(sys.argv) > 1 else "admin"
    User = get_user_model()
    user = User.objects.filter(username=username).first()

    print("=== Evidencia de Hashing de Contraseñas (Actividad 3) ===")
    print(f"Motor BD activo : {connection.vendor}")
    print(f"Hashers Django  : {settings.PASSWORD_HASHERS}")

    if not user:
        print(f"\nUsuario '{username}' no encontrado en la base de datos.")
        sys.exit(1)

    stored = user.password
    partes = stored.split("$")
    print(f"\nUsuario         : {user.username}")
    print(f"Hash almacenado : {stored}")
    print(f"Algoritmo       : {partes[0]}")
    if partes[0] == "argon2" and len(partes) >= 6:
        print(f"Variante        : {partes[1]}")
        print(f"Parámetros      : {partes[3]}")
        print(f"Salt (base64)   : {partes[4]}")
        print(f"Digest (base64) : {partes[5]}")
    elif len(partes) >= 4:
        print(f"Iteraciones     : {partes[1]}")
        print(f"Salt            : {partes[2]}")
        print(f"Digest          : {partes[3]}")


if __name__ == "__main__":
    main()
