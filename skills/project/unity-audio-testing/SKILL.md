---
name: unity-audio-testing
description: "Звук боя MOTF: запись, наличие, задержка."
version: 1.0.0
platforms: [windows]
metadata:
  hermes:
    tags: [unity, motf, audio, qa, personal]
    category: personal
---

# Проверка звука

## Когда применять
«Нет звука удара», «звук опаздывает», «звуки накладываются», проверка аудиособытий боя.

## Порядок
1. **Сначала — звук в движке.** В телеметрии у каждого бойца есть `sound: {bound, plays, last}`:
   `bound` — подписаны ли события `TrainingDummy.Hit` / `GuardStopped`, `plays` — сколько звуков реально
   проиграно, `last` — имя клипа. Рост `plays` — доказательство «звук есть», не зависящее от того, что играет
   на рабочем столе. `plays` не растёт → звук не вызывается (смотреть привязку в `DuelAudio` и поле `clips`).
2. Запись системного звука (WASAPI loopback): `gametask-audio.py record --seconds 26 --out out/run.wav` — одновременно с прогоном боя.
3. Анализ: `gametask-audio.py analyze --wav out/run.wav --out out/run-audio.json`.
   Смотреть `onsets` (восходящие фронты над локальным фоном), а не только `events` по абсолютному порогу.
4. Сверка с телеметрией: `gametask-evidence.py timeline ... --sync <video>.sync.json --video-duration <с>` →
   у каждого `attack_phase: Windup` и `damage` есть `audio_dt`; `silent_swings` в `audio_summary` — список
   ударов без звука.
5. Склейка для прослушки: `gametask-audio.py mux --video run.mp4 --wav run.wav --out run-av.mp4`.

## Критерии
* `sound.plays` растёт на попаданиях/блоках; имя клипа совпадает с ожидаемым (`AWP_Impact_Body_08` и т.п.).
* На каждый удар/попадание есть onset в пределах ±0.3 с **или** прогон был на шумном столе и результат
  помечен как непроверенный.
* Задержка `mean_audio_dt` приведена числом (null означает: в окно ±0.3 с не попало ни одного onset).

## Ошибки
* На машине играет музыка/видео — абсолютный порог ложно показывает «звук есть всегда». Фон виден как `floor_db` ≈ `peak_db`;
  onsets помогают, но короткие транзиенты всё равно тонут. Вердикт по loopback на шумном столе не выносить:
  либо прогнать в тишине, либо опираться на `sound.plays`.
* `AudioSource.isPlaying` как признак звука ненадёжен: у коротких `PlayOneShot`-клипов выборка 20 Гц может
  не поймать ни одного `isPlaying == true`, хотя звук играл. Считать `plays`, а `audio.playing` — вспомогательным.
* Виртуального аудиоустройства OBS в dshow нет — не использовать `-f dshow audio=virtual-audio-capturer`.
* Микрофон не подходит: он ловит комнату, а не микс игры.
