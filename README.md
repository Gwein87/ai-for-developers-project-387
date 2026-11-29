# Календарь звонков

Сервис бронирования звонков. Владелец создаёт типы событий с указанием наименования, описания и длительности. Гость выбирает подходящие время и тип события и создаёт бронирование.

Правила сообщений коммитов описаны в [CONTRIBUTING.md](CONTRIBUTING.md).
Термины предметной области определены в [GLOSSARY.md](GLOSSARY.md).

## Независимое ревью pull request

При открытии, повторном открытии, обновлении ветки или переводе PR из черновика
в готовый к проверке запускается [Calendar PR review](.github/workflows/pr-review.yml).
Для веток этого репозитория допускаются PR владельца, участника организации,
соавтора и приложения OpenCode. Для подключения сохраните ключ пространства с активной подпиской OpenCode Go в секрете Actions
`OPENCODE_API_KEY`. Workflow использует модель `opencode-go/deepseek-v4.1-flash`
и проверяет контрольную сумму CLI. Для DeepSeek разрешите регион Global в разделе Privacy пространства.

Заполните раздел источников в шаблоне PR. Укажите ссылки на Issues этого
репозитория или номера вида `#16`, включая ссылку на комментарий согласования.
Ревьюер получает [критерии](REVIEW.md), diff, обсуждения, связанные Issues
и доступные статусы CI. Workflow запускает сервер OpenCode на loopback в отдельном каталоге, проверяет его готовность, создаёт сессию и отправляет запрос через API сессии и читает итоговое сообщение. Ревьюер работает с отключёнными
инструментами. Токен GitHub доступен шагам сбора контекста и публикации.
Тайм-аут задания — десять минут, обновление ветки отменяет устаревший запуск.

Для одного PR доступно пять попыток авторевью. Бюджет считается по истории
этого workflow в GitHub Actions с момента включения лимита. Он включает ручные
перезапуски, отменённые и неудачные попытки. При исчерпании шаг проверки бюджета
останавливает задание до запуска OpenCode. Причина, полный SHA и ссылка на прогон
попадают в итог задания. Если историю невозможно проверить, задание останавливается.

Проверьте вкладку Checks и комментарий «Авторевью» в обсуждении PR. Сверьте
указанный в нём SHA с `gh pr view <номер> --json headRefOid`. Если параллельный
CI ещё выполнялся, проверьте его итог перед решением о слиянии.

## Аудит доступности HexletCalendar

Воркфлоу Calendar audit проверяет `GET /api/health` опубликованного приложения.
Ожидаются HTTP 200 и тело `Healthy`. Адрес можно задать переменной репозитория
`APP_URL`. По умолчанию используется учебный экземпляр на Render.

Расписание `17 3 * * *` задаёт ежедневный запуск в 03:17 UTC (06:17 по Москве,
08:17 по Екатеринбургу). Тайм-аут задания составляет 12 минут. Аудиты выполняются
по одному. Для ручного запуска выберите **Actions → Calendar audit → Run workflow**
и ветку `main`. Параметр `report` принимает `live` для реальной проверки
или `502`, `503`, `504` для учебного отчёта с указанным HTTP-кодом.

Исходный JSON сохраняется в **Artifacts → calendar-health-report** на странице
запуска. OpenCode получает отчёт и инструкцию, ищет совпадение в GitHub Issues
и вызывает инструмент публикации для новой находки. Задача содержит описание,
предлагаемое действие и ссылку на прогон. Для совпадения учитываются режим,
адрес и тип находки, включая точный HTTP-код. Успешные проверки и случаи без
HTTP-ответа сохраняются в журнале. Вывод агента и итог операции видны в сводке
GitHub Actions. OpenCode использует `OPENCODE_API_KEY`, а инструменты GitHub
используют токен задания с правом `issues: write`.

### Результаты ручных запусков 29 ноября 2026 года

- Опубликованное приложение вернуло HTTP 200 и `Healthy`. Находок нет. [Прогон](https://github.com/Gwein87/ai-for-developers-project-387/actions/runs/46284449762) · [Журнал #23](https://github.com/Gwein87/ai-for-developers-project-387/issues/23).
- OpenCode создал учебный issue #25 по отчёту с HTTP 502. [Прогон](https://github.com/Gwein87/ai-for-developers-project-387/actions/runs/46289334855) · [Issue #25](https://github.com/Gwein87/ai-for-developers-project-387/issues/25).
- При повторе того же отчёта HTTP 502 OpenCode нашёл #25. В сводке зафиксировано `duplicate`, второй задачи по HTTP 502 нет. [Повторный прогон](https://github.com/Gwein87/ai-for-developers-project-387/actions/runs/46289420287) · [Issue #25](https://github.com/Gwein87/ai-for-developers-project-387/issues/25).
- Учебный HTTP 504 привёл к созданию отдельного issue #26 по тому же адресу. [Прогон](https://github.com/Gwein87/ai-for-developers-project-387/actions/runs/46290554148) · [Issue #26](https://github.com/Gwein87/ai-for-developers-project-387/issues/26).

В первой версии аудита OpenCode принял журнал реальной проверки за дубль
учебного HTTP 503. После уточнения правил учебная задача появилась.
В текущей версии OpenCode вызывает инструменты поиска и публикации напрямую,
а совпадение проверяется по точному типу находки. Повтор HTTP 502 и отдельный
прогон HTTP 504 подтвердили оба сценария. [Первая попытка](https://github.com/Gwein87/ai-for-developers-project-387/actions/runs/46284720315) · [Учебная задача #24](https://github.com/Gwein87/ai-for-developers-project-387/issues/24).

## OpenCode в GitHub Issues

### Автотриаж новых обращений

При открытии issue задание `triage` проверяет права автора в этом репозитории.
Автотриаж доступен участникам с `write` или `admin`. Закреплённый GitHub Action OpenCode получает инструкцию для события `issues.opened` через поле `prompt`.

Метки `ready-for-agent` и `ready-for-human` при создании исключают тикет из разбора.
Задание также пропускает обращения ботов и GitHub Apps. Перед вызовом модели проверяются
актуальные метки, состояние issue и наличие предыдущего автоматического разбора.

Агент читает файлы проекта и отвечает в исходном issue на русском. Он сопоставляет
обращение с возможностями календаря и задаёт вопросы, если сведений недостаточно.
Доступные инструменты модели ограничены чтением и поиском по проекту. Action получает
`contents: read` и `issues: write`, использует встроенный токен GitHub и секрет
`OPENCODE_API_KEY`. Лимит задания — пять минут.

Для проверки откройте обычное обращение от участника с правом записи без команды
`/oc`. В нём должен появиться комментарий с разбором. Откройте вторую задачу
с меткой `ready-for-agent` **при создании**. В Actions задание `triage` для неё
должно получить статус `skipped`.

### Команды в комментариях

Владелец, участник организации или соавтор с правом записи может начать новый
комментарий с `/oc` или `/opencode`. Отделите команду от запроса пробелом.

- В Issue используйте, например, `/oc explain this issue`. Агент может открыть PR.
- В обсуждении PR используйте `/oc Исправь замечание по этому сценарию`.
- На строке в Files changed создайте комментарий к diff с `/oc Добавь тест для этого случая`.

Для общего комментария срабатывает `issue_comment.created`, для комментария к
строке diff — `pull_request_review_comment.created`. OpenCode получает контекст PR,
а для комментария к строке также путь, строку и фрагмент diff. Правки отправляются
в текущую ветку открытого PR внутри репозитория. Команды для PR из форков и из
основной ветки, комментарии ботов и изменения уже опубликованных комментариев
пропускаются. На один Issue или PR одновременно выполняется один запуск
длительностью до 15 минут. Для проверки отправляйте команды по очереди после
завершения предыдущего прогона.

Журнал запуска находится в [Actions → OpenCode](https://github.com/Gwein87/ai-for-developers-project-387/actions/workflows/opencode.yml).
Раннер начинает работу с кода основной ветки и устанавливает навыки Мэтта
из каталогов `engineering` и `productivity` закреплённой ревизии.
Ручной вызов использует OpenCode CLI v1.19.6 с проверкой SHA-256 архива.
Команда `opencode github run` получает токен приложения OpenCode через OIDC.

Для подключения выберите этот репозиторий в [OpenCode GitHub App](https://github.com/apps/opencode-agent)
и сохраните ключ пространства с активной подпиской OpenCode Go в секрете Actions `OPENCODE_API_KEY`.
Модель задаётся переменной `MODEL` для ручного вызова и полем `model` для автотриажа в [.github/workflows/opencode.yml](.github/workflows/opencode.yml).
Сейчас в обоих заданиях указана `opencode-go/deepseek-v4.1-flash`. После смены модели в основной ветке
следующий вызов использует новое значение. При смене провайдера обновите также
имя и значение секрета. [Документация OpenCode Go](https://opencode.ai/docs/console/go/).
Проверенный разбор настройки с успешным [прогоном Actions](https://github.com/Gwein87/ai-for-developers-project-387/actions/runs/45823872047) сохранён в [ответе на задачу](https://github.com/Gwein87/ai-for-developers-project-387/issues/4#issuecomment-7192606490).

## Сценарий работы

### Владелец календаря

1. Создаёт тип события с указанием наименования, описания и длительности.
2. Просматривает список бронирований.

### Гость

1. Выбирает тип события.
2. Открывает календарь со слотами на ближайшие 14 дней.
3. Выбирает свободное время и подтверждает запись на звонок.

Продолжительность слота определяется выбранным типом события. После создания бронирования занятые слоты исключаются из доступных. Бронирования не могут пересекаться по времени, даже если относятся к разным типам событий.

## Стек и структура

- Бэкенд: .NET 10 и ASP.NET Core. SQLite через EF Core.
- Фронтенд: React, TypeScript, Vite, Tailwind CSS и [shadcn/ui](https://ui.shadcn.com/docs/installation/vite).
- Исходный код находится в `src`, тесты — в `tests`.
- В `HexletCalendar.slnx` включены только проекты бэкенда.

```text
src/
  HexletCalendar.Api/             HTTP API бэкенда
  HexletCalendar.Data/            контекст, модель и миграции SQLite
  HexletCalendar.Contracts/       TypeSpec и генерируемые артефакты
  HexletCalendar.ContractGenerator/ генератор DTO C#
  HexletCalendar.Web/             React-приложение
tests/
  HexletCalendar.Api.Tests/       интеграционные тесты API
  HexletCalendar.Web.Tests/       тесты React-приложения
```

API использует общий модуль хранения `HexletCalendar.Data`: модель, контекст EF Core
и CLI-миграции. `HexletCalendar.ContractGenerator` генерирует DTO независимо от API.

## Локальный запуск

Требуются .NET SDK 10 и Node.js 20.19+ либо 22.12+ с npm.
Команды ниже выполняются из корня репозитория.

```sh
dotnet restore src/HexletCalendar.Api/HexletCalendar.Api.csproj
dotnet tool restore
npm install
```

Перед первым запуском [подготовьте SQLite](#sqlite-и-миграции).

Запустите бэкенд и фронтенд в двух терминалах:

```sh
dotnet run --project src/HexletCalendar.Api --launch-profile http
```

```sh
npm run dev
```

Фронтенд: <http://localhost:5173>. Vite перенаправляет запросы `/api` на
<http://localhost:5294>. Главная страница описывает сервис и содержит навигацию:
«Записаться» ведёт на `/booking`: первый экран выбора типа события.
В разделе владельца календаря (`/admin`) владелец создаёт типы событий и видит их список.
API предоставляет `GET /api/health`, `GET /api/event-types` и
`POST /api/event-types`; в Development также доступен
`GET /openapi/v1.json`. Health-проверка подтверждает работу API, без обращения к БД.
В production запросы `/api` должны направляться к бэкенду через reverse proxy.
Для frontend-маршрутов `/booking` и `/admin` сервер должен возвращать `index.html`.

## Локальный запуск в Docker

Соберите один образ с API и frontend из корня репозитория:

```sh
docker build -t hexlet-calendar .
```

Для учебного запуска пустая SQLite подготавливается в образе через `dotnet ef`
при `docker build`. Контейнер запускает приложение с этой базой; при новом
контейнере данные сбрасываются. Миграции при запуске приложения не выполняются.

```sh
docker run --rm -p 8080:8080 hexlet-calendar
```

Контейнер слушает порт из `PORT` (по умолчанию 8080). Например:

```sh
docker run --rm -e PORT=9090 -p 9090:9090 hexlet-calendar
```

Приложение доступно на <http://localhost:8080>; проверка API —
<http://localhost:8080/api/health>.

Учебный экземпляр на Render: <https://hexlet-calendar-386.onrender.com>.
Он использует бесплатный сервис без постоянного диска. После перезапуска сервиса,
нового развёртывания или пересоздания контейнера данные сбрасываются до пустой
базы из образа, поэтому созданные типы событий и бронирования исчезают.

Для подключения Render MCP к Codex используйте OAuth:

```sh
codex mcp add render --url https://mcp.render.com/mcp --oauth-client-id codex
```

Завершите вход в открывшемся браузере. Безопасный шаблон конфигурации находится
в `.codex/config.toml.example`; данные OAuth-сессии и ключи в репозиторий не
добавляются.

Если данные нужно сохранить между запусками, подготовьте SQLite отдельно через
CLI в каталоге `data` и подключите его к контейнеру (PowerShell):

```powershell
New-Item -ItemType Directory -Force data
dotnet tool restore
dotnet ef database update --project src/HexletCalendar.Data --startup-project src/HexletCalendar.Api --connection "Data Source=$((Resolve-Path data).Path)/calendar.db"
docker run --rm -p 8080:8080 --mount "type=bind,source=$((Resolve-Path data).Path),target=/data" -e 'ConnectionStrings__Calendar=Data Source=/data/calendar.db;Mode=ReadWrite' hexlet-calendar
```

Каталог `data` хранит SQLite и её WAL-файлы между запусками контейнера.

Для Linux/macOS используйте `-v "$(pwd)/data:/data"` вместо PowerShell-выражения
в `--mount`; предварительно создайте каталог `data`.

## Сборка и проверки

```sh
npm run check
```

Команда запускает линтер, тесты фронтенда и бэкенда, браузерный сценарий с
настоящим API и отдельной SQLite, а затем production-сборку React-приложения.
GitHub Actions выполняет эту же команду при каждом `push`. Перед локальным
запуском установите Chromium командой `npx playwright install chromium`.

В обязательные quality gates входят:

- ESLint и Knip для frontend-кода и зависимостей;
- анализаторы .NET SDK, `dotnet format` и NuGet Audit;
- Commitlint для новых сообщений коммитов;
- jactionlint для поддерживаемых workflow GitHub Actions;
- OSV-Scanner при каждом push и по еженедельному расписанию.

OSV-Scanner временно исключает `GHSA-g3hv-75wg-m249` для dev-only зависимостей
ESLint до появления совместимого исправления. Исключение пересматривается
2 декабря 2026 года и задано в `osv-scanner.toml`.

Фронтенд тестируется с помощью Vitest и React Testing Library в окружении
jsdom. Дымовой тест монтирует корневой компонент и проверяет, что стартовый
экран приложения отображается.

Бэкенд тестируется с помощью xUnit и `Microsoft.AspNetCore.Mvc.Testing`.
Дымовой тест поднимает ASP.NET Core-приложение в памяти и проверяет ответ
`GET /api/health`.

Решение содержит API, модуль хранения, генератор контракта и тесты API. Для сборки бэкенда используйте:

```sh
dotnet build src/HexletCalendar.Api/HexletCalendar.Api.csproj
```

Компоненты shadcn/ui находятся в `src/HexletCalendar.Web/src/components/ui`.
Настройки CLI — в `components.json`. Для добавления компонентов:

```sh
cd src/HexletCalendar.Web
npx shadcn@latest add dialog
```

## SQLite и миграции

База — один локальный файл SQLite. Приложение открывает существующий файл
(`Mode=ReadWrite`), не создаёт базу и не применяет миграции при запуске.
Подготовьте базу явно из корня репозитория:

```sh
dotnet tool restore
dotnet ef database update --project src/HexletCalendar.Data --startup-project src/HexletCalendar.Api --connection "Data Source=hexlet-calendar.db"
```

Относительный путь в строке подключения приложения считается от его рабочего
каталога. Для запуска из разных каталогов задайте один абсолютный путь:
`ConnectionStrings__Calendar="Data Source=/absolute/path/calendar.db;Mode=ReadWrite"`.
EF Core SQLite включает WAL при явном создании файла через CLI; это свойство
сохраняется в файле. Все процессы API должны использовать один и тот же файл.
Health-проверка остаётся доступной без подготовленной базы. Отсутствующая или
неподготовленная база даёт техническую ошибку при обращении к данным.

**Перед созданием каждой миграции необходимо получить отдельное разрешение
пользователя.** Создание и применение выполняются только через `dotnet ef`.
Не используйте `EnsureCreated`, `Migrate` или SQL-скрипты для обхода этого порядка.

`npm run test:api` явно обновляет тестовый шаблон в
`tests/HexletCalendar.Api.Tests/Fixtures/calendar.db` через CLI до запуска API.
Каждый сценарий работает с отдельной временной копией настоящей SQLite.
Для отдельного запуска xUnit сначала выполните `npm run db:test:prepare`.

## Контракт API

Редактируемый источник — `src/HexletCalendar.Contracts/main.tsp`.
OpenAPI 3.0.0 JSON, DTO C#, типы TypeScript и клиентский SDK находятся в `generated` и хранятся
в Git с LF. После изменения TypeSpec выполните из корня:

```sh
npm run contract:generate
npm run check
```

Сгенерированные файлы вручную не редактируются. Проверка дважды независимо
генерирует OpenAPI, TypeScript, SDK и DTO C#, сравнивая с сохранёнными файлами.
Отсутствующий артефакт также считается ошибкой.
Приложения используют эти типы; HTTP-тесты проверяют ответы по OpenAPI.
В Development `/openapi/v1.json` выдаёт этот же сгенерированный файл.

TypeSpec закреплён на 1.17.0, openapi-typescript — 7.10.1, TypeScript — 5.9.3;
NSwag — 14.7.1, NJsonSchema — 11.6.1. Узкий override undici 7.30.1 относится
только к `@scalar/json-magic@0.13.5`. Нативный SQLite закреплён через
SQLitePCLRaw.lib.e_sqlite3 3.53.3, чтобы не использовать уязвимую транзитивную
2.1.11 ([advisory](https://github.com/advisories/GHSA-2m69-gcr7-jv3q)).
