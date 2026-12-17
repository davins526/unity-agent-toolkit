# Изолированная лаборатория анимаций (KnightLab, MOTF)

Задача: отдельная сцена-прототип оружейного класса (рыцарь с мечом и щитом) без боевого ядра, с ручным просмотром в Play Mode.

## Состав
- `Assets/MOTF/KnightLab/`: контроллер `KnightLab.controller` (слои Base / UpperBody / Hands), маски, материалы URP/Lit, префаб `KnightLab_Knight.prefab` (модель + Animator + сокеты `WeaponSocket_R` под `RightHand`, `ShieldSocket_L` под `LeftHand`).
- `Assets/MOTF/Scenes/KnightLab.unity` — сцена (генерируется сборщиком целиком).
- `Assets/MOTF/Scripts/KnightLab/` (MOTF.Runtime): `KnightLabAction`, `KnightLabViewer`, `KnightLabCamera`.
- `Assets/MOTF/Scripts/Editor/KnightLabBuilder.cs`, `KnightLabProbe.cs` (MOTF.Editor).
- `docs/KnightLab/`: README (таблица действий, как менять), REPORT, `probe-all.txt`, `probe-viewer.txt`, `shots/` (контактные листы 50%).

## Слои контроллера
- Base: по одному состоянию на действие (имя состояния = поле `state` в `KnightLabAction`); просмотрщик переключает `CrossFadeInFixedTime(hash, blend, 0, 0)`.
- UpperBody: маска Humanoid-частей Body, Head, LeftArm, RightArm, LeftFingers, RightFingers, LeftHandIK, RightHandIK (как `Human Body Upper Mask` автора); состояние `CombatArms` = `CombatIdle1H01`; вес 1 только у локомоции (зритель плавно двигает `SetLayerWeight`).
- Hands: маска LeftFingers+RightFingers; `HoldSwordShield` = `Human@ObjectGripHands01`, вес 1 всегда.

## Снимки и проверка (оконный редактор, НЕ -batchmode)
1. Сборка сцены: `Unity.exe -batchmode -quit -projectPath <зеркало> -executeMethod Motf.EditorTools.KnightLabBuilder.Build -logFile <нативный путь>`.
2. Снимки: `Unity.exe -projectPath <зеркало> -executeMethod Motf.EditorTools.KnightLabProbe.Run -knightlabProbe all|viewer|states=S1,S2 -logFile <путь> -force-d3d11`. Внутри: открыть сцену, `EnterPlaymode`; Runner в Play Mode: `viewer.enabled=false`, `animator.speed=0`, `animator.Play(hash,0,t); animator.Update(0f)`, `WaitForEndOfFrame`, `Camera.Render` в RenderTexture, PNG. Выход по флагу `done` + `EditorApplication.Exit(0)`. В `-batchmode` `WaitForEndOfFrame` не наступает — процесс висит до таймаута.
3. `viewer`-режим проверяет числами: старт `CombatStance` w1=0 w2=1; `Walk` → w1=1; `AttackRight` → w1=0 и через 1.5 с автовозврат; `BlockHit` → `BlockLoop`; `Death1` держит последний кадр (`nt≈1.33`); `ScreenCapture.CaptureScreenshot` снимает Game view с оверлеем.
4. Модалка «Scene Backup Detected» после упавшего прогона останавливает редактор: закрыть кнопкой Delete (computer_use, capture → click по элементу).

## Крепление оружия
- Меш и оси: у меча `Sword.prefab` («Knight with Sword») — ось клинка +Y, кромка ±X, плоскость ±Z, начало у навершия (bounds y −0.2…1.37); у `Human_Shield` — плоскость XY, пластина на z≈−0.106 (выпуклая сторона +Z, вогнутая −Z), начало в 8 см перед выпуклой стороной.
- Эталон — демо-префаб автора `HumanM_Dummy_Red - Sword and Shield.prefab`: оружие висит на `B-handProp.R/L` с нулевым локальным смещением. Замерить в пробе мировые оси оружия и оси `RightHand`/`LeftHand` в двух позах (CombatIdle1H01, BlockShield01), выразить оси оружия через оси своей кисти, получить локальный поворот (через `Quaternion.LookRotation`/матрицу) и позицию (для кисти рыцаря: меч (−0.113,−0.039,0) Euler(90,0,180); щит (−0.117,0.127,−0.014) Euler(−90,0,0)).
- Проверка: в блоке выпуклая сторона щита смотрит вперёд, кисть скрыта за щитом; в стойке щит на внешней стороне левой руки; в близких позах мировые нормали щита совпадают с эталоном в пределах ~15°.

## Выбор клипов
- Клипы `Attack1H0x_L` — атаки ЛЕВОЙ руки (в кадре машет рука со щитом): для меча в правой руке брать только `_R`.
- Направление удара определять по траектории правой кисти из probe-отчёта (R=...), а не по имени: `Attack1H01_R` — справа налево (лёгкая справа), `Attack1H04_R` — замах через левое плечо вниз-вправо (лёгкая слева), `Attack1H02_R` — высокий замах над головой (тяжёлая, speed 0.85), `Attack1H03_R` — выпад вперёд, `Attack1H05_R` — разворот.
- Аудит-состояния `Audition_*` в контроллере держать за флагом `IncludeAuditions` (в поставке false).

## Оверлей
- Строк = 4 + действий + групп; высоту строки считать от `Screen.height` (`line = clamp((H-30)/(lines+0.5), 13, 26)`), иначе на низком Game view (≈520 px) список из 25 действий обрезается. Символы `⟳` в дефолтном шрифте не рисуются — писать «(цикл)».

## Перенос в канонический проект
Копировать новые файлы вместе с `.meta` из зеркала (GUID сохраняются), затем в открытом редакторе нажать Ctrl+R (или сказать владельцу): проверить, что `Library/ScriptAssemblies/MOTF.Runtime.dll` и `MOTF.Editor.dll` новее скопированных `.cs` и в `Logs/Editor.log` нет `error CS` после последней компиляции; GUID новых ассетов проверить на конфликты по всем `.meta`.
