# CLAUDE.md — integration_service

Guia de boas práticas deste repositório. Documento **normativo**: descreve como o código
*deve* ser escrito. Foco em **arquitetura** e **padrão de projeto**.

## 0. Premissa

Este é um **projeto novo** Toda decisão de arquitetura é tomada com base nas
boas práticas atuais de FastAPI — sem herdar padrões, nomes ou restrições de qualquer
projeto anterior. Ao propor ou escrever código, **não** referencie sistemas antigos: assuma
a folha em branco.

## 1. O que é o projeto

Serviço de integração (middleware/hub) em **FastAPI**. Centraliza e orquestra a comunicação
com sistemas externos via REST/SOAP, expondo uma API própria versionada.

## 2. Stack e ferramentas

| Item | Escolha |
|------|---------|
| Runtime | Python **3.14** (`.python-version`) |
| Framework | FastAPI (`fastapi[standard]`) |
| Gerenciador de pacotes | **uv** (`uv.lock` versionado) |
| Servidor ASGI | uvicorn (via `fastapi[standard]`) |

**Sempre use `uv`** — nunca `pip`/`python` diretos:

```bash
uv sync                         # instala deps a partir do uv.lock
uv add <pacote>                 # adiciona dep de runtime
uv add --dev <pacote>           # adiciona dep de desenvolvimento
uv run <comando>                # roda dentro do ambiente do projeto
uv run fastapi dev app/main.py  # servidor de desenvolvimento (hot reload)
```

Toda dependência nova entra via `uv add` (atualiza `pyproject.toml` + `uv.lock`); ambos os
arquivos são commitados juntos.

## 3. Arquitetura

Arquitetura em **camadas**, organizada por **domínio/feature** (não por tipo técnico). Cada
domínio é um pacote autocontido com seus próprios `router`, `schemas`, `models`, `service`,
`dependencies` e `exceptions`.

```
app/
  main.py                # cria o FastAPI(), inclui routers, monta middleware/lifespan
  config.py              # Settings via pydantic-settings (lê env)
  database.py            # engine / session / Base
  dependencies.py        # dependências compartilhadas (get_db, auth, ...)
  exceptions.py          # exceções base + exception handlers
  domains/
    <dominio>/
      router.py          # APIRouter — só HTTP: rota, status, resposta
      schemas.py         # Pydantic (contrato de entrada/saída da API)
      models.py          # modelos de persistência (ORM)
      service.py         # regra de negócio (não conhece HTTP)
      dependencies.py    # dependências específicas do domínio
      exceptions.py      # exceções específicas do domínio
  integrations/          # adapters de sistemas externos (um por integração)
    base.py              # interface/Protocol comum do adapter
    <integracao>/
tests/
  conftest.py            # fixtures (client, db, overrides de dependência)
  domains/<dominio>/
    test_router.py
    test_service.py
```

### Regras de camada

- **router** → traduz HTTP ↔ domínio. Só cuida de rota, status code e serialização.
  Nenhuma regra de negócio, nenhuma query direta aqui.
- **service** → concentra **toda** a regra de negócio. Recebe a session e dependências por
  parâmetro e **não importa nada de FastAPI** (mantém o núcleo testável e desacoplado).
- **schemas** (Pydantic) descrevem o contrato da API; **models** descrevem a persistência.
  São coisas distintas — nunca exponha um model de banco direto na resposta.
- **integrations/** → cada sistema externo é um **adapter** que implementa uma interface
  comum (`base.py`). O acoplamento ao provedor externo fica isolado no adapter; o service
  depende da abstração, não do provedor concreto.

### Fluxo de uma requisição

```
HTTP → router → (valida via schema) → service → models / integração externa
                                        │
                     ← schema de resposta ┘
```

## 4. Convenções de código

- **Async por padrão**: rotas e I/O (HTTP externo, banco) usam `async def`. Use `def`
  síncrono apenas quando a operação for realmente bloqueante e sem alternativa async.
- **Type hints obrigatórios** em assinaturas públicas — FastAPI/Pydantic dependem delas.
- **Injeção de dependência** via `Depends` para session, auth, config e clientes externos —
  nunca instancie globais dentro do handler.
- **Pydantic v2** para validação, feita na borda (schema), não espalhada pelo service.
- **Config** via `pydantic-settings` lendo variáveis de ambiente. Nenhum segredo hardcoded
  ou versionado; `.env` fica fora do git.
- **Erros** via exceções de domínio + `exception_handler`, retornando status HTTP adequado.
  Sem `exit`/`print` para controle de fluxo.
- **Logging** estruturado com o módulo `logging`; nada de `print` em código de aplicação.
- **API versionada** sob `/v1`. Rotas em `snake_case`, nomes claros e consistentes.
- Formatação/lint com **ruff**: `uv run ruff format .` e `uv run ruff check .`.

## 5. Testes (padrão FastAPI)

Ferramentas: **pytest** + **httpx** (`AsyncClient`/`ASGITransport`) + **pytest-asyncio**.

```bash
uv add --dev pytest pytest-asyncio httpx
uv run pytest              # roda tudo
uv run pytest -q           # resumido
uv run pytest tests/domains/<dominio>/test_service.py::test_x   # um teste
```

Convenções:

- Arquivos `test_*.py`, funções `test_*`; diretório de testes espelha `app/`.
- **Isolar dependências externas** com `app.dependency_overrides` (banco de teste, cliente
  HTTP fake). Nenhuma chamada real a sistema externo nos testes.
- **Banco**: SQLite em memória ou banco de teste transacional; cada teste roda em transação
  com rollback (fixture).
- **Fixtures em `conftest.py`**: `client` (AsyncClient sobre a app), `db_session`, overrides
  de auth. Reaproveite; não recrie a app a cada teste.
- Teste **service** com unit tests (sem HTTP) e **router** com testes de integração via
  client. Regra de negócio nova exige teste; bug corrigido entra com teste de regressão.
- Marque testes async com `@pytest.mark.asyncio` (ou `asyncio_mode = auto` na config).

Exemplo de fixture de client assíncrono:

```python
# tests/conftest.py
import pytest
from httpx import ASGITransport, AsyncClient
from app.main import app

@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c
```

## 6. Comandos do dia a dia

```bash
uv sync                              # preparar ambiente
uv run fastapi dev app/main.py       # rodar em dev (hot reload, docs em /docs)
uv run pytest                        # testes
uv run ruff check . && uv run ruff format --check .   # lint + format
```

## 7. Git

- Branch principal: `main`. Trabalhe em branch; não commite direto em `main`.
- `pyproject.toml` + `uv.lock` sempre juntos no mesmo commit.
- Não versione `.venv`, `__pycache__`, segredos nem `.env`.
