import json
from pathlib import Path

from dotenv import dotenv_values


ROOT_DIR = Path(__file__).resolve().parent.parent
ENV_FILE = ROOT_DIR / ".env"
PGADMIN_DIR = ROOT_DIR / "docker" / "pgadmin"


def escape_pgpass(value):
    return value.replace("\\", "\\\\").replace(":", "\\:")


def setup_pgadmin():
    if not ENV_FILE.is_file():
        raise FileNotFoundError(".env file not found")

    config = dotenv_values(ENV_FILE)

    required_keys = [
        "POSTGRES_DB",
        "POSTGRES_USER",
        "POSTGRES_PASSWORD",
    ]

    for key in required_keys:
        if not config.get(key):
            raise ValueError(f"Missing configuration: {key}")

    db_name = config["POSTGRES_DB"]
    db_user = config["POSTGRES_USER"]
    db_password = config["POSTGRES_PASSWORD"]

    PGADMIN_DIR.mkdir(parents=True, exist_ok=True)

    servers = {
        "Servers": {
            "1": {
                "Name": "LearnGraph PostgreSQL",
                "Group": "Servers",
                "Host": "postgres",
                "Port": 5432,
                "MaintenanceDB": db_name,
                "Username": db_user,
                "ConnectionParameters": {
                    "sslmode": "prefer",
                    "connect_timeout": 10,
                    "passfile": "/.pgpass"
                }
            }
        }
    }

    servers_file = PGADMIN_DIR / "servers.json"

    servers_file.write_text(
        json.dumps(servers, indent=4),
        encoding="utf-8"
    )

    pgpass_file = PGADMIN_DIR / ".pgpass"

    pgpass_content = (
        f"postgres:5432:*:"
        f"{escape_pgpass(db_user)}:"
        f"{escape_pgpass(db_password)}\n"
    )

    with pgpass_file.open(
        "w", encoding="utf-8", newline="\n"
    ) as file:
        file.write(pgpass_content)

    print("[OK] pgAdmin configuration generated.")
    print(f"[OK] Database: {db_name}")
    print(f"[OK] Username: {db_user}")


if __name__ == "__main__":
    setup_pgadmin()