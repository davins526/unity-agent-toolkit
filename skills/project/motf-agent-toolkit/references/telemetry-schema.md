# Телеметрия MOTF: схема JSONL и привязка к видео

Пишет `Assets/MOTF/Runtime/Diagnostics/MotfTelemetry.cs` (20 Гц, `-motftelemetry <path>`).
Одна строка — один сэмпл; заголовок и подвал — отдельными строками с `type`.

## Заголовок

```json
{"type":"header","t":0.0,"wall":"2026-12-11T16:47:26.44Z","unity":"6000.6.5f1","scene":"Duel","hz":20,"screen":"1280x720"}
```

`wall` — единственная точка, связывающая игровое время с реальным: `game_t = t`, `wall_time = wall + t`.
По ней считается offset записи (см. ниже). Если `scene` пустая — сцена ещё грузилась при старте.

## Сэмпл

```json
{"type":"s","t":8.080,"frame":1234,"fps":431.2,"dt_ms":2.31,
 "fighters":[{"name":"Player","ai":false,
   "pos":[x,y,z],"forward":[x,y,z],"vel":[x,y,z],
   "hp":70.0,"hp_max":100.0,"alive":true,"stamina":100.0,"stamina_max":100.0,
   "blocking":false,"guard":"Top","exhausted":false,
   "hits":1,"evades":0,"kicks":0,
   "attack":{"phase":"Windup","dir":"Top","phase_t":0.210,"rev":4,"total":0.750},
   "move":{"active":false,"invuln":false,"t":0.0},
   "clip":{"name":"HumanFirstAttack","len":1.033},
   "weapon":{"pos":[x,y,z],"fwd":[x,y,z]},
   "bones":[{"head":[x,y,z]},{"hips":[…]},{"hand_r":[…]},{"hand_l":[…]},{"foot_l":[…]},{"foot_r":[…]}]},
  {"name":"Opponent","ai":true,…}],
 "camera":{"pos":[…],"forward":[…],"yaw":306.5},
 "audio":{"listener":1.0,"playing":[{"clip":"AWP_Impact_Body_08","vol":0.70,"t":0.031}],"total":4}}
```

Поля, которые реально были нужны при разборе:

| Поле | Зачем |
| --- | --- |
| `attack.phase` / `phase_t` / `rev` | порядок фаз, длительность, номер действия |
| `clip.name` / `len` | какая анимация шла (Animator-состояний в Duel нет) |
| `hp` / `hits` | было ли попадание и когда |
| `blocking` / `guard` | блок и его направление |
| `move.active` / `invuln` | уклонение и неуязвимость |
| `bones.foot_*` / `hips` | скольжение, просадка стоп |
| `weapon.pos/fwd` / `bones.hand_r` | траверс клинка |
| `camera.yaw` | работает ли mouse capture (после прайм-клика) |
| `sound.bound/plays/last` | приходит ли звук из движка |
| `fps` / `dt_ms` | только вспомогательно: без vsync FPS 300–540 |

## Привязка к видео

Драйвер записи пишет рядом с mp4 файл `<video>.sync.json`: `{"wall_utc": "…Z", "video": …, "fps": 30}`.
Та же метка времени в заголовке телеметрии даёт offset:

```
offset = sync.wall_utc − header.wall        # секунды
video_t = game_t − offset
```

`gametask-evidence.py timeline --sync <video>.sync.json --video-duration <сек>` считает это сам и выкидывает
события вне окна записи. Без `--video-duration` в отчёт попадают фазы из времени до старта записи
и из следующих прогонов, а `mean_audio_dt`/`silent_*` считаются по чужим совпадениям.

## Что ломается

* Файл читается, пока игра пишет: события после точки чтения просто отсутствуют (ложное «атак не было»).
  Останавливать игру или брать окно `--video-duration` и пересчитывать.
* `layers: []` и `anim.params: {}` — норма для Duel: `runtimeAnimatorController = null`, клипы идут через PlayableGraph.
* `audio.playing` почти всегда пуст: `PlayOneShot` короткий, выборка 20 Гц его не ловит. Смотреть `sound.plays`.
* `fps_min: 0.3` и `dt_ms: 3000` — первый кадр после загрузки сцены, а не просадка.
