"""Create a local, untracked staging env file without printing credentials."""
import argparse
import os
import secrets
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("--email", required=True)
args = parser.parse_args()
if not args.email or any(c in args.email for c in "\r\n #$"):
    parser.error("Informe um email válido, sem caracteres de configuração.")
path = Path(__file__).resolve().parents[1] / ".env.staging"
values = {
    "NEX_STAGING_ADMIN_EMAIL": args.email,
    "NEX_STAGING_PORT": "8088",
    "NEX_SYNC_ENABLED": "0",
    "NEX_PUBLIC_SIGNUP_ENABLED": "false",
    "NEX_BETA_RESEARCH_ENABLED": "false",
    "NEX_BETA_GENERATOR_ENABLED": "true",
    "NEX_SYNC_INTERVAL_SECONDS": "1800",
}
for name in ("SECRET", "OWNER_PASSWORD", "APP_PASSWORD", "SYNC_PASSWORD", "ADMIN_PASSWORD"):
    values[f"NEX_STAGING_{name}"] = secrets.token_urlsafe(36)
fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
with os.fdopen(fd, "w") as output:
    for key, value in values.items():
        output.write(f"{key}={value}\n")
print("Configuração criada; credenciais não exibidas.")
