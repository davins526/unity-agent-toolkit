---
name: unity-gameplay-recording
description: "Запись геймплея MOTF: видео, звук, кадры."
version: 1.0.0
platforms: [windows]
metadata:
  hermes:
    tags: [unity, motf, video, audio, capture, personal]
    category: personal
---

# Запись игрового процесса

## Когда применять
Нужны видео/звук боя как доказательство и материал для разбора.

## Порядок
1. Видео окна 30 FPS: `gametask-window_capture.py record --pid <PID> --out out/run.mp4 --seconds 20 --fps 30`
   (или всё вместе с вводом: `gametask-gameplay.py --capture window ...`).
2. Звук параллельно: `gametask-audio.py record --seconds 20 --out out/run.wav` (WASAPI loopback динамиков, микрофон не нужен).
3. `${ffmpeg} -i run.mp4` не нужен: `gametask-capture.py probe --video out/run.mp4` даёт длительность/разрешение/fps.
4. Склейка: `gametask-audio.py mux --video out/run.mp4 --wav out/run.wav --out out/run-av.mp4`.
5. Контактный лист 16–20 кадров: `gametask-capture.py sheet --video out/run.mp4 --out out/run-sheet.png --count 16`.

## Критерии
* `effective_fps` 25–30, разрешение 1280x720, длительность близка к запрошенной.
* На листе видна игра (арена, бойцы, HUD), а не рабочий стол.
* В mp4 есть аудиодорожка после `mux`, `probe` показывает `audio: aac`.

## Ошибки
* gdigrab/mss пишут экран: любое переключение окна попадает в видео — забыть про `--capture screen`, если пользователь работает за машиной.
* Долгая запись (>60 с) — файл растёт быстро (≈1 МБ/с при 720p, ultrafast); писать кусками.
* `audio=virtual-audio-capturer` в dshow отсутствует — виртуальное аудиоустройство OBS не установлено; loopback через `soundcard`.
