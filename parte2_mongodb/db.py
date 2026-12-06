"""Conexão com o MongoDB (local ou EC2) via variáveis de ambiente / .env."""
import os
from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv()


def conectar():
    uri = os.getenv("MONGO_URI", "mongodb://localhost:27017")
    nome = os.getenv("MONGO_DB", "universidade")
    return MongoClient(uri, serverSelectionTimeoutMS=8000)[nome]
