"""Menu interativo do CRUD MongoDB. Execute: python -m parte2_mongodb.main"""
import json
from datetime import datetime

from pymongo.errors import PyMongoError

from . import crud
from .db import conectar

INTEIROS = {"cpf", "ano_ingresso", "curso", "id_vinculo", "id_curso"}
DATAS = {"data_nascimento", "data_entrada", "data_saida"}
ARRAYS = {"emails", "telefones"}


def converter(campo, texto):
    texto = texto.strip()
    if texto == "":
        return None
    if campo in INTEIROS:
        return int(texto)
    if campo == "mc":
        return float(texto) if "." in texto else int(texto)
    if campo in DATAS:
        return datetime.strptime(texto, "%Y-%m-%d")
    if campo in ARRAYS:
        return [x.strip() for x in texto.split(",") if x.strip()]
    return texto


def pedir(campo, dica=""):
    return converter(campo, input(f"  {campo}{dica}: "))


def mostrar(titulo, resultado):
    print(f"\n=== {titulo} ===")
    if resultado is None or resultado == []:
        print("(nada encontrado)")
        return
    docs = resultado if isinstance(resultado, list) else [resultado]
    for d in docs:
        print(json.dumps(d, default=lambda o: o.strftime("%Y-%m-%d") if isinstance(o, datetime) else str(o),
                         ensure_ascii=False, indent=2))
    print(f"({len(docs)} documento(s))")


# entidade -> (campo-chave, campos do insert, campos alteráveis, nome das funções)
ENTIDADES = {
    "usuarios": ("cpf", ["cpf", "nome", "data_nascimento", "emails", "telefones", "login", "senha"],
                 crud.CAMPOS_USUARIO, "usuario", "usuarios"),
    "estudantes": ("mat_estudante", ["mat_estudante", "cpf", "mc", "ano_ingresso"],
                   crud.CAMPOS_ESTUDANTE, "estudante", "estudantes"),
    "vinculos": ("id_vinculo", ["mat_estudante", "curso", "data_entrada", "status", "data_saida"],
                 crud.CAMPOS_VINCULO, "vinculo", "vinculos"),
    "cursos": ("id_curso", ["nome", "turno", "grau", "campus", "nivel"],
               crud.CAMPOS_CURSO, "curso", "cursos"),
}


def submenu(db, entidade):
    chave, campos_ins, campos_upd, sing, plural = ENTIDADES[entidade]
    f = lambda prefixo, nome: getattr(crud, f"{prefixo}_{nome}")
    while True:
        print(f"\n--- {entidade.upper()} ---")
        print("1) Inserir  2) Listar  3) Ler um  4) Atualizar  5) Remover  0) Voltar")
        op = input("Opção: ").strip()
        try:
            if op == "1":
                if entidade in ("vinculos", "cursos"):
                    print("  (o id é gerado automaticamente)")
                vals = {c: pedir(c, " (separados por vírgula)" if c in ARRAYS else "") for c in campos_ins}
                if entidade == "vinculos" and vals["mat_estudante"] is None:
                    raise ValueError("mat_estudante é obrigatório.")
                args = [vals.pop(c) for c in (["cpf"] if entidade == "usuarios" else
                                              ["mat_estudante"] if entidade in ("estudantes", "vinculos") else [])]
                mostrar("INSERT executado -> documento criado", f("inserir", sing)(db, *args, **vals))
            elif op == "2":
                mostrar(f"find() em {plural}", f("listar", plural)(db))
            elif op == "3":
                mostrar("Leitura por chave", f("ler", sing)(db, pedir(chave)))
            elif op == "4":
                k = pedir(chave)
                print("  Campos alteráveis:", ", ".join(campos_upd))
                campo = input("  campo: ").strip()
                novo = converter(campo, input("  novo valor: "))
                mostrar("UPDATE executado -> documento após a alteração", f("atualizar", sing)(db, k, campo, novo))
            elif op == "5":
                mostrar("DELETE executado -> documento removido", f("remover", sing)(db, pedir(chave)))
            elif op == "0":
                return
            else:
                print("Opção inválida.")
        except (PyMongoError, ValueError, LookupError) as e:
            print(f"\n[ERRO] {e}")


def main():
    db = conectar()
    while True:
        print("\n===== CRUD MONGODB - universidade =====")
        nomes = list(ENTIDADES)
        for i, n in enumerate(nomes, 1):
            print(f"{i}) {n}")
        print("0) Sair")
        op = input("Coleção: ").strip()
        if op == "0":
            break
        if op.isdigit() and 1 <= int(op) <= len(nomes):
            submenu(db, nomes[int(op) - 1])
        else:
            print("Opção inválida.")


if __name__ == "__main__":
    main()
