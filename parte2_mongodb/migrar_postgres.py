"""Migra os dados do PostgreSQL (esquema universidade) para as coleções do MongoDB.

Execute: python -m parte2_mongodb.migrar_postgres [--reset]
Requer o .env com PG* (origem) e MONGO_URI/MONGO_DB (destino) e as coleções já criadas
por `python -m parte2_mongodb.setup_colecoes`.
"""
import sys
from datetime import date, datetime
from decimal import Decimal

from parte1_postgres.db import conectar as conectar_pg
from .db import conectar as conectar_mongo


def _val(v):
    """Converte tipos do Postgres para tipos aceitos pelo BSON."""
    if isinstance(v, Decimal):
        return int(v) if v == v.to_integral_value() else float(v)
    if isinstance(v, datetime):
        return v
    if isinstance(v, date):
        return datetime(v.year, v.month, v.day)
    if isinstance(v, list):
        return [_val(x) for x in v]
    return v


def limpa(doc):
    """Remove campos nulos (o validador $jsonSchema rejeita null; campo ausente = NULL)."""
    return {k: _val(v) for k, v in doc.items() if v is not None}


def consulta(cur, sql):
    cur.execute(sql)
    cols = [d.name for d in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def montar(cur):
    """Lê o Postgres e devolve {coleção: [documentos]}."""
    q = lambda sql: consulta(cur, sql)
    docs = {}

    docs["usuarios"] = [limpa({"_id": r["cpf"], "nome": r["nome"], "data_nascimento": r["data_nascimento"],
                               "emails": r["email"], "telefones": r["telefone"],
                               "login": r["login"], "senha": r["senha"]})
                        for r in q("SELECT * FROM universidade.usuario ORDER BY cpf")]

    docs["professores"] = [limpa({"_id": r["mat_professor"], "cpf": r["cpf"], "departamento": r["departamento"],
                                  "formacao": r["formacao"], "data_admissao": r["data_admissao"],
                                  "tipo_jornada_trabalho": r["tipo_jornada_trabalho"], "salario": r["salario"]})
                           for r in q("SELECT * FROM universidade.professor ORDER BY mat_professor")]

    docs["departamentos"] = [limpa({"_id": r["cod_depto"], "nome": r["nome"], "chefe": r["chefe"],
                                    "orcamento": r["orcamento"], "comissal": r["comissal"]})
                             for r in q("SELECT * FROM universidade.departamento ORDER BY cod_depto")]

    docs["cursos"] = [limpa({"_id": r["idcurso"], "nome": r["nome"], "grau": r["grau"], "turno": r["turno"],
                             "campus": r["campus"], "nivel": r["nivel"]})
                      for r in q("SELECT * FROM universidade.curso ORDER BY idcurso")]

    # estudante + vinculo (embutido)
    vinc = {}
    for r in q("SELECT * FROM universidade.vinculo ORDER BY idvinculo"):
        vinc.setdefault(r["mat_estudante"], []).append(limpa({
            "id_vinculo": r["idvinculo"], "curso": r["curso"], "data_entrada": r["data_entrada"],
            "status": r["status"], "data_saida": r["data_saida"]}))
    docs["estudantes"] = []
    for r in q("SELECT * FROM universidade.estudante ORDER BY mat_estudante"):
        d = limpa({"_id": r["mat_estudante"], "cpf": r["cpf"], "mc": r["mc"], "ano_ingresso": r["ano_ingresso"]})
        if r["mat_estudante"] in vinc:
            d["vinculos"] = vinc[r["mat_estudante"]]
        docs["estudantes"].append(d)

    docs["projetos"] = [limpa({"_id": r["id_projeto"], "descricao": r["descricao"]})
                        for r in q("SELECT * FROM universidade.projeto ORDER BY id_projeto")]

    docs["planos"] = [limpa(r) for r in q("SELECT * FROM universidade.plano ORDER BY mat_estudante, ano")]

    docs["disciplinas"] = [limpa({"_id": r["cod_disc"], "nome": r["nome"], "pre_req": r["pre_req"],
                                  "creditos": r["creditos"], "depto_responsavel": r["depto_responsavel"]})
                           for r in q("SELECT * FROM universidade.disciplina ORDER BY cod_disc")]

    docs["semestres"] = [limpa({"ano": r["ano"], "semestre": r["semestre"],
                                "data_inicio": r["data_inicio"], "data_fim": r["data_fom"]})  # data_fom (typo) -> data_fim
                         for r in q("SELECT * FROM universidade.semestre ORDER BY ano, semestre")]

    docs["salas"] = [limpa({"_id": r["id_sala"], "descricao": r["descricao"]})
                     for r in q("SELECT * FROM universidade.sala ORDER BY id_sala")]

    docs["horarios"] = [limpa({"_id": r["id_horario"], "dia": r["dia"], "slot": r["slot"]})
                        for r in q("SELECT * FROM universidade.horario ORDER BY id_horario")]

    # turma + leciona + alocacao + cursa (embutidos)
    prof, aloc, matr = {}, {}, {}
    for r in q("SELECT * FROM universidade.leciona ORDER BY id_turma, mat_professor"):
        prof.setdefault(r["id_turma"], []).append(r["mat_professor"])
    for r in q("SELECT * FROM universidade.alocacao ORDER BY id_turma, id_horario"):
        aloc.setdefault(r["id_turma"], []).append(limpa({"id_horario": r["id_horario"], "id_sala": r["id_sala"]}))
    for r in q("SELECT * FROM universidade.cursa ORDER BY id_turma, mat_estudante"):
        matr.setdefault(r["id_turma"], []).append(limpa({"mat_estudante": r["mat_estudante"], "nota": r["nota"]}))
    docs["turmas"] = []
    for r in q("SELECT * FROM universidade.turma ORDER BY id_turma"):
        d = limpa({"_id": r["id_turma"], "cod_disc": r["cod_disc"], "numero": r["numero"],
                   "ano": r["ano"], "semestre": r["semestre"]})
        d["professores"] = prof.get(r["id_turma"], [])
        d["alocacoes"] = aloc.get(r["id_turma"], [])
        d["matriculas"] = matr.get(r["id_turma"], [])
        docs["turmas"].append(d)
    return docs


def main(reset=False, db=None):
    db = db if db is not None else conectar_mongo()
    with conectar_pg() as conn, conn.cursor() as cur:
        docs = montar(cur)
    for nome, lista in docs.items():
        if reset:
            db[nome].delete_many({})
        if lista:
            db[nome].insert_many(lista)
        print(f"{nome:14s} {len(lista):4d} documento(s) inseridos | no banco: {db[nome].count_documents({})}")


if __name__ == "__main__":
    main(reset="--reset" in sys.argv)
