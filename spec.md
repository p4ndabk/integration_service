# spec.md — Regras de Negócio

Especificação funcional do **serviço de integração**. Descreve **o quê** o sistema faz (o
domínio e suas regras), independente de tecnologia. Decisões de **como** implementar seguem
o `CLAUDE.md`.

> Documento tecnologia-neutra. Onde o texto fala em "definição"/"lógica" de um comando ou
> conexão, isso é uma **configuração versionada** do sistema — não código arbitrário
> injetado em runtime.

---

## 1. Objetivo

Centralizar, configurar, versionar, enfileirar e executar **comandos** de comunicação com
**sistemas externos**, via protocolos como REST e SOAP/WSDL. O serviço atua como hub: expõe
uma API própria e traduz as requisições em chamadas aos sistemas externos, registrando o
resultado.

---

## 2. Glossário / conceitos de domínio

| Conceito | Papel |
|----------|-------|
| **Servidor externo** | Endpoint de um sistema externo: host, IP, porta, protocolo, URL/WSDL ou URI REST, credenciais e opções de encaminhamento (forward/tunnel). |
| **Protocolo / Versão de protocolo** | Protocolo de comunicação (REST, SOAP, …) e suas versões. |
| **Integração** | Agrupador lógico de comandos que compõem uma integração com um sistema externo. |
| **Fluxo, Ação, Tipo, Status, Linguagem** | Metadados que classificam e orquestram um comando. |
| **Comando** | Unidade central. Representa uma operação executável contra um sistema externo. |
| **Parâmetros / Parâmetros esperados** | Dados enviados ao comando e o contrato de dados que ele espera receber. |
| **Payload** | Corpo de dados associado à execução do comando. |
| **Conexão** | Definição de como abrir a comunicação com um servidor externo. |
| **Sessão de conexão** | Vínculo entre um comando e uma conexão de servidor, com nome e flag de habilitado. |
| **Fila / Fila em lote** | Estruturas de execução assíncrona de comandos, individual e em lote (massiva). |
| **Log de comando / Log de requisição** | Registro do resultado das execuções e das requisições. |

---

## 3. Entidades e relacionamentos

### Configuração
- **Servidor externo** — dados de acesso ao endpoint e opções de forward/tunnel.
- **Protocolo** e **Versão de protocolo**.
- **Integração** — agrupa comandos sob um identificador de integração.
- Metadados: **Fluxo**, **Ação**, **Tipo**, **Status**, **Linguagem**.

### Núcleo — Comando
Um **comando** possui:
- uma **definição** (a lógica da operação) e uma **definição de rollback** (desfazer);
- referências a **tipo**, **linguagem**, **versão**, **integração**, **ação**, **status** e **fluxo**;
- **retries** (número de tentativas);
- flag **enfileirado** (sim/não);
- flag **em lote / massivo** (sim/não);
- **parâmetros** e **parâmetros esperados**;
- **payload**.

### Ligação comando ↔ servidor ↔ sessão
- **Conexão** carrega a definição de como abrir a comunicação com o servidor externo.
- **Conexão de servidor** liga um servidor externo a uma conexão.
- **Sessão de conexão do comando** liga um comando a uma conexão de servidor, com um nome de
  conexão e uma flag de habilitado.

### Execução / fila / log
- **Fila de comando** — item de execução: a definição final montada, o rollback, status,
  retries, flag de lote, código HTTP de retorno e referência ao agrupador de lote.
- **Fila em lote** — agrupador de execução massiva.
- **Log de comando** e **Log de requisição** — resultados de execução e de requisições.

---

## 4. Regra de execução de um comando (ponta a ponta)

Ao executar um comando:

1. Recebe o **payload** da requisição.
2. Monta a **execução** combinando, na ordem: os dados do payload → a definição de
   **conexão** (abertura da comunicação com o servidor externo) → a **definição do comando**.
3. Persiste um item na **fila de comando** com a definição final montada, o rollback e o
   estado inicial.
4. **Executa** a operação contra o servidor externo, respeitando um **timeout** (padrão:
   300 segundos).
5. Registra a saída da execução em **log de comando**.

### Variações de fluxo

- **Enfileirado (e fluxo ≠ API)** → o comando apenas entra na fila; a execução não ocorre no
  momento da requisição e fica a cargo do consumidor da fila.
- **Em lote / massivo** → agrupa vários itens da fila e os executa em uma única operação.
- **Fluxo = API** → executa de forma **síncrona**, mesmo que o comando esteja marcado como
  enfileirado.
- **Forward / tunnel** → quando o servidor externo exige encaminhamento, a comunicação passa
  por um túnel antes de alcançar o destino.

### Resolução de conexão
A conexão efetiva de um comando é resolvida percorrendo o encadeamento:

```
sessão de conexão do comando → comando → conexão de servidor → conexão → servidor externo
```

trazendo a definição de conexão somada aos dados de acesso (host, credenciais, porta,
URL/WSDL, opções de forward/tunnel).

---

## 5. Fila e reprocessamento

### Consumo
- **Fila individual** → seleciona itens com `retries >= 1`, cujo status **não** seja
  *sucesso* nem *cancelado/finalizado*, e que **não** sejam de lote.
- **Fila em lote** → mesma regra, para itens marcados como massivos.

### Resultado da execução
- **Sucesso** → status vira *sucesso* e os retries são zerados (encerra o item).
- **Falha** → status vira *falha*, **decrementa** os retries e registra o código HTTP de
  retorno. O item volta a ser elegível enquanto `retries >= 1`.

---

## 6. Status de execução (fila)

| Status | Significado |
|--------|-------------|
| **Pendente / criado** | Item recém-criado, aguardando execução. |
| **Sucesso** | Execução concluída com êxito; **encerra** o item. |
| **Falha** | Execução falhou; **decrementa retries** e mantém elegível para reprocessamento enquanto houver tentativas. |
| **Cancelado / finalizado** | Excluído das buscas de fila; não é mais processado. |

Transições esperadas:

```
pendente → (executa) → sucesso        (fim)
pendente → (executa) → falha → (retries > 0) → pendente
                              → (retries == 0) → permanece em falha (esgotado)
qualquer  → cancelado/finalizado                (fim, fora da fila)
```

---

## 7. Provisionamento de integração (setup)

Ao provisionar uma integração, para **cada servidor externo × cada comando** da integração,
o sistema cria automaticamente:
- um registro de **conexão de servidor**;
- uma **sessão de conexão do comando** habilitada, com o nome de conexão definido.

---

## 8. Multi-tenant / configuração por parceiro

- O sistema opera em modelo **multi-tenant**: múltiplos parceiros/sistemas externos, cada um
  com sua própria configuração de acesso e, quando aplicável, seu próprio conjunto de dados.
- A configuração de acesso (endpoints, credenciais, protocolos) é **por parceiro** e vive em
  ambiente/segredos — nunca no código.

---

## 9. API (capacidades esperadas)

A API expõe, no mínimo:

- **Provisionamento e ciclo de vida de comandos**: criar/provisionar, clonar, resetar e
  disparar comandos; consultar comandos, sessões de conexão, servidores e suas conexões.
- **Consulta de fila e logs**: listar itens da fila (individual e em lote) e seus logs de
  execução.
- **Gestão da fila**: obter itens enfileirados (individuais e em lote) e disparar seu
  processamento.
- **CRUD das entidades de configuração** (servidores, protocolos, integrações, fluxos,
  ações, parâmetros, payloads, etc.), com busca filtrada.

Toda a API é **versionada** e autenticada.

---

## 10. Requisitos não-funcionais (guardrails)

Regras que o desenho da nova solução **deve** respeitar:

1. **Sem execução de código arbitrário em runtime.** A "definição" de comandos e conexões é
   configuração versionada e interpretada por um mecanismo controlado — não código de
   propósito geral montado e executado dinamicamente.
2. **Isolamento por integração.** Cada sistema externo é encapsulado por um adapter com
   interface comum; a regra de negócio depende da abstração, não do provedor concreto.
3. **Segurança de credenciais.** Segredos ficam em ambiente/vault, nunca versionados nem em
   texto claro.
4. **Fila confiável.** Reprocessamento com retries, backoff e visibilidade de falhas; sem
   condições de corrida em execução concorrente/em lote.
5. **Rastreabilidade.** Toda execução gera log consultável (entrada, saída, status, código de
   retorno).
6. **Sanitização de entrada.** Payloads e parâmetros são validados na borda antes de qualquer
   uso.
