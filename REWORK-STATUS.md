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

## ОЧЕРЕДЬ ИДЕЙ (по убыванию ценности)
1. **Текущая лучшая база (`299e180` / `a14e595`, без 0022):** фикс чанкинга `wide_chunks` в 0030 + Leila 0007 (`refreshes` 22–35→12–14 мс, на ~9.6k draws **15.2–15.8 fps**, макс 17.1).
   - **Отвергнуто сегодня:**
     - `VICTORY_PLACED_ORDER=1` + `VICTORY_PLACED_READS=1` (удвоили `card_steps` 6.9k→12.8k fills, медиана 12.8, фризы до 6.6 — убрано из `PLAY.cmd`).
     - `VICTORY_ASK_FIRST=1` (`refreshes` улетели в 52–150 мс, просадки до 4–6 fps — убрано из `PLAY.cmd`).
     - `Leila 0022` (снятие 651 МБ резерва RT на 8 ГБ RTX 5060 сдвинуло VRAM к свопу драйвера: `on the GPU` вырос до 23–44 мс, медиана упала 15.2→14.0 — `git revert ac77774`).
     - `VICTORY_COMPARE_BACKOFF_AFTER=4 / EVERY=4` (откачено в `PLAY.cmd` на дефолт `8/2`).
2. Следующие кандидаты: разбор `waiting for title memory to hold still` (провалы в движении при ремаппинге памяти), Leila 0014 (быстрый preload пайплайнов), Leila 0011 (HDR clamp — чинит чёрное солнце, VISUAL FIX).
3. Глобально: мердж draw-вызовов в нашем слое (8.7–13.5k draws/кадр — большой проект).
