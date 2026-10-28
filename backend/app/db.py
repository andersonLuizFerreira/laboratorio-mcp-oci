import os
from pathlib import Path

import psycopg


def conectar():
    senha = Path(os.environ["DB_PASSWORD_FILE"]).read_text().strip()

    return psycopg.connect(
        host=os.environ["DB_HOST"],
        port=int(os.environ["DB_PORT"]),
        dbname=os.environ["DB_NAME"],
        user=os.environ["DB_USER"],
        password=senha,
        connect_timeout=5,
        application_name="laboratorio-mcp-api",
    )
