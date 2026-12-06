"""Esquema do MongoDB: validadores $jsonSchema + índices de cada coleção.

Mapeamento das 16 tabelas do esquema `universidade` em 12 coleções:
  usuario -> usuarios            professor -> professores       departamento -> departamentos
  curso -> cursos                estudante (+ vinculo) -> estudantes (vinculos embutidos)
  projeto -> projetos            plano -> planos                disciplina -> disciplinas
  semestre -> semestres          sala -> salas                  horario -> horarios
  turma (+ leciona + alocacao + cursa) -> turmas (professores, alocacoes, matriculas embutidos)
"""
from pymongo import ASCENDING

STR = {"bsonType": "string"}
INT = {"bsonType": ["int", "long"]}
NUM = {"bsonType": ["int", "long", "double", "decimal"]}
DATA = {"bsonType": "date"}
MATRICULA = {"bsonType": "string", "maxLength": 7}
COD_DEPTO = {"bsonType": "string", "maxLength": 5}


def enum(*vals):
    return {"bsonType": "string", "enum": list(vals)}


def obj(required, props, extra=False):
    props = {"_id": {}, **props}  # _id sempre permitido (ObjectId automático quando não definido)
    return {"$jsonSchema": {"bsonType": "object", "required": required,
                            "properties": props, "additionalProperties": extra}}


# ------------------------------------------------------------------ validadores
VALIDADORES = {
    "usuarios": obj(["_id", "nome"], {
        "_id": INT,                                   # cpf NUMERIC(13) = chave primária
        "nome": {"bsonType": "string", "maxLength": 100},
        "data_nascimento": DATA,
        "emails": {"bsonType": "array", "items": STR},
        "telefones": {"bsonType": "array", "items": STR},
        "login": {"bsonType": "string", "maxLength": 45},
        "senha": {"bsonType": "string", "maxLength": 32},
    }),
    "professores": obj(["_id"], {
        "_id": MATRICULA,                             # mat_professor
        "cpf": INT,                                   # referência -> usuarios._id
        "departamento": COD_DEPTO,                    # referência -> departamentos._id
        "formacao": enum("Graduação", "Especialização", "Mestrado", "Doutorado"),
        "data_admissao": DATA,
        "tipo_jornada_trabalho": enum("20h", "40h", "DE"),
        "salario": NUM,
    }),
    "departamentos": obj(["_id", "nome"], {
        "_id": COD_DEPTO,                             # cod_depto
        "nome": {"bsonType": "string", "maxLength": 50},
        "chefe": MATRICULA,                           # referência -> professores._id
        "orcamento": {"bsonType": ["int", "long", "double", "decimal"], "minimum": 0, "exclusiveMinimum": True},
        "comissal": NUM,
    }),
    "cursos": obj(["_id", "nome", "turno"], {
        "_id": INT,                                   # idCurso (SERIAL)
        "nome": {"bsonType": "string", "maxLength": 100},
        "grau": enum("Bacharelado", "Licenciatura Plena"),
        "turno": enum("Matutino", "Vespertino", "Noturno", "Turno Indefinido"),
        "campus": {"bsonType": "string", "maxLength": 100},
        "nivel": enum("Graduação", "Mestrado", "Doutorado", "Lato"),
    }),
    "estudantes": obj(["_id"], {
        "_id": MATRICULA,                             # mat_estudante
        "cpf": INT,                                   # referência -> usuarios._id (único)
        "mc": NUM,
        "ano_ingresso": INT,
        "vinculos": {"bsonType": "array", "items": {  # tabela vinculo embutida
            "bsonType": "object",
            "required": ["id_vinculo"],
            "properties": {
                "id_vinculo": INT,
                "curso": INT,                         # referência -> cursos._id
                "data_entrada": DATA,
                "status": enum("Ativo", "Cancelada", "Formando", "Graduado"),
                "data_saida": DATA,
            }, "additionalProperties": False}},
    }),
    "projetos": obj(["_id"], {"_id": INT, "descricao": STR}),
    "planos": obj(["id_projeto", "mat_estudante", "ano"], {
        "id_projeto": INT,                            # referência -> projetos._id
        "mat_professor": MATRICULA,                   # referência -> professores._id
        "mat_estudante": MATRICULA,                   # referência -> estudantes._id
        "ano": INT,
    }),
    "disciplinas": obj(["_id", "nome"], {
        "_id": {"bsonType": "string", "maxLength": 8},  # cod_disc
        "nome": {"bsonType": "string", "maxLength": 40},
        "pre_req": {"bsonType": "string", "maxLength": 8},
        "creditos": {"bsonType": ["int", "long"], "minimum": 1, "maximum": 11},
        "depto_responsavel": COD_DEPTO,
    }),
    "semestres": obj(["ano", "semestre"], {
        "ano": INT, "semestre": INT, "data_inicio": DATA, "data_fim": DATA}),
    "salas": obj(["_id"], {"_id": INT, "descricao": STR}),
    "horarios": obj(["_id", "dia", "slot"], {
        "_id": INT, "dia": {"bsonType": "string", "maxLength": 15}, "slot": INT}),
    "turmas": obj(["_id", "cod_disc"], {
        "_id": INT,                                   # id_turma
        "cod_disc": {"bsonType": "string", "maxLength": 8},  # referência -> disciplinas._id
        "numero": INT, "ano": INT, "semestre": INT,   # referência -> semestres (ano, semestre)
        "professores": {"bsonType": "array",          # tabela leciona embutida
                        "items": MATRICULA},          # cada item referencia professores._id
        "alocacoes": {"bsonType": "array", "items": { # tabela alocacao embutida
            "bsonType": "object", "required": ["id_horario"],
            "properties": {"id_horario": INT, "id_sala": INT},
            "additionalProperties": False}},
        "matriculas": {"bsonType": "array", "items": {  # tabela cursa embutida
            "bsonType": "object", "required": ["mat_estudante"],
            "properties": {"mat_estudante": MATRICULA, "nota": NUM},
            "additionalProperties": False}},
    }),
}

# ------------------------------------------------------------------ índices
# (campos, opções). Garantem as restrições UNIQUE do relacional.
INDICES = {
    "usuarios": [([("login", ASCENDING)], {"unique": True, "partialFilterExpression": {"login": {"$type": "string"}}})],
    "professores": [([("cpf", ASCENDING)], {"unique": True, "partialFilterExpression": {"cpf": {"$type": ["int", "long"]}}})],
    "cursos": [([("nome", ASCENDING), ("turno", ASCENDING), ("campus", ASCENDING), ("nivel", ASCENDING)], {"unique": True})],
    "estudantes": [([("cpf", ASCENDING)], {"unique": True, "partialFilterExpression": {"cpf": {"$type": ["int", "long"]}}}),
                   ([("vinculos.id_vinculo", ASCENDING)], {"unique": True, "partialFilterExpression": {"vinculos.id_vinculo": {"$type": ["int", "long"]}}})],
    "planos": [([("mat_estudante", ASCENDING), ("ano", ASCENDING)], {"unique": True})],
    "semestres": [([("ano", ASCENDING), ("semestre", ASCENDING)], {"unique": True})],
    "turmas": [([("cod_disc", ASCENDING), ("numero", ASCENDING), ("semestre", ASCENDING), ("ano", ASCENDING)], {"unique": True}),
               ([("alocacoes.id_horario", ASCENDING), ("alocacoes.id_sala", ASCENDING)],
                {"unique": True, "partialFilterExpression": {"alocacoes.id_sala": {"$type": ["int", "long"]}}})],
}
