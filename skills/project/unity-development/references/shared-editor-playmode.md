# Play Mode в общем редакторе, когда рядом работает другой агент (MOTF)

Проверка в редакторе MOTF идёт маркером `Logs/<name>.run` + `EditorApplication.EnterPlaymode()`.
Если в том же проекте параллельно правит файлы другой агент, прогон ломается не по своей вине.

## Симптом и причина
- В `Logs/Editor.log` после старта прогона появляется `[ScriptCompilation] Requested script compilation
  because: AssetDatabase observed changes in script compilation related files` → `Reloading assemblies`.
  Это кто-то сохранил .cs во время Play Mode; Unity перекомпилировал и перезапустил Play-сессию.
- После такого перезапуска (в Editor Settings включён `Enter Play Mode Options` с отключённой
  перезагрузкой домена) объекты сцены не проходят `Start` заново: `GreatSwordBlade.Capture` падает
  `NullReferenceException` на `body[i].root.position` каждый кадр, `GreatSwordTelemetry.OnApplicationQuit`
  падает при выходе, а `HitRegMonitor` пишет `ArgumentException: Empty path name is not legal` —
  строковое поле MonoBehaviour по умолчанию `""`, а не `null` (`monitor.tracePath = null;` после AddComponent).
- Признак застрявшего Play Mode: счётчик исключений в логе растёт; чужой стенд в этом же редакторе
  тоже не запускается. Сцена при этом цела (не сохраняется), но прогон мёртв.

## Как выйти из застрявшего Play Mode
`computer_use` окно Unity не видит (`UnityContainerWndClass` не попадает в `list_windows`).
Работает SendInput после фокуса:
1. Найти hwnd через `EnumWindows` по классу `UnityContainerWndClass` и заголовку с именем проекта.
2. Фокус: `ShowWindow(hwnd, SW_MINIMIZE)` → `ShowWindow(hwnd, SW_RESTORE)` → `SwitchToThisWindow(hwnd, True)`
   (или `AttachThreadInput` + `SetForegroundWindow`); проверить `GetForegroundWindow() == hwnd`.
   Если не вышло — окно перехватил другой процесс (игра/чат); повторить позже.
3. Отправить `Ctrl+P` через `SendInput` (VK_CONTROL + VK_P, down/up). Через 5–10 с счётчик
   исключений перестаёт расти — Play Mode завершён.
`WScript.Shell.AppActivate` по PID и `SendKeys` часто возвращают False и не срабатывают.

## Как не попадать
- Перед стартом прогона убедиться, что компиляция осела: mtime `Library/ScriptAssemblies/Assembly-CSharp.dll`
  новее всех своих .cs и в логе нет `Reloading assemblies` последние ~20 с. Если DLL старее — редактор
  ещё не видел правку; после фокуса он компилирует сам (иногда через 10–30 с), ждать.
- Не менять .cs во время прогона и не держать маркер, который «останавливает» Play Mode: маркер,
  написанный пока идёт чужой прогон, должен ждать (оставить файл), а для остановки использовать
  отдельное содержимое (`stop`). Иначе маркер съедается в `ExitPlaymode`, и прогон не стартует.
- Держать окно редактора в фокусе на время прогона: без фокуса редактор рендерит медленно, и прогон
  с `Time.captureFramerate = 60` идёт в 3–5 раз дольше реального времени.
- Прогон в 2–3 минуты (≈250 проверок) обычно успевает между чужими правками; 90-прогонный скан (~4 мин)
  тоже. Если в логе после старта появился `Reloading assemblies` — выйти из Play Mode, дождаться
  компиляции и повторить.
- После каждого прогона сверять `git diff --numstat` сцены: если редактор сохранил сцену во время Play,
  в неё мог попасть созданный в рантайме объект (например `Duelist HUD`); стенд должен уничтожать
  такие объекты целиком (`Destroy(hud.gameObject)`), а не только компонент.

## Стенд-ассерты
- Булеву проверку с числовой деталью делать отдельным помощником (`CheckBool(name, ok, detail)`),
  а не `Check(name, "True", ok + " phase=...")`: строковое сравнение с деталью даёт ложные FAIL.
- Парирование не списывает выносливость, поэтому `lastSpend` старый и бар к моменту замера уже
  регенерирует: награду проверять по событию `Restored` (`parry:5.0`), а не по разнице `Current`.
- Край досягаемости (2.0 м у боковой тяжёлой): игра попадает 35 в окне, а монитор `HitRegMonitor`
  с 12-шаговой хордой даёт зазор +1…+20 мм. На краю проверять только урон и фазу урона;
  `contactWin` монитора — для дистанций внутри полосы (0.9–1.7 м).
