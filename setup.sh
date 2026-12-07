#!/usr/bin/env bash
set -euo pipefail

# Ejecutar desde cualquier directorio; setup.sh debe estar junto a
# requirements.txt o en la carpeta que contiene website-backend/.
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
if [[ -f "$ROOT/requirements.txt" && -f "$ROOT/app/main.py" ]]; then
    cd "$ROOT"
elif [[ -f "$ROOT/website-backend/requirements.txt" && -f "$ROOT/website-backend/app/main.py" ]]; then
    cd "$ROOT/website-backend"
else
    echo 'No encuentro website-backend/requirements.txt y app/main.py.' >&2
    exit 1
fi

if [[ $# -gt 1 || ( $# -eq 1 && "$1" != --run ) ]]; then
    echo 'Uso: bash setup.sh [--run]' >&2
    exit 1
fi

# Instalar Python y venv en Debian/Ubuntu solo si hacen falta.
install_python() {
    if command -v apt-get >/dev/null 2>&1; then
        if [[ "$(id -u)" -eq 0 ]]; then
            apt-get update
            apt-get install -y python3 python3-venv python3-pip
        else
            sudo apt-get update
            sudo apt-get install -y python3 python3-venv python3-pip
        fi
    elif [[ "$(uname -s)" == Darwin ]] && command -v brew >/dev/null 2>&1; then
        brew install python
    else
        echo 'Instala Python 3.10 o superior con soporte para venv y vuelve a ejecutar.' >&2
        exit 1
    fi
}

if ! command -v python3 >/dev/null 2>&1; then
    install_python
fi
if ! python3 -c 'import sys; sys.exit(sys.version_info < (3, 10))'; then
    echo 'Se necesita Python 3.10 o superior.' >&2
    exit 1
fi

echo '[1/3] Creando entorno virtual...'
if [[ ! -x .venv/bin/python ]] || ! .venv/bin/python -m pip --version >/dev/null 2>&1; then
    if ! python3 -m venv .venv; then
        install_python
        python3 -m venv .venv
    fi
fi

echo '[2/3] Instalando dependencias de Python...'
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt
# También funciona si requirements.txt aún no incluye la dependencia de sesiones.
.venv/bin/python -m pip install 'itsdangerous>=2.2,<3'

echo '[3/3] Configurando .env...'
umask 077
.venv/bin/python - <<'PY'
from pathlib import Path
from getpass import getpass
from secrets import token_hex
from dotenv import dotenv_values, set_key

path = Path('.env')
if not path.exists():
    path.touch(mode=0o600)
path.chmod(0o600)
values = dotenv_values(path)

def configure(key, prompt, default='', secret=False):
    old = values.get(key)
    placeholders = {'your_user', 'your_password', 'replace_with_random_secret'}
    if old and old not in placeholders:
        return
    while True:
        if secret:
            value = getpass(prompt + ': ')
        else:
            suffix = f' [{default}]' if default else ''
            # Python receives its source through stdin, so read answers from the terminal.
            try:
                with open('/dev/tty', 'r') as tty:
                    print(prompt + suffix + ': ', end='', flush=True)
                    value = tty.readline().strip() or default
            except OSError:
                raise SystemExit('Ejecuta setup.sh en una terminal o completa .env antes de continuar.')
        if value and value not in placeholders:
            break
        print('Introduce un valor válido.')
    set_key(str(path), key, value, quote_mode='always')

configure('DB_HOST', 'IP o hostname de MariaDB', '127.0.0.1')
configure('DB_PORT', 'Puerto de MariaDB', '3306')
configure('DB_NAME', 'Nombre de la base de datos', 'biblioteca_uagm')
configure('DB_USER', 'Usuario de MariaDB')
configure('DB_PASSWORD', 'Contraseña de MariaDB', secret=True)
if values.get('SESSION_SECRET') in (None, '', 'replace_with_random_secret'):
    set_key(str(path), 'SESSION_SECRET', token_hex(32), quote_mode='always')
if not values.get('SESSION_HTTPS_ONLY'):
    set_key(str(path), 'SESSION_HTTPS_ONLY', 'false', quote_mode='always')
print('Archivo .env listo. No compartas este archivo ni lo subas a GitHub.')
PY

.venv/bin/python -m pip check
echo 'Dependencias instaladas. Para iniciar el backend:'
echo '  .venv/bin/python -m uvicorn app.main:app --reload --port 8000'
echo 'Swagger: http://127.0.0.1:8000/docs'
echo 'Prueba de MariaDB: http://127.0.0.1:8000/database-test'
if [[ "${1:-}" == --run ]]; then
    exec .venv/bin/python -m uvicorn app.main:app --reload --port 8000
fi
