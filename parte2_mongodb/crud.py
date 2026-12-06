"""CRUD do MongoDB para usuarios, estudantes, vinculos (embutidos em estudantes) e cursos.

Como o MongoDB não tem chave estrangeira, a integridade referencial é feita aqui:
  - ao inserir/atualizar, verifica se o documento referenciado existe (equivale à FK);
  - ao remover, replica o ON DELETE do relacional (CASCADE / SET NULL).
"""


def _sem_nulos(d):
    return {k: v for k, v in d.items() if v is not None}


def _proximo_id(db, colecao):
    ultimo = db[colecao].find_one(sort=[("_id", -1)])
    return (ultimo["_id"] if ultimo else 0) + 1


def _proximo_id_vinculo(db):
    r = list(db.estudantes.aggregate([{"$unwind": "$vinculos"},
                                      {"$group": {"_id": None, "m": {"$max": "$vinculos.id_vinculo"}}}]))
    return (r[0]["m"] if r else 0) + 1


def _existe_ou_erro(db, colecao, _id, descricao):
    if _id is not None and db[colecao].count_documents({"_id": _id}, limit=1) == 0:
        raise ValueError(f"Violação de referência: {descricao} '{_id}' não existe.")


def _set_ou_unset(valor, caminho):
    return {"$set": {caminho: valor}} if valor is not None else {"$unset": {caminho: ""}}


def _atualizar(db, colecao, _id, campo, valor, permitidos):
    if campo not in permitidos:
        raise ValueError(f"Campo '{campo}' não pode ser alterado. Use: {', '.join(permitidos)}")
    r = db[colecao].update_one({"_id": _id}, _set_ou_unset(valor, campo))
    if r.matched_count == 0:
        raise LookupError(f"Documento '{_id}' não encontrado em {colecao}.")
    return db[colecao].find_one({"_id": _id})


# ============================================================ USUARIOS
CAMPOS_USUARIO = ["nome", "data_nascimento", "emails", "telefones", "login", "senha"]


def inserir_usuario(db, cpf, nome, data_nascimento=None, emails=None, telefones=None, login=None, senha=None):
    doc = _sem_nulos({"_id": cpf, "nome": nome, "data_nascimento": data_nascimento,
                      "emails": emails, "telefones": telefones, "login": login, "senha": senha})
    db.usuarios.insert_one(doc)
    return doc


def listar_usuarios(db):
    return list(db.usuarios.find().sort("_id", 1))


def ler_usuario(db, cpf):
    return db.usuarios.find_one({"_id": cpf})


def atualizar_usuario(db, cpf, campo, valor):
    return _atualizar(db, "usuarios", cpf, campo, valor, CAMPOS_USUARIO)


def remover_usuario(db, cpf):
    doc = db.usuarios.find_one_and_delete({"_id": cpf})
    if doc is None:
        raise LookupError(f"Usuário '{cpf}' não encontrado.")
    # ON DELETE SET NULL (professor.cpf e estudante.cpf)
    db.professores.update_many({"cpf": cpf}, {"$unset": {"cpf": ""}})
    db.estudantes.update_many({"cpf": cpf}, {"$unset": {"cpf": ""}})
    return doc


# ============================================================ ESTUDANTES
CAMPOS_ESTUDANTE = ["cpf", "mc", "ano_ingresso"]


def inserir_estudante(db, mat_estudante, cpf=None, mc=None, ano_ingresso=None):
    _existe_ou_erro(db, "usuarios", cpf, "usuário (cpf)")
    doc = _sem_nulos({"_id": mat_estudante, "cpf": cpf, "mc": mc, "ano_ingresso": ano_ingresso})
    db.estudantes.insert_one(doc)
    return doc


def listar_estudantes(db):
    return list(db.estudantes.find().sort("_id", 1))


def ler_estudante(db, mat_estudante):
    return db.estudantes.find_one({"_id": mat_estudante})


def atualizar_estudante(db, mat_estudante, campo, valor):
    if campo == "cpf":
        _existe_ou_erro(db, "usuarios", valor, "usuário (cpf)")
    return _atualizar(db, "estudantes", mat_estudante, campo, valor, CAMPOS_ESTUDANTE)


def remover_estudante(db, mat_estudante):
    doc = db.estudantes.find_one_and_delete({"_id": mat_estudante})
    if doc is None:
        raise LookupError(f"Estudante '{mat_estudante}' não encontrado.")
    # vinculos já foram embora junto (estavam embutidos no documento)
    # ON DELETE CASCADE de cursa: tira o aluno das turmas
    db.turmas.update_many({"matriculas.mat_estudante": mat_estudante},
                          {"$pull": {"matriculas": {"mat_estudante": mat_estudante}}})
    db.planos.delete_many({"mat_estudante": mat_estudante})
    return doc


# ============================================================ CURSOS
CAMPOS_CURSO = ["nome", "grau", "turno", "campus", "nivel"]


def inserir_curso(db, nome, turno, grau=None, campus=None, nivel=None):
    doc = _sem_nulos({"_id": _proximo_id(db, "cursos"), "nome": nome, "grau": grau,
                      "turno": turno, "campus": campus, "nivel": nivel})
    db.cursos.insert_one(doc)  # o índice único (nome, turno, campus, nivel) barra duplicatas
    return doc


def listar_cursos(db):
    return list(db.cursos.find().sort("_id", 1))


def ler_curso(db, id_curso):
    return db.cursos.find_one({"_id": id_curso})


def atualizar_curso(db, id_curso, campo, valor):
    return _atualizar(db, "cursos", id_curso, campo, valor, CAMPOS_CURSO)


def remover_curso(db, id_curso):
    doc = db.cursos.find_one({"_id": id_curso})
    if doc is None:
        raise LookupError(f"Curso '{id_curso}' não encontrado.")
    # ON DELETE SET NULL (vinculo.curso): limpa as referências antes de apagar o curso
    db.estudantes.update_many({"vinculos.curso": id_curso},
                              {"$unset": {"vinculos.$[v].curso": ""}},
                              array_filters=[{"v.curso": id_curso}])
    db.cursos.delete_one({"_id": id_curso})
    return doc


# ============================================================ VINCULOS (embutidos em estudantes)
CAMPOS_VINCULO = ["curso", "data_entrada", "status", "data_saida"]


def _achatar(estudante_mat, v):
    return {"mat_estudante": estudante_mat, **v}


def inserir_vinculo(db, mat_estudante, curso=None, data_entrada=None, status=None, data_saida=None):
    _existe_ou_erro(db, "estudantes", mat_estudante, "estudante")
    _existe_ou_erro(db, "cursos", curso, "curso")
    v = _sem_nulos({"id_vinculo": _proximo_id_vinculo(db), "curso": curso, "data_entrada": data_entrada,
                    "status": status, "data_saida": data_saida})
    db.estudantes.update_one({"_id": mat_estudante}, {"$push": {"vinculos": v}})
    return _achatar(mat_estudante, v)


def listar_vinculos(db):
    r = db.estudantes.aggregate([{"$unwind": "$vinculos"}, {"$sort": {"vinculos.id_vinculo": 1}}])
    return [_achatar(d["_id"], d["vinculos"]) for d in r]


def ler_vinculo(db, id_vinculo):
    for v in listar_vinculos(db):
        if v["id_vinculo"] == id_vinculo:
            return v
    return None


def atualizar_vinculo(db, id_vinculo, campo, valor):
    if campo not in CAMPOS_VINCULO:
        raise ValueError(f"Campo '{campo}' não pode ser alterado. Use: {', '.join(CAMPOS_VINCULO)}")
    if campo == "curso":
        _existe_ou_erro(db, "cursos", valor, "curso")
    r = db.estudantes.update_one({"vinculos.id_vinculo": id_vinculo},
                                 _set_ou_unset(valor, f"vinculos.$.{campo}"))
    if r.matched_count == 0:
        raise LookupError(f"Vínculo '{id_vinculo}' não encontrado.")
    return ler_vinculo(db, id_vinculo)


def remover_vinculo(db, id_vinculo):
    v = ler_vinculo(db, id_vinculo)
    if v is None:
        raise LookupError(f"Vínculo '{id_vinculo}' não encontrado.")
    db.estudantes.update_one({"vinculos.id_vinculo": id_vinculo},
                             {"$pull": {"vinculos": {"id_vinculo": id_vinculo}}})
    return v
