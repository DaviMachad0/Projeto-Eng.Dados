"""Cria (ou recria) as coleções com validadores e índices. Execute: python -m parte2_mongodb.setup_colecoes [--reset]"""
import sys
from .db import conectar
from .schemas import VALIDADORES, INDICES


def main(reset=False):
    db = conectar()
    existentes = set(db.list_collection_names())
    for nome, validador in VALIDADORES.items():
        if nome in existentes and reset:
            db.drop_collection(nome)
            existentes.discard(nome)
        if nome in existentes:
            db.command("collMod", nome, validator=validador, validationLevel="strict", validationAction="error")
        else:
            db.create_collection(nome, validator=validador, validationLevel="strict", validationAction="error")
        for campos, opcoes in INDICES.get(nome, []):
            db[nome].create_index(campos, **opcoes)
        print(f"ok  {nome}")


if __name__ == "__main__":
    main(reset="--reset" in sys.argv)
