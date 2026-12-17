---
name: unity-build-validation
description: "Сборка MOTF и её живая проверка."
version: 1.0.0
platforms: [windows]
metadata:
  hermes:
    tags: [unity, motf, build, personal]
    category: personal
---

# Валидация сборки

## Когда применять
Нужна Windows-сборка MOTF и доказательство, что она запускается и играется.

## Порядок
1. Собирать в зеркале: `cd D:/Игра/Jester/Game/Unity/_motf-work`,
   `gametask-BUILD_OUTPUT=Builds/GAME-TASK-Telemetry/gametask-Duel.exe Unity.exe -batchmode -quit -projectPath ... -executeMethod Motf.EditorTools.DuelBuild.Build -logFile C:/.../build.log`.
2. Признак успеха — `Build Finished, Result: Success.` в логе и новый `.exe` + `_Data`; ошибки — `error CS`.
3. Запуск: `./gametask-Duel.exe -force-d3d11 -screen-fullscreen 0 -screen-width 1280 -screen-height 720`.
4. `Player.log` (`%LOCALAPPDATA%Low/DefaultCompany/Example Project/Player.log`): нет `Exception`, нет `is missing`.
5. Снять кадр окна (`gametask-window_capture.py shot`) и убедиться глазами, что это игра, а не чёрный экран.

## Критерии
* `Success` + `errors=0`, процесс жив и отвечает, кадр с арены снят, телеметрия пишется.

## Ошибки
* `another Unity instance is running` — редактор держит `Temp/UnityLockfile`; не убивать его без согласия.
* Без `-force-d3d11` плеер может упасть на D3D12 (видеокарта не проходит фильтр).
* `-logFile` только нативный путь `C:/...`, иначе лога не будет, а код вернётся 0.
