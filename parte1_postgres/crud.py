"""CRUD genérico para as tabelas usuario, professor, leciona e turma."""
from psycopg import sql
from psycopg import Error as PgError

# pk: chave primária | insert: colunas informadas no INSERT | update: colunas alteráveis
# arrays: colunas do tipo VARCHAR[] (digitadas separadas por vírgula)
TABELAS = {
    "usuario": {
        "pk": ["cpf"],
        "insert": ["cpf", "nome", "data_nascimento", "email", "telefone", "login", "senha"],
        "update": ["nome", "data_nascimento", "email", "telefone", "login", "senha"],
        "arrays": ["email", "telefone"],
    },
    "professor": {
        "pk": ["mat_professor"],
        "insert": ["mat_professor", "cpf", "departamento", "formacao",
                   "data_admissao", "tipo_jornada_trabalho", "salario"],
        "update": ["cpf", "departamento", "formacao", "data_admissao",
                   "tipo_jornada_trabalho", "salario"],
        "arrays": [],
    },
    "turma": {
        "pk": ["id_turma"],  # gerado pela sequence seq_turma
        "insert": ["cod_disc", "numero", "ano", "semestre"],
        "update": ["cod_disc", "numero", "ano", "semestre"],
        "arrays": [],
    },
    "leciona": {
        "pk": ["id_turma", "mat_professor"],
        "insert": ["id_turma", "mat_professor"],
        "update": ["id_turma", "mat_professor"],
        "arrays": [],
    },
}


def _ident(nome):
    return sql.Identifier(nome)


def _executar(conn, query, params=None):
    """Executa, faz commit e devolve (colunas, linhas). Em erro, faz rollback e relança."""
    try:
        with conn.cursor() as cur:
            cur.execute(query, params)
            cols = [d.name for d in cur.description] if cur.description else []
            linhas = cur.fetchall() if cur.description else []
        conn.commit()
        return cols, linhas
    except PgError:
        conn.rollback()
        raise


def inserir(conn, tabela, valores):
    cfg = TABELAS[tabela]
    q = sql.SQL("INSERT INTO {t} ({c}) VALUES ({p}) RETURNING *").format(
        t=_ident(tabela),
        c=sql.SQL(", ").join(map(_ident, cfg["insert"])),
        p=sql.SQL(", ").join(sql.Placeholder() * len(cfg["insert"])),
    )
    return _executar(conn, q, [valores[c] for c in cfg["insert"]])


def listar(conn, tabela):
    cfg = TABELAS[tabela]
    q = sql.SQL("SELECT * FROM {t} ORDER BY {o}").format(
        t=_ident(tabela), o=sql.SQL(", ").join(map(_ident, cfg["pk"])))
    return _executar(conn, q)


def _where(cfg):
    return sql.SQL(" AND ").join(
        sql.SQL("{} = {}").format(_ident(c), sql.Placeholder()) for c in cfg["pk"])


def ler(conn, tabela, chave):
    cfg = TABELAS[tabela]
    q = sql.SQL("SELECT * FROM {t} WHERE {w}").format(t=_ident(tabela), w=_where(cfg))
    return _executar(conn, q, [chave[c] for c in cfg["pk"]])


def atualizar(conn, tabela, chave, coluna, valor):
    cfg = TABELAS[tabela]
    if coluna not in cfg["update"]:
        raise ValueError(f"Coluna '{coluna}' não pode ser alterada em {tabela}.")
    q = sql.SQL("UPDATE {t} SET {c} = {p} WHERE {w} RETURNING *").format(
        t=_ident(tabela), c=_ident(coluna), p=sql.Placeholder(), w=_where(cfg))
    return _executar(conn, q, [valor] + [chave[c] for c in cfg["pk"]])


def remover(conn, tabela, chave):
    cfg = TABELAS[tabela]
    q = sql.SQL("DELETE FROM {t} WHERE {w} RETURNING *").format(
        t=_ident(tabela), w=_where(cfg))
    return _executar(conn, q, [chave[c] for c in cfg["pk"]])
