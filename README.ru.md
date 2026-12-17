# Unity Agent Toolkit

Воспроизводимая агентная среда для разработки игр на Unity с **Hermes Agent**: общая библиотека
скиллов, три профиля (Tech Lead / Developer / QA), настройки Unity MCP, Blender MCP, Computer Use и
vision, маршруты делегирования и проверенные инструкции по устранению проблем.

Всё вытащено из реальной рабочей конфигурации (Unity 6.6, CoplayDev MCP for Unity 10.3,
Hermes 1.0.x, Windows 10/11), обезличено и очищено от данных проекта.

> **English version:** [README.md](README.md)

## Что внутри

| Путь | Что это |
| --- | --- |
| `skills/` | **122 скилла**: 101 включён в репозиторий (MIT / Apache-2.0) + 21 скилл Unity Technologies ставится из оригинального репозитория (Unity Companion License — см. [LICENSES.md](LICENSES.md)) |
| `skills/index.json` | Реестр: имя скилла, путь, исходный репозиторий, лицензия, префикс sha256 |
| `profiles/technical-lead`, `developer`, `qa-engnr` | Шаблоны профилей: `config.fragment.yaml` + `SOUL.md` (роли и делегирование) |
| `mcp/` | `unity.tools.roles.json` (фильтры инструментов по ролям), `delegation.profile_routes.yaml`, `platform_toolsets.cli.yaml` |
| `docs/agent-rules.md` | Универсальные правила разработки игр: скопировать в корень проекта как `AGENTS.md` / `CLAUDE.md` |
| `docs/INSTALL.md` | Пошаговая установка (Hermes + адаптеры OpenCode/Codex) |
| `docs/ARCHITECTURE.md` | Как всё связано: скиллы, MCP, делегирование, vision, Computer Use |
| `docs/TROUBLESHOOTING.md` | Известные проблемы с причинами и решениями (миф про UIPI, toolset `mcp-unity`, PYTHONPATH, захват фокуса и т.д.) |
| `docs/adapters/` | `hermes.md`, `opencode.md`, `codex.md` |
| `scripts/install.ps1`, `install.sh` | Установщики (копирование скиллов, правка конфига с бэкапом, проверка) |
| `scripts/fetch_unity_skills.ps1` | Ставит скиллы Unity Technologies из оригинального репозитория |
| `scripts/unity_mcp_accept.py` | Сквозная приёмка моста Unity MCP |
| `scripts/cua_input_guard.py`, `cua-input-guard.ps1` | Диагностика ввода Computer Use (уровни целостности, проба SendInput) |
| `scripts/patch_config.py`, `verify_skills.py` | Идемпотентная правка конфига + валидатор библиотеки скиллов |

## Быстрый старт (Hermes)

```powershell
# 1) скиллы в общий каталог + правка трёх профилей
powershell -ExecutionPolicy Bypass -File scripts/install.ps1 `
    -SkillsDir D:\AI\Hermes\SharedSkills\Unity `
    -HermesHome "$env:LOCALAPPDATA\hermes"

# 2) опционально: скиллы под Unity Companion License — из оригинального репозитория
powershell -ExecutionPolicy Bypass -File scripts/fetch_unity_skills.ps1 -SkillsDir D:\AI\Hermes\SharedSkills\Unity

# 3) свой модель/провайдер для каждого профиля
hermes -p technical-lead model
hermes -p developer model
hermes -p qa-engnr model
```

Сторона редактора: Unity → **Window → MCP for Unity → Start Server** (пакет
`com.coplaydev.unity-mcp`, проверено на v10.3.0). Затем новая сессия (`/new`) и проверка:

```powershell
python scripts/unity_mcp_accept.py
```

Ожидаемо: `bridge: <проект> | port 6400 | ready`, `tools: 48`, активная сцена, иерархия, консоль,
скриншот, `editor_state: <выделение>|Move|edit`.

Подробности, тестовая установка в изолированное окружение и адаптеры — в
[docs/INSTALL.md](docs/INSTALL.md).

## Архитектура за минуту

- **Скиллы загружаются по требованию.** Библиотека подключается только на чтение через
  `skills.external_dirs`; Hermes видит индекс и подтягивает `SKILL.md` под задачу.
- **Роли разделяют ответственность.** `technical-lead` планирует, отдаёт объёмную работу
  `developer`, готовый результат направляет `qa-engnr` на независимую проверку (плагин
  `advanced-delegation`, `delegation.backend: profile_routes`).
- **Unity MCP — основной интерфейс к редактору.** 42 инструмента у lead/developer, 19 read-only у QA.
  Платные генераторы ассетов по умолчанию исключены.
- **Computer Use — для интерфейса, MCP — для редактора.** Скриншоты через
  `manage_camera screenshot` или `computer_use capture`, разбор — `vision_analyze`.
- **Один редактор — один хозяин.** Никакого параллельного редактирования и циклического
  делегирования.

## Проверки репозитория

- `python scripts/verify_skills.py --skills-dir skills` — фронтматтер, уникальность имён, целостность
  ссылок.
- `python scripts/secret_scan.py` — поиск ключей/токенов перед коммитом.
- Установщик делает бэкап `config.yaml` (`config.yaml.bak.<timestamp>`) и никогда не трогает
  провайдера модели и API-ключи.

## Лицензия

Собственный код и документация: **MIT** (см. [LICENSE](LICENSE)).
Сторонние скиллы сохраняют свои лицензии — полный реестр в [LICENSES.md](LICENSES.md).
Не включены: исходники игры, коммерческие ассеты, API-ключи, приватная память агентов.
