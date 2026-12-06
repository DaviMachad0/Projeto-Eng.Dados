"""Menu interativo do CRUD relacional (PostgreSQL). Execute: python -m parte1_postgres.main"""
from psycopg import Error as PgError

from .crud import TABELAS, inserir, listar, ler, atualizar, remover
from .db import conectar


def mostrar(titulo, colunas, linhas):
    print(f"\n=== {titulo} ===")
    if not linhas:
        print("(nenhuma linha)")
        return
    larg = [max(len(str(c)), *(len(str(l[i])) for l in linhas)) for i, c in enumerate(colunas)]
    print(" | ".join(str(c).ljust(larg[i]) for i, c in enumerate(colunas)))
    print("-+-".join("-" * w for w in larg))
    for l in linhas:
        print(" | ".join(str(v).ljust(larg[i]) for i, v in enumerate(l)))
    print(f"({len(linhas)} linha(s))")


def _converter(tabela, coluna, texto):
    texto = texto.strip()
    if texto == "":
        return None
    if coluna in TABELAS[tabela]["arrays"]:
        return [x.strip() for x in texto.split(",") if x.strip()]
    return texto


def pedir_valores(tabela, colunas):
    dicas = " (itens separados por vírgula)"
    return {c: _converter(tabela, c, input(
        f"  {c}{dicas if c in TABELAS[tabela]['arrays'] else ''}: ")) for c in colunas}


def pedir_chave(tabela):
    return {c: input(f"  {c}: ").strip() for c in TABELAS[tabela]["pk"]}


def submenu(conn, tabela):
    cfg = TABELAS[tabela]
    while True:
        print(f"\n--- {tabela.upper()} ---")
        print("1) Inserir  2) Listar  3) Ler um  4) Atualizar  5) Remover  0) Voltar")
        op = input("Opção: ").strip()
        try:
            if op == "1":
                if tabela == "turma":
                    print("  (id_turma é gerado automaticamente)")
                v = pedir_valores(tabela, cfg["insert"])
                c, l = inserir(conn, tabela, v)
                mostrar("INSERT executado -> linha criada", c, l)
            elif op == "2":
                c, l = listar(conn, tabela)
                mostrar(f"SELECT * FROM {tabela}", c, l)
            elif op == "3":
                c, l = ler(conn, tabela, pedir_chave(tabela))
                mostrar("SELECT por chave", c, l)
            elif op == "4":
                k = pedir_chave(tabela)
                print("  Colunas alteráveis:", ", ".join(cfg["update"]))
                col = input("  coluna: ").strip()
                val = _converter(tabela, col, input("  novo valor: "))
                c, l = atualizar(conn, tabela, k, col, val)
                mostrar("UPDATE executado -> linha após a alteração", c, l)
            elif op == "5":
                c, l = remover(conn, tabela, pedir_chave(tabela))
                mostrar("DELETE executado -> linha removida", c, l)
            elif op == "0":
                return
            else:
                print("Opção inválida.")
        except (PgError, ValueError) as e:
            print(f"\n[ERRO] {str(e).strip()}")


def main():
    with conectar() as conn:
        while True:
            print("\n===== CRUD RELACIONAL - universidade =====")
            nomes = list(TABELAS)
            for i, n in enumerate(nomes, 1):
                print(f"{i}) {n}")
            print("0) Sair")
            op = input("Tabela: ").strip()
            if op == "0":
                break
            if op.isdigit() and 1 <= int(op) <= len(nomes):
                submenu(conn, nomes[int(op) - 1])
            else:
                print("Opção inválida.")


if __name__ == "__main__":
    main()
