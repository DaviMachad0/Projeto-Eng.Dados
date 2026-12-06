# Trabalho Prático de Engenharia de Dados – Partes 1 e 2

CRUD em Python sobre o esquema `universidade`, com PostgreSQL (AWS RDS) e MongoDB (AWS EC2).

| Pasta | Conteúdo |
|---|---|
| `parte1_postgres/` | **Parte 1** - CRUD relacional (usuario, professor, leciona, turma) |
| `parte2_mongodb/` | **Parte 2** - criação das coleções (validadores e índices), migração do PostgreSQL e CRUD (usuarios, estudantes, vinculos, cursos) |
| `parte3_apacheHop/` | **Parte 3** - arquivos do Apache Hop (pipelines e workflow)
| `db/init/` | Scripts SQL para criar e popular o banco relacional |

## Pré-requisitos
- Python 3.10+
- Um PostgreSQL no RDS e um MongoDB na EC2, acessíveis pela rede

## Configuração
```bash
python -m venv .venv
source .venv/bin/activate        # Windows (PowerShell): .venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env             # Windows: copy .env.example .env
```
Preencha o `.env` com o endpoint/credenciais do RDS e o IP/credenciais da EC2.

## Banco relacional (PostgreSQL)
Crie o banco `universidade_db` no RDS e execute, nesta ordem (por exemplo, no pgAdmin):
1. `db/init/01-universidade.sql` – cria o esquema `universidade` e insere os dados;
2. `db/init/02-ajusta-sequences.sql` – alinha as sequences (o script do passo 1 insere ids explícitos; sem este ajuste, o primeiro INSERT de turma sem id gera chave duplicada).

## Parte 1 - CRUD relacional
```bash
python -m parte1_postgres.main
```
Menu interativo: escolha a tabela (usuario, professor, turma, leciona) e a operação (inserir, listar, ler um, atualizar, remover). Após cada operação o programa mostra a linha afetada.

## Parte 2 - MongoDB
```bash
python -m parte2_mongodb.setup_colecoes --reset    # cria as 12 coleções, com validadores e índices
python -m parte2_mongodb.migrar_postgres --reset   # copia os dados do PostgreSQL para o MongoDB
python -m parte2_mongodb.main                      # CRUD: usuarios, estudantes, vinculos, cursos
```
Mapeamento: as 16 tabelas do esquema viram 12 coleções (vínculo fica embutido em `estudantes`; leciona, alocação e cursa ficam embutidos em `turmas`). O detalhamento está no relatório da Parte 2.

## Parte 3 - Apache Hop
Adicione os arquivos da pasta em um enviroment do Apache Hop e configure as variáveis do LEIA-ME.txt

## Observações
- A integridade referencial no MongoDB é verificada pela aplicação (`parte2_mongodb/crud.py`), replicando os `ON DELETE` do esquema relacional.
- As credenciais ficam apenas no `.env`, que não é versionado.
