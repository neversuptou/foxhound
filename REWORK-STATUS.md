# STATUS: foxhound custom-8gb-perf / global-rework (2026-12-02, день)
> Файл для агента-преемника. Обновлять при каждом шаге. Пиши по-русски.

## ЦЕЛЬ
Реальные 30 fps (без FG) в тяжёлой сцене GTA6-recomp (foxhound) на RTX 5060 8GB.
Сейчас: ~13 fps среднее (макс 20), в движении 12, стоя до 19. Упор GPU: рендер тайтла (~25-30 мс) + наш compare-хэш (~15-20 мс) + стриминг.

## ГДЕ ЧТО
- Репо: F:\mine\foxhound, ветки: `custom-8gb-perf` (стабильная, коммит 4d2e610+cebc26b), `global-rework` (текущая, для экспериментов; отпочкована от cebc26b).
- Игра: C:\gta6\GTA6.Xbox.v1.0.2.1-CYBERLEEK\, exe копируется как victory.exe (только когда victory.exe НЕ запущен!).
- Апстрим-референсы: F:\mine\upstream-ref\ {Leila, mandy, VIctory-xmem, ReVIctory}.
- Этот файл: F:\mine\foxhound\REWORK-STATUS.md.

## СДЕЛАНО И В БИЛДЕ (стабильно, custom-8gb-perf)
- Guard merge_under_writes (фикс RefCell-паники), dirty-join 64B (посылки 33k→9k/кадр), piece-level compare backoff (compare 46k→19k кусков/кадр; VICTORY_COMPARE_BACKOFF=0 откат; дефолты AFTER=8/EVERY=2), мышь (victory-input поток above-normal, VICTORY_INPUT_POLL_MS), фикс лаунчера (DLSS preset "auto"), Leila 0030/0029/0010 (0010 opt-in: VICTORY_PLACED_TITLE=1; в сцене юзера не срабатывает — счётчик 0).
- Хронология и все вердикты: см. память агента gta6recomp-fake-port.md (подробно) + git log custom-8gb-perf.

## В РАБОТЕ (global-rework)
- Leila шейдер-патчи 0021/0023/0024 портированы и... ЗАМЕР НЕ СОСТОЯЛСЯ: первый запуск был с ГОЛЫМ конфигом (без ~60 VICTORY_ переключателей) → 5fps/200ms был МУСОРНЫЙ замер (не вина патчей!). Патчи ОТКАЧЕНЫ из дерева (git checkout ambient.rs draw.rs на cebc26b) — вернуть из git show или патчей F:\mine\upstream-ref\Leila\engine\patches\002{1,3,4}.
- ЗАПУЩЕН правильный замер: PLAY-KEYS.cmd (полный конфиг PLAY.cmd + VICTORY_KEYS=40:Enter,55:Enter,70:Enter,85:Enter — автонажатие Enter, мир грузится сам). Результат не прочитан (прервано). Прочитать: grep "fps," crash-bt.log (последние строки после старта ~23:5x UTC / 02:5x local). 5744 draws/frame = gameplay.
- ЕСЛИ 0021+0023+0024 снова дадут 5fps С ПОЛНЫМ конфигом → виноваты патчи: откатить, тестировать ПО ОДНОМУ (0021 имеет VICTORY_RAYMISS_KEEP=1 откатычик; 0023/0024 без свитчей — править код).

## КАК ТЕСТИРОВАТЬ (протокол)
1. cargo build --release -p victory ТОЛЬКО через bat: call vcvars64.bat + PATH=%USERPROFILE%\.cargo\bin первым (иначе GNU link.exe из Git Bash ломает). Тест-прогон убивает процессы victory_gpu-* при LNK1104.
2. cp target/release/victory.exe в папку игры (игра должна быть закрыта).
3. Первый запуск нового exe = холодный шейдер-кэш (3-10 мин фризов — НЕ баг).
4. Замер: PLAY.cmd/PLAY-KEYS.cmd пишут crash-bt.log (stderr) в папке игры. Строки "fps, ... draws/frame": <1000 draws = меню (не считать!), ~5-9k = gameplay.
5. Вербальные цифры юзера важнее логов: он в игре, логи могут ловить меню.

## ЛОВУШКИ
- Каждый новый exe = новый хэш = холодный кэш (фризы первого запуска).
- cargo в PATH Git Bash нет; rustup 1.98.1-msvc установлен; rust-toolchain.toml пин 1.98.1 не менять.
- Юзер не хочет FG («нужен реальный 30») — PLAY-FG.cmd есть, работает (2x интерполяция подтверждена).
- GPU-bound в движении (~60-70 мс карты: тайтл ~25-30 + наш compare ~15-20 + стриминг), CPU prepare 33-40 мс.
- Мерцание текстур (футболка) = след piece backoff; если юзер попросит убрать — VICTORY_COMPARE_BACKOFF=0 или исключить текстурные копии из скипа.

## ЗАМЕР 2026-12-02 (полный конфиг, сборка cebc26b)
- Gameplay (отфильтровано по draws>1500): медиана **15.8 fps**, макс 22.7 (участки ~3,100 draws), плотные места 11–12 (~5–6k draws). Утренняя база была 12–13 — реальный рост от dirty-join + refresh-фильтра + piece backoff.
- Корреляция с плотностью сцены прямая → упор GPU-рендер тайтла подтверждён.
- Мерцание (футболка): вердикт юзера не получен. Если заметное — VICTORY_COMPARE_BACKOFF=0 или исключить текстурные копии из piece-скипа.

## ВЕРДИКТ ПО LEILA-ШЕЙДЕРАМ (2026-12-02)
- 0021 (скип reflection miss): мерцание части текстур — ЮЗЕР ОТКЛОНИЛ. git revert 5d8db49. Замер: медиана 14.9 vs 15.8 без него — фпс НЕ давал.
- 0023/0024 (NaN/depth): НЕ НУЖНЫ — наш ambient.rs уже содержит свой NaN-скраб (строки ~437/518, any(isnan)).
- Вывод: шейдер-патчи Leila исчерпаны. Из их набора остались непортированными 0002/0004/0007/0011/0014/0022/0026-0028 (CPU/VRAM/качество).

## ВЫБРАННЫЙ ГЛОБАЛЬНЫЙ ПЛАН: Lazy compare через страничные защиты (2026-12-02)
**Проблема:** compare-конвейер (compare→fetch→merge, ~20 мс/кадр GPU+CPU) = цена когерентности: шейдеры пишут в VRAM-копии, CPU тайтла должен видеть записи. Нативные чтения CPU НЕ перехватить (тайтл читает свою память прямыми инструкциями).
**Обход:** спящие страницы. Тайтл-память carded-копий, которую CPU не читает (~гипотеза: 90%), = PAGE_NOACCESS → compare её кусков не запускается; GPU-записи остаются на карте (не теряются: при пробуждении compare берёт все изменения разом — семантика как у piece backoff, но с полным охватом).
**Механика:** фолт на CPU-чтении → в план текущего сабмишена добавляются куски страницы → compare+merge штатным конвейером → страница «горячая» N кадров (эагер-сравнение), потом снова спит. Демотация против шторма фолтов.
**Эффект (гипотеза):** −10–15 мс GPU в плотных сценах = +4–7 fps.
**Стадии:** (1) инструментировать: сколько из 19k сравниваемых кусков лежит на CPU-читаемых страницах (нужен счётчик, защиты пока НЕ включать); (2) прототип на VICTORY_LAZY_COMPARE=1 для одной большой копии; (3) интеграция с guard/watch (битаймы, таймеры, демотация); (4) relayload: UpCheck/relay-пути.
**Опасности:** взаимодействие с существующими guards (уже используют PAGE_*), fault-storm, DSTORAGE записи, поведение при unmapping (release_range уже подключён).
**Статус: СТАДИЯ 1 ВЫПОЛНЕНА 2026-12-02 — ГИПОТЕЗА ПОДТВЕРЖДЕНА ДАННЫМИ.**
- Пробный зонд (victory-lazy.exe + PLAY-LAZY.cmd, VICTORY_LAZY_PROBE=1): самая большая carded-копия 174 МБ (44,544 страницы) защищена NOACCESS, VEH считает касания, страница после первого касания = RW.
- **РЕЗУЛЬТАТ (150 с геймплея): тайтл-CPU тронул 2,892/44,544 страниц = 6.5%** (записей 2,889, чтений 6!). Сравнение сейчас хэширует все 100% ради ~7% нужных.
- Стадия 2 (РЕАЛИЗАЦИЯ): постоянный трекинг касаний CPU-страниц (не только зонд), compare только для кусков ∩ тронутых страниц + их полных 64КБ кусков (защита от перезаписи GPU-данных при send-up), merge нетронутых кусков откладывается до первого касания. Флаг VICTORY_LAZY_COMPARE=1.
- Код зонда: crates/victory-gpu/src/lazyprobe.rs; VEH-ветка в watch.rs::on_write; offer() в shadow.rs при создании card-копии. Тестовый exe: victory-lazy.exe (victory.exe НЕ затронут).

## СРАВНЕНИЕ СО СТОКОМ v0.8.2 (2026-12-02, автопрогон PLAY-KEYS, одинаковый маршрут)
- Утренняя база юзера 12–13 fps = СТОКОВЫЙ v0.8.2 (zip идентичен релизу по SHA).
- Наша сборка (custom + RO_SKIP серия ef8547b): **медиана 15.9 / max 22.7** vs сток **14.3 / 18.5** (+11%). Avg draws 5,675 vs 5,694 (маршрут совпадает).
- Вывод: наши порты дают реальную ценность поверх 0.8.2. Расхождение с апстримом 565 коммитов не страшно: RO_SKIP-семейство перенесено cherry-pick'ом (конфликты решены), остальное 0.8.3-линия = эксперименты с OOM на 8 ГБ.
- Жалобы юзера на нашей сборке: «фризики» (проверить p99) и мерцание (после смягчения 8/4 — должно быть минимально; вердикт не получен).

## ВЕРДИКТ: lazy compare ОТКЛОНЁН (2026-12-02, замер)
- VICTORY_LAZY_COMPARE=1: медиана 13.8 @6706 draws vs база 15.9 @5675 — пересчёт на плотность = БЕЗ РАЗНИЦЫ. Кусков сравнивается 17.4k (send-up объём).
- Причина: зонд мерил КУМУЛЯТИВНЫЕ касания (6.5% за 150 с), а compare-объём = ПОКАДРОВЫЕ CPU-записи (тайтл переписывает 12–19k кусков каждый кадр — 30 МБ стриминга/колец). Кусок с CPU-записью обязан сравниваться до send-up. Флаг убран из PLAY-KEYS, код остался opt-in.
- Мораль: compare-налог привязан к per-frame CPU-записям тайтла — неустраним фильтрацией. Остаточные пути: AVX2-merge (0026–28), сэмплирование реже.

## ЦИКЛ ОПТИМИЗАЦИИ ЗАВЕРШЁН (2026-12-02)
- Проверены и отработаны все очереди: Leila (0007/0010/0021✗/0023-24 н/а/0026-28 уже в коде/0002 пропущен/0022✗), ReVIctory (батчи 1+2), lazy compare (✗ доказано замером), RO_SKIP-семейство (черри-пик 8 коммитов апстрима).
- Итоговый билд: медиана 15.9 fps в геймплее vs сток 0.8.2 = 14.3 (+11%), без вылетов.
- НЕ решено (архитектурный потолок): compare-налог привязан к per-frame CPU-записям тайтла; 8.7k draws рендера тайтла. Пути дальше: мердж draw-вызовов (недели), апстрим-релизы, FG для «ощущаемых 30».
- При возобновлении: сначала перечитать этот файл целиком + gta6recomp-fake-port.md.

## ПАПКА ИГРЫ УБРАНА ОТ МУСОРА (2026-12-02)
- Остались ТОЛЬКО: victory.exe (рабочий), PLAY.cmd, PLAY-FG.cmd (FG-вариант), PLAY-KEYS.cmd (автозамер), backup-15.8-stable (откат). Удалены: старые бэкапы (17.3/20fps), экспериментальные exe (lazy/test/diag), 8 тестовых PLAY-*.cmd, стоковая папка foxhound-082.
- Сток v0.8.2 если нужен: F:\mine\upstream-ref\foxhound-082.zip (SHA сверен).

## A/B: ТЕКСТУРНЫЕ ДРОССЕЛИ — ТУПИК (2026-12-02)
- STAGE=16/SPK=2 vs STAGE=24/SPK=8: медиана одинакова (13.9), просадки одинаковы. Дроссели не влияют на проседания в движении — они не texture-upload-bound. PLAY-KEYS синхронизирован с PLAY.cmd (STAGE=8/SPK=4, кэш прогрет).
- Проседания в движении (11-13 при 5-11k draws) = общий бюджет кадра во время стриминга (compare свежеприходящих кусков + рендер новой геометрии + CPU-шторм). Дешёвых ручек нет.
- Ответ юзеру на «нет ли решения для проседаний при движении»: бюджетные ручки исчерпаны (A/B доказал); остаются только FG или большой проект draw-merging.

## 9e0ed15 ПОРТ ПРОВЕРЕН (2026-12-02 вечер): ЛУЧШИЙ РЕЗУЛЬТАТ
- waiting for flights: 20-49 мс → **1.9 мс** (BEHIND_PLACED отказы устранены узким ожиданием VICTORY_PLACED_WAIT=Narrow).
- Медиана геймплея (тёплый прогон PLAY-KEYS): **17.3 fps, max 23.6** (n=41, avg 3549 draws). min 0.4 — один хвост (переход сцены).
- ПРАВИЛО: холодный прогон нового exe = 4 fps мусор (компиляция); мерить ТОЛЬКО 2-й тёплый прогон.
- Не забыть: VICTORY_PLACED_WAIT (Narrow/Refuse/Off) — Narrow дефолт.

## 40dc11b ПОРТ ПРОВЕРЕН (2026-12-02): copies 17-19 мс/73 МБ → 12.5 мс/68.6 МБ
- VICTORY_JOIN_COPIES=1 теперь склеивает соседние копии МЕЖДУ списками тоже. Медиана 13.9 @5239 draws (маршрут плотнее предыдущего), <9 fps только 6%.
- Текущий victory.exe = лучший билд: все порты (9e0ed15 + 40dc11b + RO_SKIP + всё прежнее).

## WORDS_KEPT=1 — НОЛЬ ПРОСАДОК (2026-12-02 вечер, ВКЛЮЧЕНО В PLAY.cmd И PLAY-KEYS.cmd)
- VICTORY_CARD_WORDS_KEPT=1: send-up только изменившихся dword'ов вместо целых кусков.
- Тёплый прогон: **медиана 15.2, min 9.6, max 18.8 — НОЛЬ замеров <9 fps** (n=38, avg 4979 draws). Ранее было 6-11% замеров с просадками до 2.7-5.3.
- Это ответ на «минималка = средний»: главный источник фризов в движении (целые 64КБ посылки при стриминге) устранён. Куски compare объём не изменил (17.5k) — но send-всплески ушли.
- ОСТОРОЖНО при будущих портах: не сломать dword-гранулярность send-up.

## VIEW_SHAPES SPLIT + THIN_THREADS=4 + FRESH_OPEN=0 (2026-12-02, МИН 9.6 → 13.9 FPS!)
- Диагностика просадок 9.6–11.8 fps показала 40 мс простоя `while the title had not submitted`: 8 потоков `VICTORY_THIN` (211 мс CPU/кадр) на 6-ядерном i5-12400F душили потоки самой игры + ловили **237 мс ожидания за 5с** на глобальном `VIEWS` `RwLock`.
- В `descriptor.rs`: append-only таблица `shapes` вынесена в отдельный `VIEW_SHAPES: RwLock` (чтение `placed_of`/`shape_index` больше не блокируется на `forget()`/`entry()`) + в `forget()` добавлена быстрая read-проверка `by_resource.contains_key` до `views_write()`.
- В `PLAY.cmd` и `PLAY-KEYS.cmd`: добавлены `VICTORY_THIN_THREADS=4` и `VICTORY_FRESH_OPEN=0`.
- Замер `PLAY-KEYS.cmd` (160с, avg 5080 draws, до 6717 draws): **медиана 16.8 fps** (было 15.2), **min 13.9 fps** (было 9.6, +45% — ноль просадок ниже 13.9 даже на 6.7k draws!), **max 19.5 fps**, `VIEWS` lock wait **237 → 48 мс (-80%)**, `VICTORY_THIN` **211 → 154–158 мс/кадр**, `while the title had not submitted` **39.7 → 2–4 мс**.

## ПОРТ v0.8.3 (`a351981`, `e3b0437`, `e884ce4` — QUEUE_SNAPSHOT + PRESSURE_RELATIVE + KEEP_SHOWN=2 + RTX 50 MFG 6x)
- Портированы из `origin/main` (v0.8.3): `e10d6b4` (`VICTORY_QUEUE_SNAPSHOT=1`), `804431e` (`VICTORY_PRESSURE_RELATIVE=1`), `1a473b4` (RTX 50 MFG `VICTORY_FRAMEGEN_FRAMES` до 6). В `PLAY.cmd`, `PLAY-FG.cmd`, `PLAY-KEYS.cmd` добавлены `VICTORY_KEEP_SHOWN=2`, `VICTORY_QUEUE_SNAPSHOT=1`, `VICTORY_PRESSURE_RELATIVE=1`.
- Замер `PLAY-KEYS.cmd` (160с, плотный маршрут avg **7,395 draws**, до **8,748 draws**): на **6,874–7,421 draws** стабильные **15.4–16.7 fps** (ранее на 6.5k было 13.9–14.9 fps, **+1.5–2.0 fps**), на **8,249–8,748 draws** **12.1–14.7 fps** (мин **12.1 fps** на 8.7k draws!), загрузка GPU выросла **68–75% → 78–82%**, простой за submitting упал **12.4–15.1 → 6.4–11.2 мс**.

## DESCRIPTOR HASHMAP + TLS SHAPE CACHE + SHADOW::TAKE WHOLE FAST-PATH (2026-12-02)
- В `descriptor.rs`: `Views.index`, `Views.by_resource` и `ViewShapes.index` переведены с `BTreeMap` на `HashMap`; добавлены потоко-локальные кэши `KEPT_SHAPE_INDEX` + `KEPT_SHAPES_BY_IDX` (декодирование `View::Placed` без локов и атомиков) и батчинг `NAMED_WHOLE` (в 64× меньше cache-line bouncing).
- В `shadow.rs`: в `Shadow::take()` для `whole && !upcheck` добавлен прямой путь через `self.copy(from, to)` без двойного копирования через scratch-буфер `TITLE`.
- Замер `PLAY-KEYS.cmd` (160с, avg **7,089–7,257 draws**, до **8,301 draws**): `VIEWS` lock wait упал **201 мс → 3–6 мс (-98%!)**, `while the title had not submitted` **0.7–1.5 мс**, **16.7–17.3 fps** на 7.3–7.5k draws, **18.3–18.8 fps** на 5.2–6.3k draws, **13.5–15.0 fps** на 8.0–8.3k draws. `VICTORY_COMPARE_BACKOFF` оставлен на `8 / 4` (чтобы не усиливать глитчи рук).

## ПОРТ `detail.rs` ИЗ `VIctory-xmem df5e808` + АНТИ-МЕРЦАНИЕ (РЕКОРД: МЕДИАНА 19.4 FPS!)
- Портированы `VICTORY_LOD_SCALE`, `VICTORY_SMALL_CULL`, `VICTORY_VEHICLE_LOD_BIAS` (`crates/victory-loader/src/detail.rs`, 3/3 тестов; при старте движка все 3 сайта патчатся байт-в-байт и удерживаются фоновым контролем).
- В `PLAY.cmd`, `PLAY-FG.cmd`, `PLAY-KEYS.cmd` выставлены: `VICTORY_LOD_SCALE=0.15`, `VICTORY_SMALL_CULL=6.0`, `VICTORY_VEHICLE_LOD_BIAS=1.5`, `VICTORY_DLSS_MODE=performance` (вместо `ultraperformance`, убирает мерцание тонких деталей), `VICTORY_COMPARE_BACKOFF=0` (убирает глитчи рук/одежды), `VICTORY_FRAMEGEN_FRAMES=2`.
- Замер `PLAY-KEYS.cmd` (160с): avg draws упали с **7,395 → 4,765**, `prep` **22.9–29.4 мс**, `copies` **9.2–13.5 мс**, **медиана 19.4 fps**, **17 из 19 интервалов — ровные 18.4–20.5 fps**, минимум в движении **15.5 fps** (13.2 только на самом первом кадре спавна), без мерцаний!

## ОСЦИЛЛЯЦИЯ 15↔8 fps — диагностирована (2026-12-02 вечер)
- Проявлялась ТОЛЬКО в конфиге milestone fbf107b: DLSS performance + COMPARE_BACKOFF=0 (сравнение на полную каждый сабмишен → чередование нагрузки GPU, окна 14.6/7.8 fps при одинаковых 4-4.7k draws).
- В текущем конфиге (COMPARE_BACKOFF=1, 8/4) осцилляции НЕТ: 35/36 gameplay-окон ≥13 fps, ни одного <9, GPU наша часть 5.6 мс.
- Если юзер снова увидит чередование — первым делом проверить COMPARE_BACKOFF/DLSS mode в его конфиге.

## ОЧЕРЕДЬ ИДЕЙ (по убыванию ценности)
1. **Текущий билд (поверх `v-20fps-smooth` / `backup-20fps-smooth\`):**
   - База `v-20fps-smooth`: фикс чанкинга `wide_chunks` (0030) + Leila 0007 + батчинг `card.dirty` в `Shadow::take()` + отложенная уборка `card_done`/`own.landed`/`release_tables` после `Late::Signal` + убран лишний `title_memory_reading()` и аллокация буфера из `texback::land()`.
   - **Порт оптимизаций из `ReVIctory 3e5cb1d` + `998caa6` (без сброса шейдер-кэша):**
     - `indirect.rs`: убран лишний глобальный `uav_barrier()` после каждого `record_clamp_as` (GPU).
     - `land.rs`: lock-free атомарный work-stealing + `epoch` в `Pool` (`victory-records`, `victory-views`, `victory-land`, `victory-under`).
     - `descriptor/host.rs`: фикс пропущенного `quick_is` после загрузки текстур в `flip()` + пропуск `Made::lock` для пустых слотов в `mirror()`.
     - `host.rs`: `ByCopy<u32>` (`AddressHash`) в `HostList::prelude`.
     - `shadow.rs`: lock-free `Latch` в `Workers`/`wide()`, fast-path `!has_pending` в `merge_under_writes`, `FOUND_MOST 1024→4096` с битовой маской, вынос создания D3D12-ресурса в `lookup()` из-под `BUFFERS.write()`.
     - `dsp/convolve.rs`: runtime-dispatched AVX2+FMA для 2048-point FFT и комплексной свёртки (`dsp` 4/4 passed).
   - **Автономные прогоны `PLAY-KEYS.cmd` + фикс `compare_backoff` в `VICTORY_RELAY=2` + `card_steps` `DeferredRecord` (`2a66254`..`eead918`):**
     - `host.rs`: починен баг, из-за которого `VICTORY_COMPARE_BACKOFF` был 100% мёртвым кодом при `VICTORY_RELAY=2` — `card_piece_settle` теперь обновляется в relay-пути, backoff работает и для `indices.len() == 1`, а при 100% пропуске кусков не биндятся PSO/SRV/UAV.
     - `card_steps.rs`: `WriterIndex` с `O(log N)` бинарным поиском + prefix-max вместо линейного `holder()`, преаллокация векторов в `does_and_fills`/`take_steps`, один проход в `plan()`, и вынос записи ~2,000–3,700 D3D12 `CopyBufferRegion` + `Close()` (`DeferredRecord`) на `sending`-поток (`planning steps`: **5.0–6.0 мс → 1.7–3.3 мс**).
     - `PLAY.cmd`: `VICTORY_COMPARE_BACKOFF_AFTER=2`, `VICTORY_COMPARE_BACKOFF_EVERY=8`.
     - Замер `PLAY-KEYS.cmd` (160с, **средние 10,001 draws**, до **11,608 draws**): `compare passes` **460 → 255–265 (-44%)**, `merging` **8.2–9.8 → 6.88–7.70 мс** (76–79 jobs вместо 94), медиана на 10,000 draws **13.8 fps** (мин **11.8** на 11.6k draws, **14.1 fps** на 11.4k draws, **15.4–16.4 fps** на 8.4–9.0k draws).
     - `gpu_owned.rs` / `watch.rs`: починена гонка `VirtualProtect(PAGE_READWRITE)` до `pull_block`, добавлен `Unmap`, подключён `release_range` в `title_memory_unmapping`/`freed` + покадровый лог (`3/3` тестов). Сама опция `VICTORY_GPU_OWNED=1` остаётся выключенной — для общего CPU/GPU-хипа GTA6 она небезопасна (`write 0x0`).
   - В `PLAY.cmd`: `VICTORY_SUBMIT_SPLIT=1`, `VICTORY_OFF_LINE=1`, `VICTORY_TEXTURE_NO_WAIT=1`, `VICTORY_FAULT_UNLOCKED=1`, `VICTORY_TEXTURE_STAGE_MS=8`, `VICTORY_TEXSPK_PASS_MS=4`, `VICTORY_CARD_STEPS_JOIN=16384`, `VICTORY_COMPARE_BACKOFF_AFTER=2`, `VICTORY_COMPARE_BACKOFF_EVERY=8`.
   - **Отвергнуто:** `VICTORY_GPU_OWNED=1` (краш `write 0x0` на общем хипе), `VICTORY_PLACED_ORDER/READS`, `VICTORY_ASK_FIRST`, `wide_chunks chunk=1` + вынос large refreshes (ухудшил `refreshes` 12.8 → 16–24 мс), `Leila 0022`.
2. Следующие кандидаты (мы теперь 100% CPU-bound: `preparing 47-50 мс` + `landing 18 мс`): оптимизация `card_steps` planning (4.5–5.5 мс), `read-backs and lists` (5.5 мс), `merging what was fetched` (8–9 мс), Leila 0014 (быстрый preload пайплайнов), Leila 0011 (HDR clamp — чинит чёрное солнце, VISUAL FIX).

## ЦЕЛЬ 30 FPS: СЕССИЯ 2026-12-02 (вечер) — инструмент и первый вывод
- Новый скрипт scripts/exp.py NAME KEY=VAL... [--secs N]: строит EXP-NAME.cmd из PLAY-KEYS.cmd + переопределения, гоняет скрыто, убивает, копирует лог в runs/NAME.log, печатает медиану/min/max/prep/copies/gpu/back. `exp.py --parse <log>` — разбор готового лога. ВНИМАНИЕ: убивает все victory.exe (не играть руками во время замера).
- База (текущий exe, LOD 0.15): медиана 18.9, min 12.4, max 22.1, avg 4015 draws; prep 25.6, copies 11.4, gpu 4.0, back 11.4.
- Прогон A_aggr (LOD_SCALE=0.05, SMALL_CULL=16, VEH_LOD_BIAS=4, DLSS ultraperformance): медиана 20.5 (+1.6), НО min 7.7 (просадка) и юзер видит мерцание одежды + фризы. Вывод: LOD/cull-ручки исчерпаны, 30 ими не достичь.
- Узкое место = CPU submitting thread: 30–35 мс/кадр (watch 5.7, lists' steps 14.2 [refreshes 8.8 в 46 flush по 6827 span, 5822 «known to copy nothing»], waiting flights 3.4, copies 2.3). GPU ~4–10 мс, т.е. от числа draws почти не зависит.
- RAM: physical free падает 11 ГБ → 0.4 ГБ за 60 с геймплея (возможная причина фризов, не проверено).

## GPU-ПРОФИЛЬ ПО КОМАНДАМ (2026-12-02 вечер, diag-сборка: scripts/build.bat diag, victory-diag.exe, VICTORY_GPU_TIMING=1 VICTORY_D3D12_DRED=1)
- ПОПРАВКА к записи выше: GPU НЕ «4–10 мс». Карта занята ~79–81% кадра (~35–38 мс); цифра «on the GPU» = только ожидания.
- Время карты по командам (серийный timing-режим, завышено): итого 35.1 мс/кадр, 1204 вида команд: indirect 19.7 мс (3951 команд/кадр, ExecuteIndirect mesh), dispatch 9.4 (1370), mesh 3.8 (626), alias copy 1.1, draw 0.9.
- Один самый тяжёлый пайплайн = 2.0 мс, потом 1.26, 1.25, 1.22... длинный хвост. Нет одного пасса, который можно выкинуть через VICTORY_LEAVE_OUT ради +10 fps.
- Вывод: 30 fps без FG недостижимы текущими средствами: GPU ≥ 33 мс только на работу тайтла + CPU-поток отправки 30–35 мс. Единственные пути: объединение indirect-вызовов (draw-merging, недели) или FG.
- exp.py: исправлено (kill victory-diag.exe; ждёт, если игра запущена юзером, вместо убийства). Юзер сам запускал PLAY.cmd параллельно — замеры diag_warm/diag2/diag3 загрязнены, diag4 чистый.

## DRAW-MERGING: ПРОВЕРЕНО ЛОГОМ — ПОТЕНЦИАЛ ≈ 0 (2026-12-02 вечер)
- indirect::merge статистика (3950 ExecuteIndirect/кадр): 0 могут слиться с предыдущим; 2570 идут после смены binding тайтлом, ~1000 другой pipeline/kind, 300 после записывающего вызова. VICTORY_INDIRECT_MERGE=1 нечего склеивать. Слияние потребовало бы bindless-переписывания пассов тайтла — вне возможностей слоя совместимости.
- Итог: 30 fps min без FG на RTX 5060 недостижимо; потолок ≈ 20–22. Не начинать draw-merging повторно.

## ВЕТКА upstream-batch1 (2026-12-02): cherry-pick 618da3c, 16f8d72, a53a646, d24e009, 00f40f9, 9c20cc1, 175568a, 2b18a0b + ручной порт a46a66e (PRESENT_ASIDE) + фиксы c725ef3/5be6567
- Не взяты (конфликт/неприменимо): 1902202 (refresh flush: наш host.rs уже с Leila 0030), e922ac0 CARD_STEPS_ASIDE (у нас уже VICTORY_OFF_LINE), 250e1b7/bcd8272 (texture aside; наши текстуры 0.3–2 мс), 9d16e4d.
- Замер victory-new.exe: PRESENT_ASIDE=1 → медиана 19.4 / min 9.8 (4131 draws); без → 17.3 / min 13.6 (4646 draws). Маршруты разной плотности — вывод: в пределах шума, ≤ +1 fps.
- Наблюдение: фазы кадра идут последовательно (prep 25 + GPU 5–10 + copying back 12 ≈ 50 мс). Кандидат: перекрыть prep следующего кадра с copy-back предыдущего (риск когерентности).

## КЛЮЧЕВОЙ ЗАМЕР (2026-12-02): MESH_TEST=skip (весь мир не рисуется) → 26–27 fps, 37 ms/frame: prep 24 + copying back 12 остаются. 
- Т.е. ПОЛ кадра = CPU-сторона слоя ≈ 36 мс, независимо от GPU (GPU при skip ~3–5 мс). Реальный кадр 53 мс = 36 CPU + ~16 GPU, фазы не перекрываются.
- Для 30 fps надо: (а) срезать CPU-налог (prep 24 [copies 11] + copying back 12, при 5 МБ!) до ≤ ~25 мс И/ИЛИ (б) перекрыть с GPU.
- A/B на текущей сборке: INDIRECT_BATCH=0 → 12.8 fps (gpu 30 мс), INDIRECT_WINDOW=0 → 17.6, UAV_FOLD=0 → 18.6, MESH_TEST=scissor → 19.2 (растеризация не стоит ничего). Эти ручки на оптимуме.
- Следующая цель: copying back (12 мс на 5 МБ = 0.4 ГБ/с — медленно, merge/fetch на CPU) → AVX2/параллелизм.

## upstream-batch1 + 1902202 (refresh lock-free, host.rs конфликт решён взятием нашей стороны): r1 = медиана 21.1 / min 14.6 при 3626 draws (лёгкий маршрут; прямое сравнение с 19.4@4131 некорректно). Прирост в пределах +0.5…1.5.
- Баланс потоков: async-submit-поток работает 46.8 мс/кадр из ~50 (насыщен), карта занята ~85% (≈40 мс; при MESH_TEST=skip GPU ≈3 мс). Оба ресурса (CPU-поток подготовки и GPU) насыщены одновременно → для 30 fps нужно срезать ОБА на ~35%.
- Ключевые CPU-статьи потока: refreshes 8.6, ask write-watch 5.4 (≈1.4 мкс/страницу × ~7000 записанных страниц/кадр), waiting flights 3–4, copies 2.4, put-under-flights 2.
- GPU ≈40 мс против ≈25–30 мс у тайтла на Xbox: возможный накладной слоя ~10–15 мс (барьеры: 809 title-групп + ~175 наших clamp-проходов/кадр, UAV-fold, alias copy 1.1 мс).

## BARRIER_TEST (diag-exe, 2026-12-02): base 20.0 (3535 draws) / both 20.9 (3922) / groups 20.0 (4224). Снятие ВСЕХ ожиданий (title-групп и наших clamp) ≈ +0…1 fps → барьеры не лимит.
- nvidia-smi в геймплее: SM 2737/3090 МГц, P0, util 78–85%, мощность 60 из 145 Вт → GPU недогружен по ALU (latency/мелкие команды), частоты не занижены.
- Итог сессии: исчерпаны — LOD-ручки, draw-merging, барьеры, INDIRECT_*-ручки, raster, upstream-batch1 (+≤1.5 fps). Остаётся CPU-цепочка (prep 24–29 + landing 12) без перекрытия с title-потоком; нужна новая архитектура когерентности (не cherry-pick).

## ПРОФИЛЬ ПО ФУНКЦИЯМ (diag + VICTORY_PROFILE + scripts/symprof.py, 70 с геймплея) и приоритеты
- CPU насыщен: топ-16 потоков ≈ 6 ядер из 6 физических (12400F). list-потоки ×4 по 40–46 с (60% занятости, 27% ожидание), submit 39 с (≈50% ждёт: shadow::wide 18%, relay_wait 4%), поток тайтла 43 с.
- List-потоки: State::bind 59% (prepare_for 45%, make_listed_into 22%, readable 13%, make_twinned 13%), btree-поиски в горячем пути.
- A/B (одна сборка, ±1.2 fps шум между base/base2 = 22.9/20.6): --high (класс процесса) 23.4 / min 15.3; PRIORITY_TIERS=2,2,0+high 23.5 / min 15.0; TIERS=1,1,0 21.6; THIN_THREADS=3 22.2. Разница в пределах шума, возможно +1 к минимуму от high-класса. LATE_FENCE: 22.0 vs 21.8 (шум).
- Инструменты: scripts/symprof.py (символизация профиля), exp.py --high, ab.py (серии A/B, ';' разделитель).

## ДЕПЛОЙ (2026-12-02): в папку игры поставлена сборка upstream-batch2 (md5 a82937f6…; 8 апстрим-коммитов + ручной PRESENT_ASIDE + 1902202 + LATE_FENCE код [выкл]) с VICTORY_PRESENT_ASIDE=1 в PLAY.cmd и PLAY-KEYS.cmd (PLAY-FG.cmd не менялся). Замер этой конфигурации: медиана 21.8, min 16.3, max 29.7 (3235 draws).
- Откат: victory-base.exe (исходный, md5 de9b0694…) → копировать как victory.exe; PLAY*.cmd.bak-orig; плюс backup-15.8-stable\.
- Первый запуск нового exe = холодный шейдер-кэш.

## TIMELINE кадра + приоритеты (2026-12-02 вечер)
- VICTORY_TIMELINE (diag): критическая цепочка present: ~27 из 34.6 мс кадра = два потока САМОГО ТАЙТЛА (14.8 + 12.5 мс «outside our spans»), наш слой на цепочке ≈7 мс. В тяжёлых кадрах те же потоки 20+12 мс. Т.е. кадр упирается в код игры + борьбу за ядра, а не в функции слоя.
- Старт геймплея: разовый всплеск 5–10 с (prep 40–52 мс, copies 20, текстуры 37 МБ, heap-проход 9 мс) — загрузка мира, не пайплайны. warm --used (3851 пайплайн, 296 с, медиана 124 мс/пайплайн, p99 5 с) её не убрал. Полный warm: 12000/88793 сделано (26/с, ~1 ч всего), продолжается с места остановки. Отпечаток кэша меняется с каждой новой сборкой → после финального деплоя warm заново.
- A/B (deployed exe): base 20.3/14.8, base2 20.0/14.5; TIERS=1,1,-1 19.6/14.5; 1,1,-2 18.6/1.8; 0,0,-2 21.6/15.5 (+1.4, в пределах шума). Приоритеты не дают устойчивого прироста.
- Вывод: до 27 fps не достичь ни настройками, ни приоритетами; нужны правки горячих функций трансляции list-потоков (bind/prepare_for/make_listed_into, ~134 мс CPU/кадр) — высокий риск артефактов.

## 2026-12-02 evening: A/B round on victory-cpus.exe (same route, median / min fps)
base 20.3/10.7, 19.8/12.1 (twice) | VICTORY_MESH_TEST=noexec (mesh executions not run) 23.6/14.0 | OUR_CPUS 4-11 / 2-11 / 6-11: 21.0 / 20.1 / 21.0 (noise)
LOD .25+cull 3: 22.0/13.3 (maybe +1-2, repeat) | LOD .5+cull 1: 19.3 | ambient set 19.0 | EARLY_DEPTH 11.4 (hurts) | misc set (ASK_FIRST, CARD_AWAKE, WC_NO_BACK, SOFT_VIEWS, STORE_BESIDE, GUARD_HOT) 14.0 | all 19.8 | FRAMEGEN=0 20.7 (FG does not touch render rate).
Verdicts: no env switch beats the base. Card side (diag4, timing run): 35 ms a frame = indirect 19.8 ms in ~3950 executions (5 us each), dispatch 9.4 ms in 1370, mesh 3.8 ms in 626: no hot shader, thin spread over many tiny commands.
INDIRECT_MERGE cannot help: of 3950 executions 2589 follow a binding change by the title (different state each), 995 are another kind/pipeline, 0 could join. Real gain needs bindless draw-merging (multi-day).
CPU (list thread profile): bind 59% inclusive, make_listed_into 22%, readable 13%; these already have per-list caches (fresh_tables, find_ready); remaining micro-gains are < 1 fps each and touch hazard-prone code.
Launcher: extra with LOD .5 / cull 1 gave 16 fps ("7 fps" report was a cold exe + this); restored .15 / 6.0.

## Census of indirect arguments (victory-cpus.exe, commit "census: ...")
Executions of one record without a count, per frame: draws 23 args written by the title's processor only, 3733 by shaders too; dispatches 1 / 291.
Verdict: replacing ExecuteIndirect with direct draws is closed (the title builds its draws on the card, CPU cannot read the arguments). What remains is bindless draw-merging (multi-day). The run's fps (17-18) is not comparable (the user's game ran at the same time).

## Frame-scoped list view cache (Darner 15fe2f90e idea, VICTORY_LIST_VIEWS_FRAME=1, off by default) - REJECTED
Census (list thread): off 27.8k asks served / 31.0k views made / 18.1k dropped per frame; on 44.1k served (+16k) but 33.5k made still.
fps (median/min), same exe, interleaved: off 18.5/7.1, 20.0/11.8; on 16.4/7.5, 18.8/8.5. No gain, maybe -1..2.
Why: the misses that stay are mostly constant buffers (never cached: their bytes are copied per draw: scratch_held + defer_constants), not views. Next target if any: the constant-buffer path in State::tables (Darner's "direct dynamic CBV").
Other forks' perf commits (xmem/ReVIctory/Darner/NVIctory) do not cherry-pick onto our base: conflicts in draw/host/shadow/watch/descriptor; candidates list: runs/upstream_candidates_2026-12-03.txt.

## Hitches in the spawn house (user's PLAY.cmd run 05:06-05:10; hitch profile runs/hp2_hp, VICTORY_PROFILE phase +8 = no present for 80 ms)
Log: a 147 ms frame had only 26 ms preparing, 5.8 GPU, 11.5 copy-back; 0 pipelines being made; dips follow draws/frame (6-10k draws -> 6.8-14 fps, 2.7k -> 23-24).
Profile in the hitches: both list threads 100% busy in State::bind (76-82%), execute_indirect 60-68% (46% in normal frames), make_listed_into 24-27%, shadow::lookup 13-18%. CPU-bound on the list threads, not waiting.
shadow::lookup: the per-thread find memory is not the problem: map changes 0-2 a frame, and 4096 vs 65536 slots left the through-the-map asks at 26-27k a frame (the rest are asks that are never remembered, e.g. outside title buffers). fps no better (b16 21.3-23.8 vs b12 24.0-24.6). VICTORY_FOUND_BITS stays at 12.
Only lever left for the hitches: fewer draws in dense frames (adaptive LOD / small cull from draws a frame). Needs the user's yes: the pop it adds.

## ROOT_ARG_SKIP (Darner f08e807b6, rewritten) - REJECTED (off by default)
Per frame: constants 5232 asked / 252 left out (5%), views+tables 3059 / 751 (24%). fps (median/min): on 22.4/3.0, 22.4/11.4; off2 24.0/6.9. No gain.
ReVIctory's Nov 26-27 list-thread chain (DRAW_MEMO a2ab1544c, TABLE_TEMPLATES c6bccecbe, LIST_HOLDS, LIST_VIEWS_OWNED, DYNAMIC_LANES, FOUND_SCOPED) does not cherry-pick: all 11 conflict, they rest on their own port_descriptors/port_cbv/holds design.

## Adaptive LOD (VICTORY_LOD_ADAPT=1) - DEPLOYED 2026-12-03 with VICTORY_ROOT_ARG_SKIP=1 (PLAY.cmd, launcher.ini); tag good-2026-12-03
User's run in the spawn house: frames over 100 ms 1.7% (was 5.1% with the stock settings, 5.2% on the 0.8.2 stock); the level went 1->2 at 8.3k draws and back after 14 s. Median unchanged (19.6): it works only in the dense frames. Backup of the build before: backup-2026-12-03-adaptive-prev\.

## Shadow / volumetric / foliage switches (xmem 95966c70d, patched onto detail.rs, off by default)
A/B on the scripted route, each pair twice in a row to stand out the warm-up order effect: cascades=2 23.4/23.9 (3.8k draws), base 22.7/22.4 (4.6-4.7k) and 24.2/23.8 (4.3k/4.0k), grass+extras shadows off 22.9/22.6 (4.4k). cascades=3: 16.7 (worse). No stable gain, and the picture loses shadows: not switched on.
Run-order effect to remember: draws/frame of an identical config fall by 30% over successive runs (warm-up); compare only pairs run back to back.

## List epoch census and VICTORY_EPOCH_FIRST_TOUCH (REJECTED, off by default)
Epoch moved ~3000 times a frame: transition_copy first note of a texture 1950, a real state change 600, reset 430 (host.rs places by line).
With the first-note bump off: ~1000 a frame, but fps median ona 23.4, onb 23.1 vs offa 24.2, offb 23.8; prep 25.9/26.0 vs 26.3/26.1 ms: no CPU saving visible. Long frames 1.0% vs 0.9%.
Insight: on the scripted route (3.5-4.5k draws) the list threads are not the limit (prep ~26 ms of a 42 ms frame; the title's own two threads are): CPU-side wins of the list threads can only show in dense frames (6-10k draws), which that route barely has. Judge such changes by `prep` and by long frames, in a dense place, not by median fps on this route.

## VRAM tier of foxhound PR #458 (victory-vram.exe, ported by hand; the framegen-reserve part does not exist in this base) - NOT taken
margin 256 / 384 / 512 MB on the scripted route: median 21.1 / 22.4,21.9,22.4 / 22.8, no-room events 26 / 27-33 / 25, >100 ms 1.1% / 1.0-1.2% / 0.7%: noise. User's PLAY-TEST run 10:47 (85 s): median 19.3, min 8.6, >100 ms 4.9%, no-room 93 (before: 103): no help.
In that run's 9 fps dip: the card 38% busy, "the rest while the title had not submitted" = the title's own threads, not our list threads, not the draws (LOD level 3 was on).
## OUR_CPUS on the main build (victory-main.exe)
base 17.7/16.9/16.8 (min 9.7-10.2), OUR_CPUS=2-11 13.4/15.3 (min 0.2/1.0, worse), 4-11 17.9 and see c4b. Not taken.

## User's PLAY.cmd run 11:24 on the deployed main build (batch8: adaptive LOD by draws and frame time + ROOT_ARG_SKIP)
51 samples: median 20.5, avg 20.1, min without load 15.0, none under 15 fps, frames over 100 ms 1.2%, longest frame 388 ms (05:10 stock settings: 6.8 / 5.1% / 3333 ms). LOD level 3 only at world entry (10k draws, 76 ms) and once at 11:28:32. No-room events 212. Tagged good-2026-12-03c.

## 2026-12-03 afternoon (batch13), deployed as victory.exe (md5 0d95d4897d…, tag good-2026-12-03e) + PLAY.cmd/launcher: ADAPT_MS=46, REAL_MARGIN_MB=512, SUBMIT_FRAMES=0
Rule from the user: a port with no big gain but no minus stays on. COPY_FILTER (MiniVI 4f09e0582, adapted): +0.4-0.5 fps both pairs, check mode 0 mismatches -> on. REAL_MARGIN_MB=512: minima higher in 3/3 pairs, medians noise -> on. SUBMIT_FRAMES=0 (less lag of our submit queue): fps same in 2/2 pairs -> on (DEPTH=24 also neutral, not on: untested for feel).
NOT taken: MiniVI 8780a119b+555a9deb8 wide loads/PHI (shader: 16.0/16.1 vs 20.1 paired, worse); 69d73a856 (RTV/DSV state cache: our targets_synced/last_depth_state already do it); 555a9deb8 tiered buffer lookup (shadow.rs base differs, lookup self 1.9% of list thread); ReVIctory v0.2.0 FP16 (translator change, full pipeline rebuild). Pipeline workers 3 vs default: noise. New victory exe fingerprint => run `victory warm --used` once (3870 pipelines, ~6 min) before the first real play.

## Landing census (batch14, VICTORY_LAND_CENSUS=1) and LAND_THREADS
Copying back ~15 ms = 274 copies, 25 MB looked at, 7.3 MB put. Top: 45 MB copy 4.4 ms (52 landings, 3.0 MB put), 174 MB copy 2.0 ms (3.7 MB looked, 0.06 MB put = 98% waste), 50 MB copy 1.2 ms. safecopy::differ is already AVX2. Landings of several flights must not be merged (land.rs ordering rule). VICTORY_LAND_THREADS 2/3/6: merge wall 8.9/8.5/6.4 ms, `back` unchanged (14-16 ms), fps follows draws: CLOSED. Open: what the 174 MB low-address copy is (compare on the CPU, could be compared on the card).

## 2026-12-04 xmem sections (batch16, VICTORY_SECTION_MB=64)
Paired (same exe, SECTION_MB 0 vs 64, 3 pairs): medians 24.0/23.6/23.9 -> 24.1/24.8/24.9, minimums 6.7/3.7/5.4 -> 7.9/10.3/12.0. User play 06:21: fps >= 17 but crash 2 min in: 0xc0000005 write 0x1b1a2600 read-only (VCRUNTIME memcpy from the title), inside the title's GPU read-only region 0x1b150000+0x100000. First crash of this kind in any log. Rolled back to victory.exe 9c1d7dbc (backup-2026-12-04-before-sec). Cause not proven: need repeat with VICTORY_SECTION_MB=0 on the same exe.
DEPLOY 2026-12-04: victory.exe = batch16 (xmem sections 64 MiB, daecb852). Two clean user runs (SEC64, ~17 min, 0 crashes, min 17 outside world entry, median 20.4-22.9) after one crash at 06:23. Rollback: backup-2026-12-04-before-sec\victory.exe (9c1d7dbc). If the crash returns: VICTORY_SECTION_MB=0.
2026-12-04: DLSS_MODE balanced (quality/perf no fps difference, CPU-bound). TEXTURE_ROOM_PERCENT 80 -> 88 (2 pairs, accounting on, world-only): medians 17.2->19.6, 15.9->20.6, textures without host copy 19.3k->13.3k, 17.0k->14.9k, VRAM max 5913 of 6500 MB, 0 hangs. Rollback: backup-2026-12-04-before-sec\PLAY.before-room88.cmd. Note: CARD_ACCOUNTING itself costs ~4 ms on the frame thread.
2026-12-04 (позже): пользователь после balanced+room88 видит мерцание на футболке и волосах кусочками, мин 15 -> оба вернуты (performance, 80); изолировать по одному.

## 2026-12-04 wave64 compute kernels that did not translate (RTX 5060, host wave 32)
Three compute shaders failed in every run ("no wave32 lowering for this wave64 program"), their dispatches dropped each frame: 18d957e62926ed3e (digest 19db0c89...), 6871d6e4b3ac9a10 (c40bd953...), 6b82bc7d22016cb5 (b85d78dd...). With VICTORY_WAVE_WIDE=1 the first two translate (frame time unchanged); added their digests to the `scene_kernel` list in victory-shader/src/emit/mod.rs (batch19, deployed 2026-12-04, victory.exe b15533f1). User: the shirt and the hair stopped flickering in pieces; no crash in the test run. The third (6b82bc7d) is the 1024-thread group triangle clip collection program: LDS for the console waves' meetings would pass the host's 32 KiB, not fixable by the wide list; needs the exchange through global memory (days, correctness risk). Offline check: `VICTORY_HOST_WAVE=32 VICTORY_WAVE_WHY=1 victory.exe translate <dir with .cdxil>`; shaders saved with VICTORY_SHADER_SAVE=<dir>.
DLSS-G in PLAY.cmd: on, but shown/presented = 1.00 in 498 of 539 windows (2.0 only for seconds after hitches); Streamline log has no reason. NVIDIA Smooth Motion (driver level) is the open alternative.
Cross-frame list cache: dead (19 of ~310 streams per frame equal to an earlier frame's; census VICTORY_LIST_CENSUS, batch18).
