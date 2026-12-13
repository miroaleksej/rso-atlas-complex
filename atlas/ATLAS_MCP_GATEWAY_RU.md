# Atlas MCP Gateway — интеграция Φ-Compiler / ScienceAtlas с ChatGPT и Codex

В действующем Math-Only профиле ChatGPT может выбрать калиброванное действие из `action_frontier` по `external_selected_action_id` и `external_frozen_digest`. Это не замена протоколу `expected_action_frontier_digest`, который используется для математических операторов `atlas_research`. Смешивать эти два уровня заморозки нельзя. Обе схемы проверяют наличие выбранного действия в неизменном исходном фронтире; исследовательская квитанция сохраняется в одном портфеле и не выдаётся за независимое WORLD-подтверждение. `run_universal_observational_cycle` не вызывает удалённый нейроэмулятор.


## 1. Назначение

`interfaces/atlas_mcp_gateway.py` — тонкий интерфейс Model Context Protocol (MCP) поверх существующего Atlas. Он **не содержит научных алгоритмов** и не создаёт второй research solver.

Архитектурная граница:

```text
ChatGPT / Codex / MCP client
        |
        v
Atlas MCP Gateway
        |
        v
LawSpaceAPI
        |
        v
ScientificResearchCycleOwner
        |
        +--> AdaptiveResearchKernelOwner
        +--> MathematicalInventionKernel
        +--> PersistentResearchPortfolioOwner
        +--> ScientificVerificationCore и другие существующие научные органы
```

Рождение координат, математические методы, выбор экспериментов, научное продвижение и WORLD-аттестация остаются полномочиями исходных владельцев. Подтверждённое вычисление привязывается к кандидату объектом `ScientificComputationReceipt`; запись в исследовательскую память и журнал проводится одной CAS-транзакцией. Самостоятельно хешированное сообщение WORLD не даёт научной аттестации.

## 2. Что включено в чистый дистрибутив

В ZIP нет `.venv`, установленного `site-packages`, `.git`, Python cache, `.DS_Store`, `__MACOSX` и сгенерированного installation metadata `*.egg-info`.

Сторонние Python-библиотеки **не упакованы**. Они устанавливаются отдельно в окружение исполнения.

В действующем профиле `MATH_ONLY_EXTERNAL_CHATGPT` встроенное расширение `scienceatlas_ai` и нейронный эмулятор намеренно **не входят** в поставку. Их отсутствие не считается дефектом. Исторические документы о прежнем полном выпуске остаются архивным свидетельством, но не описывают активную архитектуру.

## 3. Установка окружения

Минимально:

```bash
python -m venv .venv
source .venv/bin/activate            # Linux/macOS
# .venv\Scripts\activate             # Windows

python -m pip install --upgrade pip
python -m pip install -e .
python -m pip install -e ".[mcp]"
# эквивалентно для одного SDK: python -m pip install "mcp>=2.2,<3"
```

`mcp` — официальный Python SDK Model Context Protocol. В `pyproject.toml` он закреплён как optional dependency `mcp>=2.2,<3`; сам SDK намеренно не включён в архив.

## 4. Локальная проверка Atlas без MCP SDK

Сам gateway импортирует MCP лениво. Поэтому ядро и bridge можно проверять без установленного SDK:

```bash
python -B - <<'PY'
from interfaces.atlas_mcp_gateway import AtlasMCPBridge

bridge = AtlasMCPBridge()
print(bridge.system_status())
print(bridge.search_knowledge("temperature energy", limit=5))
print(bridge.research(
    "исследовать неизвестную зависимость температуры и энергии",
    detail_level="summary",
))
PY
```

`atlas_research` запускает настоящий `LawSpaceAPI.run_autonomous_research()`, а не отдельную имитацию.


## Непрерывность научного состояния и строгая запись

Для математического ядра Atlas Next используется **тот же** `PersistentResearchPortfolioOwner`: нет второй памяти, нет второго решателя. Текущая версия шлюза `2.2.0` сообщает текущее состояние как `scientific_state` внутри `atlas_system_status`.

`revision_token` — проверяемая ревизия для запроса с изменением состояния. Для пустой памяти это `ATLAS_EMPTY_PORTFOLIO`. `event_head` — последний научный переход, `event_count` — число записанных исследовательских событий. Все события имеют scope `RESEARCH_LOCAL_NOT_A_THEOREM` и не дают право на научную канонизацию.

```python
from interfaces.atlas_mcp_gateway import AtlasMCPBridge
bridge = AtlasMCPBridge()
revision = bridge.system_status()["scientific_state"]["revision_token"]
receipt = bridge.research(
    "Find exact finite oscillator invariants",
    dynamics_specification={
        "kind": "polynomial_flow",
        "coordinates": ["x", "y"],
        "evolution": {"x": "y", "y": "-x"},
    },
    research_budget=8,
    commit_resident_state=True,
    expected_portfolio_digest=revision,
    idempotency_key="oscillator-session-001",
)
assert receipt["scientific_state_transition"]["after"]["replay"]["replay_verified"]
```

При повторном вызове с тем же запросом и ключом будет `RESEARCH_PORTFOLIO_ALREADY_COMMITTED`, новое вычисление не производится. Несовпавшая ревизия возвращает `STALE_SCIENTIFIC_STATE_EXPECTED_DIGEST`; ключ с другим запросом отвергается. Разрешение на запись по-прежнему должно соответствовать правам MCP-клиента.

При использовании замороженных математических действий передайте существующим `dynamics_specification` значения `external_selected_action_id` и `expected_action_frontier_digest`. Эти параметры НЕ создают скрытую AI-систему и не подменяют точный математический исполнитель. Распространение гарантий идемпотентности на неатомарные внешние эксперименты **не квалифицировано**.

Проверка `PersistentResearchPortfolioOwner.verify_replay()` реконструирует состояние из проверяемой цепочки. Legacy-снимок без журнала имеет статус `LEGACY_PROVENANCE_INCOMPLETE` до первой корректной миграции. Запись через MCP осуществляется в файлы `PHI_STATE_DIR`, а не в запечатанное дерево релиза.

### Типизированная математическая квитанция и единая память

Исследовательский ответ из математического `ScientificResearchCycleOwner` содержит `scientific_computation`: неизменяемую ссылку на полный результат `MathematicalInventionKernel`, его `native_receipt_digest`, `candidate_digest`, `open_obligations_digest`, замороженный фронтир и выбранное извне действие. Сами полные выводы возвращаются в `detail_level=full`, без подмены оригинальной квитанции сокращённой MCP-проекцией.

При `commit_resident_state=True` объект `scientific_computation` и соответствующий математический кандидат фиксируются одной транзакцией в `PersistentResearchPortfolioOwner`; `atlas_system_status` возвращает `scientific_computation_count` и текущую ревизию. Подделка доказательного статуса блокируется в авторитетном `commit`. Запись результата не объявляет независимо проверенным ни WORLD-измерение, ни бесконечномерное PDE-доказательство.

### Экспериментальный источник и восстановление после сбоя

`AtlasMCPBridge.scientific_state` читает тот же внешний источник `phi_long_horizon_session`, который потребляет `PersistentResearchPortfolioOwner`. Поля `experimental_outbox_count`, `experimental_outbox_pending_count` и `experimental_outbox_is_world_attestation=false` показывают, какие исходные сообщения ещё не приняты атомарным журналом. Отсутствие новых сообщений не выдаётся за отрицательный научный результат.

И математический импорт, и общий `ScientificResearchCycleOwner` используют общую нормализацию исходной квитанции `ScientificWorldReport`, а не две конкурирующие реализации. Запись кандидата, вычисления и ранее сформированного экспериментального сообщения может образовать **одно событие**. Если внешнее экспериментальное измерение сохранено, но следующий исследовательский commit не состоялся, сообщение остаётся в append-only outbox и повторяется в следующем цикле. Распределённой транзакции двух файлов нет; независимая криптографическая WORLD-аттестация по-прежнему принадлежит `ScientificVerificationCore`.

В публичном `LawSpaceAPI` отключённые нейронные API-методы удалены, а активный `get_phi_runtime_startup_diagnostic()` должен возвращать `PASS_STARTUP_HEALTH`. Математические владельцы не подменяются нейронными заглушками. Отдельные исторические экспериментальные программы, которым требуется отключённый внутренний ИИ, не входят в квалифицированный Math-Only профиль.

## 5. MCP tools

Gateway публикует только четыре целевых инструмента.

### `atlas_system_status`

Read-only. Возвращает состояние релиза, integration layer и authoritative research kernel.

### `atlas_search_knowledge`

Read-only. Ищет существующие scientific entities Atlas через текущий `LawSpaceAPI.search_entities()`.

### `atlas_research`

Read-only относительно Resident state. Вызывает:

```text
LawSpaceAPI.run_autonomous_research(
    commit_resident_state=False
)
```

Это основной инструмент исследования.

### Универсальная formal-verification ветка внутри тех же tools

`atlas_research` и `atlas_research_and_learn` не получили отдельных математических tools. Вместо этого те же четыре внешних инструмента принимают необязательные поля:

```text
proof_artifact
formal_kernel_target = LEAN | COQ | ISABELLE
formal_kernel_attestation
counterexample_search_specs
```

Если `proof_artifact` передан, authoritative `AdaptiveResearchKernelOwner` внутри Atlas выполняет общую цепочку:

```text
FROZEN CLAIM
  -> DEPENDENCY DAG
  -> LEMMA GATES
  -> COUNTEREXAMPLE REGIONS
  -> PROOF OBLIGATIONS
  -> FORMAL KERNEL HANDOFF
```

Эта ветка не привязана к Navier–Stokes или конкретной математической области. Dependency graph сам по себе не считается доказательством; непроверенная лемма остаётся proof obligation; отсутствие контрпримера в конечном неисчерпывающем поиске не доказывает бесконечное утверждение; успешный handoff не считается kernel verification без фактического запуска соответствующего proof kernel.

Подтверждённые **механизмы проверки**, но не истинность отдельных теорем, хранятся в общей `UNIVERSAL-PROOF-MECHANISM-MEMORY/1.0.0` и доступны всем domain plugins через единый Atlas core.

`formal_kernel_attestation` предназначен для внешнего replay receipt. Gateway не трактует его как локальный proof. Core проверяет pinned source/toolchain, theorem outcomes, axiom surface, replay digests и provenance; положительный результат имеет статус `EXTERNAL_FORMAL_ATTESTATION_ACCEPTED` при `locally_kernel_verified=false`. Тем самым ChatGPT/OpenAI может передать Atlas внешний формальный evidence, но не может присвоить ему локальную proof authority.

### `atlas_research_and_learn`

Тот же authoritative research owner, но с:

```text
commit_resident_state=True
```

Resident state сохраняется существующим ядром **вне sealed runtime tree**. Gateway не имеет отдельной памяти и не пишет scientific truth.

## 6. Почему tools не дробятся по внутренним owners

MCP surface намеренно не повторяет сотни методов `LawSpaceAPI`.

Неверная схема:

```text
ChatGPT -> birth_axis()
        -> invent_representation()
        -> choose_hypothesis()
        -> promote_law()
```

Она сделала бы внешнюю модель главным научным orchestrator.

Текущая схема:

```text
ChatGPT -> atlas_research(...)
              |
              v
     ScientificResearchCycleOwner
              |
              v
        existing Atlas
```

Снаружи передаётся исследовательская цель. Внутреннее решение о маршруте остаётся Atlas.

## 7. Запуск MCP

### stdio

```bash
python interfaces/atlas_mcp_gateway.py --transport stdio
```

Подходит для MCP host, который сам запускает локальный процесс.

### Streamable HTTP

```bash
python interfaces/atlas_mcp_gateway.py \
  --transport streamable-http \
  --host 127.0.0.1 \
  --port 8000 \
  --path /mcp
```

Endpoint:

```text
http://127.0.0.1:8000/mcp
```

Текущий шлюз версии 1.4.0 по умолчанию разрешает Streamable HTTP только на loopback (`127.0.0.1`, `localhost`, `::1`). Non-loopback bind без аутентификации блокируется. Флаг `--allow-nonloopback-http` допустим только за доверенным authenticated reverse proxy/tunnel. Для production необходимы HTTPS и server-side authentication/authorization на deployment boundary.

## 8. Проверка через MCP Inspector

После установки MCP SDK:

```bash
npx @modelcontextprotocol/inspector@latest
```

Подключить Streamable HTTP endpoint:

```text
http://127.0.0.1:8000/mcp
```

Проверить:

1. initialization;
2. наличие ровно четырёх Atlas tools;
3. read-only `atlas_system_status`;
4. `atlas_search_knowledge`;
5. `atlas_research` без изменения Resident state;
6. `atlas_research_and_learn` только с осознанным разрешением на сохранение опыта.

## 9. Подключение к ChatGPT Developer Mode

ChatGPT не подключается к локальному MCP напрямую. Для локального/приватного сервера предпочтителен OpenAI Secure MCP Tunnel; альтернативно нужен стабильный HTTPS deployment/tunnel. При использовании ngrok безопаснее явно переписать Host на локальный:

```bash
ngrok http 8000 --host-header=rewrite
```

В ChatGPT:

1. `Settings`;
2. `Security and login`;
3. включить `Developer mode`;
4. открыть `Plugins`;
5. добавить новый MCP/plugin connection;
6. указать HTTPS URL tunnel/deployment с окончанием `/mcp`.

Пример:

```text
https://<your-host>/mcp
```

После подключения выбирать Atlas plugin в новом чате.

## 10. Семантика state и безопасности ядра

`atlas_research` не commit-ит Resident state.

`atlas_research_and_learn` использует существующий механизм `ResidentCognitiveOrganism`. Само ядро проверяет, что mutable state не лежит внутри sealed runtime root. Стандартный внешний путь строится через `PHI_STATE_DIR`/XDG-compatible state location.

Gateway не имеет права:

- присваивать `ATLAS_NATIVE`;
- объявлять `ESTABLISHED_LAW`;
- объявлять мировой научный приоритет;
- обходить scientific promotion owner;
- выполнять неизвестные hardware actions;
- менять scientific owners или их алгоритмы.

## 11. Full vs summary response

По умолчанию `atlas_research*` возвращает ограниченное структурированное представление receipt:

```text
status
core_receipt_digest
semantic_typed_ir
competitive_set summary
information_gain status
selected experiment
representation invention status
primitive synthesis status
formal mathematical verification status / proof-obligation count
formal-kernel handoff status
counterexample-search summary
next_required_external_input
claim_boundary
```

Это предотвращает передачу в ChatGPT огромных внутренних receipts.

Если необходим полный core receipt:

```text
detail_level="full"
```

Полный receipt остаётся результатом самого Atlas; gateway только возвращает его без изменения.

## 12. Граница релиза

Базовый `RELEASE_MANIFEST.json` внутри исходного архива объявляет `0.15.29.0`, несмотря на имя исходного ZIP `15_24_0`.

До создания MCP-дистрибутива в исходном рабочем состоянии уже существовал post-seal delta:

- `source/lawspace/api.py`;
- `source/lawspace/long_horizon_scientific_cycle.py`;
- `source/lawspace/resident_cognitive.py`;
- новый `source/lawspace/experiment_execution.py`;
- новый `source/lawspace/measurement_adapters.py`;
- новый `evaluation/jhtdb_execution_adapter.py`;
- новый `evaluation/universal_experiment_qualification.py`.

Поэтому MCP-дистрибутив **не маскирует** это состояние как неизменённый старый seal. Полный список и SHA-256 зафиксирован в `DISTRIBUTION_MANIFEST.json`.

## 13. Проверки дистрибутива

При сборке выполняются:

- синтаксическая компиляция всех Python sources без создания `pyc`;
- импорт `LawSpaceAPI` и research contracts;
- read-only autonomous-research smoke;
- universal frozen-experiment qualification для уже присутствовавшего post-seal execution delta;
- MCP bridge smoke без SDK;
- проверка отсутствия `.venv`, `.git`, caches и installation metadata;
- SHA-256 inventory всех файлов чистого дистрибутива.

Дополнительно для gateway v1.2.0 проверено:

- повторный `atlas_research` с одинаковым запросом детерминирован по core receipt digest;
- при `commit_resident_state=False` файловое дерево дистрибутива не создаёт, не удаляет и не меняет файлов;
- при `commit_resident_state=True` и заданном `PHI_STATE_DIR` изменяется только внешний `resident_cognitive_state.json`, sealed tree остаётся неизменным;
- при штатном запуске gateway как script он устанавливает `sys.dont_write_bytecode=True` до импорта Atlas и не создаёт cache зависимостей; для module-import smoke используется `python -B`, чтобы не создавался cache самого gateway-модуля;
- read-only tools имеют явные `ToolAnnotations(read_only_hint=True, destructive_hint=False, idempotent_hint=True, open_world_hint=False)`;
- `atlas_research_and_learn` помечен как state-changing, non-destructive, non-idempotent, closed-world tool;
- сигнатуры `MCPServer`, `ToolAnnotations` и Streamable HTTP сверены с официальным MCP Python SDK v2 и документацией OpenAI от 2026-09-27.

Полный wire-level запуск с внешним SDK/Inspector в build sandbox не был выполнен: sandbox не имеет DNS-доступа к PyPI, поэтому внешняя библиотека `mcp` сознательно не была подмешана в clean archive. Это остаётся runtime qualification, а не скрытый PASS.

## 14. MCP/OpenAI safety metadata

OpenAI использует MCP tool annotations при выборе подтверждений и отображении риска. В Atlas они задаются явно и соответствуют реальному поведению:

| Tool | readOnly | destructive | idempotent | openWorld |
|---|---:|---:|---:|---:|
| `atlas_system_status` | true | false | true | false |
| `atlas_search_knowledge` | true | false | true | false |
| `atlas_research` | true | false | true | false |
| `atlas_research_and_learn` | false | false | false | false |

`openWorld=false` относится только к текущему gateway: он работает с локальным bounded Atlas corpus и не предоставляет публичный web-search. Если в будущем research owner получит реальный open-web/tool access, annotation должна быть пересмотрена на уровне gateway metadata без изменения научного ядра.

## 15. Официальные спецификации

Актуальные reference pages:

- https://developers.openai.com/plugins/build/mcp-server
- https://developers.openai.com/plugins/build/app-quickstart
- https://developers.openai.com/plugins/deploy/connect-chatgpt
- https://github.com/modelcontextprotocol/python-sdk

Дата сверки документации: 2026-09-27.

## 16. Gateway 1.4.0: open-ended campaign без нового MCP tool

Количество внешних инструментов по-прежнему равно четырём.  Новый научный режим
не получил отдельный ChatGPT tool: он доступен через существующие
`atlas_research` и `atlas_research_and_learn`.

Добавлен необязательный аргумент:

```text
campaign_slice_budget: int = 1
```

При `campaign_slice_budget > 1` gateway вызывает существующий
`LawSpaceAPI.run_autonomous_research() with `campaign_slice_budget > 1``.  Это тот же
`ScientificResearchCycleOwner`, а не параллельный solver.

Также исправлена семантика пустых списков.  Явные

```text
required_domains=[]
target_axis_ids=[]
required_observables=[]
```

теперь передаются в ядро как явный VOID override.  Раньше falsy-проверка могла
удалить эти параметры на gateway boundary и позволить semantic router снова
назначить домен.  Это было неприемлемо для blind discovery.

`atlas_research` выполняет read-only campaign и переносит exact continuation
между slices в памяти. `atlas_research_and_learn` может дополнительно сохранить
тот же continuation через внешний Resident/Persistent Portfolio state.

Summary-ответ для campaign имеет schema
`atlas-mcp-open-ended-campaign-view/v1` и показывает число slices, уникальных
кандидатов/осей, continuation и compact view последнего research receipt.

MCP safety annotations не изменились.  `campaign_slice_budget` увеличивает объём
локального вычисления, но не открывает сеть и не даёт gateway права продвигать
научную истину.


## Semantic proof-obligation compiler: MCP boundary

`SEMANTIC-PROOF-OBLIGATION-COMPILER/1.0.0-COMPONENT` является внутренним read-only механизмом `PHI-MATHEMATICAL-INVENTION-KERNEL/1.5.0`. Он не добавляет пятый MCP tool и не переносит scientific control во внешний LLM. Существующие `atlas_research` / `atlas_research_and_learn` по-прежнему входят через authoritative `LawSpaceAPI.run_autonomous_research`; semantic compilation вызывается уже внутри Atlas. Внутренний API `compile_phi_semantic_proof_obligation` предназначен для диагностики/qualification и не присваивает theorem status. Публичная MCP-поверхность остаётся ровно из четырёх tools.


`SEMANTIC-BINDING-INVENTION/1.0.0-COMPONENT` remains internal to `PHI-MATHEMATICAL-INVENTION-KERNEL/1.5.0`. Diagnostic read-only API `synthesize_phi_semantic_bindings(obligation=..., candidate=...)` exposes the binding-invention receipt without promoting any object to theorem status and without adding a fifth public MCP tool.

## FINAL-009 meta-language ontology birth: MCP boundary

`AUTONOMOUS-META-LANGUAGE-ONTOLOGY-BIRTH/1.0.0-COMPONENT` является внутренним механизмом `PHI-MATHEMATICAL-INVENTION-KERNEL/1.6.0`. Диагностический read-only API `birth_phi_meta_language_ontology(...)` не добавляет нового публичного MCP tool. ChatGPT/OpenAI остаётся внешним transport/hypothesis source и не выбирает constructor arity, carrier, composition law или результат holdout gate. Автоматическая canonical promotion born ontology запрещена.


## 17. Квалификация действующей Math-Only сборки и официальный MCP SDK 2.x (07.11.2026)

Сервер **не является** отдельным ИИ: ChatGPT предлагает исследовательскую гипотезу и выбирает действие из замороженного фронтира, а Atlas рассчитывает, сертифицирует в своей области применимости и фиксирует результаты. Удалённый нейроэмулятор и `scienceatlas_ai` восстанавливать не нужно.

Использовать SDK `mcp>=2.2,<3`: официальная запись безопасности PyPI предупреждает об уязвимости удержания HTTP-сессий в выпусках 2.0.0–2.1.1 (GHSA-84m7-p3x7-pcfv), устранённой в 2.2.0. Шлюз и ранее задавал `stateless_http=True`, но минимальная безопасная зависимость всё равно обновлена. В требованиях не используется фиксированный неподтверждённый номер последнего релиза.

Существующий `tests/test_universal_scientific_portfolio.py` дополнен независимым **официальным SDK** интеграционным тестом `test_math_only_official_mcp_v2_stdio_roundtrip_and_cold_restart`:

- отдельно запускает исходный `interfaces/atlas_mcp_gateway.py` как `stdio` дочерний процесс;
- проходит настоящий SDK handshake и `list_tools`, проверяет четыре инструмента;
- вызывает `atlas_system_status`, `atlas_search_knowledge`, `atlas_research` без commit;
- вызывает `atlas_research_and_learn`, затем завершает сервер;
- создаёт **новый** MCP клиент и процесс с тем же внешним `PHI_STATE_DIR`, проверяет сохранение двух кандидатных состояний и отсутствие загрязнения sealed tree.

Команда после установки SDK:

```bash
python -m pip install 'mcp>=2.2,<3'
PHI_STATE_DIR=/absolute/path/to/atlas/state \
  PYTHONDONTWRITEBYTECODE=1 pytest -q -p no:cacheprovider \
  tests/test_universal_scientific_portfolio.py \
  -k test_math_only_official_mcp_v2_stdio_roundtrip_and_cold_restart
```

Если `mcp` отсутствует, тест помечается `SKIPPED: OFFICIAL_MCP_SDK_NOT_INSTALLED`; это **не PASS**, и транспорт остаётся неквалифицированным. Установленные отдельно HTTP/облачный клиент ChatGPT, OAuth/прокси и фактический доступ из ChatGPT в эту среду — **независимые** обязательства, которые не покрываются тестом stdio. Не открывать публично HTTP-шлюз без реальной аутентификации, TLS и проверки разрешений на `atlas_research_and_learn`. `ToolAnnotations` являются подсказками для клиента, а не механизмом доступа.

В текущем изолированном окружении SDK 2.x отсутствует, `pip`/PyPI недоступны из-за DNS. Поэтому здесь доказаны исполнение Math-Only API, стабильность ядра и исправленность контрактов, но **не** официальный MCP-wire PASS и **не** фактическое подключение облачного ChatGPT. Нельзя подменять этот барьер самодельным протоколом или фиктивным сервером.


**Транспортная квалификация.** Штатный тест
`test_math_only_official_mcp_v2_stdio_roundtrip_and_cold_restart`
использует официальный `mcp.Client` и новый серверный процесс по `stdio`.
Он не заменяется самодельным JSON-RPC стеком: когда официальный SDK не
установлен, результат строго `SKIPPED`, а wire-level MCP и облачный
ChatGPT остаются `NOT_QUALIFIED`. Публичный HTTP-маршрут требует отдельной
аутентификации/защищённого прокси; локальный Python-вызов моста не
равен подключению ChatGPT.

## Исследование NSE в математическом пространстве

`atlas_nse_signed_interband` обращается к существующему `LawSpaceAPI.analyze_phi_functional_estimate` с `kind=REAL_GALERKIN_SIGNED_SOURCE_TRAJECTORY`. Флаг `emit_fourier_coordinate_observations=true` возвращает **все** действительные и мнимые Fourier-координаты (6M наблюдаемых) вместе с C101 полным положительным бюджетом. Это read-only расчёт, а не отдельный PDE-исполнитель; `N²` задаёт радиус отсечки в квадрате. Многомерный поиск не имеет права маркировать численное соответствие как новую PDE-теорему. Внешний wire-level MCP-протокол не аттестован.

