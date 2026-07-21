# integration_service

Servico de integracao (middleware/hub) em FastAPI. Centraliza e orquestra a comunicacao com
sistemas externos via REST/SOAP, expondo uma API propria versionada.

As convencoes de arquitetura e codigo estao no `CLAUDE.md`. As regras de negocio estao no
`spec.md`.

## Stack

- Python 3.14
- FastAPI (`fastapi[standard]`)
- uv (gerenciador de pacotes)
- SQLAlchemy async + SQLite (aiosqlite)

## Pre-requisitos

- Python 3.14
- uv instalado

## Configuracao

Copie o arquivo de exemplo e ajuste se necessario:

```bash
cp .env.example .env
```

Variaveis disponiveis:

- `DATABASE_URL`: URL de conexao do banco (SQLAlchemy async).

O banco padrao e SQLite. Com `sqlite+aiosqlite:///./data/integration_service.db`, o arquivo e
criado no diretorio `data/` relativo a raiz do projeto. O diretorio precisa existir antes de
subir a aplicacao:

```bash
mkdir -p data
```

## Instalacao

```bash
uv sync
```

## Como rodar

Ambiente de desenvolvimento (com hot reload):

```bash
uv run fastapi dev app/main.py
```

Ambiente de producao (sem reload):

```bash
uv run fastapi run app/main.py
```

Por padrao a aplicacao sobe em http://127.0.0.1:8000.

Endpoints uteis:

- Health check: http://127.0.0.1:8000/api/v1/health
- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc

Verificacao rapida do health check:

```bash
curl http://127.0.0.1:8000/api/v1/health
```

Resposta esperada:

```json
{"status": "ok", "database": "ok"}
```

## Testes

```bash
uv run pytest
```

## Estrutura do projeto

```
app/
  main.py                cria o FastAPI, inclui routers
  config.py              Settings via pydantic-settings (le env)
  database.py            engine async, sessao, Base
  domains/
    health/
      router.py          rotas HTTP
      schemas.py         contratos Pydantic
      service.py         regra de negocio
tests/
  conftest.py            fixtures (client, db)
  domains/health/
```
