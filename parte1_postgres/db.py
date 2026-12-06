"""Conexão com o PostgreSQL (local ou RDS) via variáveis de ambiente / .env."""
import os
import psycopg
from dotenv import load_dotenv

load_dotenv()


def conectar():
    return psycopg.connect(
        host=os.getenv("PGHOST", "localhost"),
        port=os.getenv("PGPORT", "5432"),
        dbname=os.getenv("PGDATABASE", "universidade_db"),
        user=os.getenv("PGUSER", "davi"),
        password=os.getenv("PGPASSWORD", "davi"),
        options="-c search_path=universidade",
    )
