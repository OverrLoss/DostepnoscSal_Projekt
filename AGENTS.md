# AGENTS.md

Język pracy: polski.

## Repozytorium

- Gałąź `main`. Autor commitów: `OverrLoss <119266256+OverrLoss@users.noreply.github.com>` lub inny kontrybutor w zależności od zalowgowanego konta lub pytaj się użytkownika przed commit.
- Zakaz dopisków o agentach/AI i znaczników `Co-authored-by` w commitach.
- Wykonuj zmiany i testuj je lokalnie; po pozytywnej weryfikacji komituj automatycznie na `main`, jeden commit na zmianę. Nie łącz wielu prób i poprawek w osobne commity/tagi.
- Podniesienie wersji, tag i Release wymagają każdorazowej zgody człowieka — zapytaj przed bumpem, nie zakładaj automatycznie. Geometrię mapy/sal nadal pokaż w danych/API/wizualnie przed wydaniem.
- Po każdym podniesieniu wersji utwórz annotowany tag `vX.Y.Z` na commicie z nową wersją, wypchnij go (`git push origin --tags`) i opublikuj GitHub Release z plikiem APK jako assetem. Tagi są punktami powrotu: `git checkout vX.Y.Z`. Przed wdrożeniem sprawdź, że tag i release dla wersji istnieją.
- Wydanie wykonuj przez `release_assets.ps1 -Tag vX.Y.Z` (bez `-Notes`): notatki bierze z sekcji bieżącej wersji w `CHANGELOG.md`, wrzuca APK oraz `web_vX.Y.Z.zip` (SPA). Serwer produkcyjny pobiera oba z Release — bez tego interfejs WWW nie zaktualizuje się przy nowej wersji.
- Zmiany w ramach jednej wersji zapisuj w `CHANGELOG.md` w sekcji bieżącego numeru; przed commitem i przed wydaniem sprawdź `git log <ostatni tag>..HEAD` oraz ten plik i dopisz brakujące pozycje, także zmiany innych kontrybutorów. Nigdy nie nadpisuj istniejących wpisów ani nie zastępuj notatek Release pojedynczym opisem ostatniej zmiany. Numeru wersji nie zmieniaj bez zatwierdzenia przez człowieka.
- Sprawdzaj `git fetch --all --prune`, `git status` i `git pull --ff-only` tylko przed commitami, pushami, merge’ami i wdrożeniami — wtedy, gdy nieaktualne repo mogłoby spowodować konflikt. PR i issue sprawdzaj tylko wtedy, gdy mogą wpłynąć na wykonywaną zmianę.

## Ścieżki i domena

- Ścieżki relatywne/dynamiczne: `%~dp0`, `$PSScriptRoot`, `os.path.dirname(__file__)`, `ANDROID_HOME`/`LOCALAPPDATA`.
- Zakaz sztywnych `C:\...` i plików poza folderem projektu.
- Domena publiczna: `https://sale.pwojtaszek.5g.in` — ruch obsługuje tunel Cloudflare na prywatnym serwerze. Konfiguracja poza repozytorium.
- Serwer produkcyjny działa na prywatnym serwerze i jest aktualizowany automatycznie po nowym Release.
- Nigdy nie commituj: `.cloudflared/`, tokenu, `*.apk`, `*.bin`, `*.db`, `__pycache__/`.

## Uruchamianie

- `server_control.ps1 {start|stop|restart|status}` — tylko lokalny serwer deweloperski (bez tunelu).
- Backend: `server/sync_server.py`, port `8081`, UDP `8082`, baza `server/rooms_backend.db`.
- Web SPA: `build/web/` jest serwowana przez backend — nie usuwać tego katalogu.

## Spójność wersji

- Aplikacja: `pubspec.yaml`, `lib/services/app_update_service.dart`, `lib/services/diagnostics_service.dart`, nagłówek w `lib/widgets/room_app_bar.dart`, fallback w `server/db/database.py`, monity w `server/deploy_apk.py`. Spójność sprawdza `scripts/check_versions.py` (uruchamiany w CI).
- `server/app_version.json` modyfikuj z Pythona lub przez `build_and_deploy.py`; UTF-8 bez BOM.
- Firmware CYD `1.3.9`: `CYD_FIRMWARE_VERSION` w `.ino`, `/api/v1/cyd-version`, `fw_ver` w `/api/v1/device/state`.
- Firmware ESP8266 `1.3.11`: stała w `.ino` i endpointy wersji w serwerze.
- Po zmianie firmware zbuduj `arduino-cli` i podmień binarkę w `server/`; rozjazd wersji powoduje pętlę OTA.

## Modele i uprawnienia

- Status sali: `free` / `occupied`. Przerwa to `occupied` + `is_break=1`, bez sesji i timera.
- Role: admin może wszystko; operator ma odczyt wszystkich sal, ale zmiany (status, przerwa, czas, osoba) wykonuje tylko we własnej sali; gość tylko podgląd.
- Blokady sali: `lock_status`, `lock_info`, `lock_layout`. Admin zawsze ma dostęp.
- Trzy sale Aula: `Aula 111`, `Aula 101_102`, `Aula 103_104`. Istniejących numerów sal nie zmieniaj bez migracji.

## Testy

- `flutter analyze`, `flutter test`, `python -m py_compile` dla modułów serwera z `.github/workflows/ci.yml` oraz `build_and_deploy.py`.
- Testy API wykonuj na tymczasowej bazie przez `DB_PATH`, nigdy na `server/rooms_backend.db`.
- Po pushu/PR sprawdzaj wynik CI; jeśli run jest czerwony, diagnozuj przyczynę, napraw i doprowadź do zielonego wyniku.

## Styl zmian

- Najmniejsza poprawna zmiana; reuse istniejącego kodu; bez nowych zależności.
- Komentarz tylko wtedy, gdy kod sam nie pokazuje dlaczego.
- Limity długości plików: cel **<= 300 linii**, miękki limit **400**, twardy limit **500** dla kodu `.py`/`.dart` (wyjątki: wygenerowane, dane/seed, jednorazowe migracje — tylko z uzasadnieniem w komentarzu/PR). Po przekroczeniu miękkiego limitu przy kolejnej zmianie wydziel moduł. Stan pilnuje `scripts/check_file_lengths.py` (baseline zacieśniany po każdym podziale, uruchamiany w CI).
- Dziel kod na moduły wg odpowiedzialności (router/serwis/model/helper/db/migracja), nie po typie pliku “na siłę”. Nową funkcjonalność dodawaj do właściwego modułu; nie rozrastaj monolitów.

## Architektura wdrożenia (od 2026-11-24)

- GitHub `main` jest jedynym źródłem kodu. Kontrybutorzy edytują repozytorium; produkcji nie zmienia się ręcznie.
- Serwer produkcyjny działa na prywatnym serwerze, jest cały czas włączony i nasłuchuje na `8081/TCP` oraz `8082/UDP`.
- Domena `https://sale.pwojtaszek.5g.in` jest obsługiwana przez tunel Cloudflare na prywatnym serwerze (port 8081). Konfiguracja tunelu i tokeny żyją poza repozytorium; do Git nie trafiają żadne dane Cloudflare.
- Auto-aktualizacja: skrypt na serwerze co kilka minut sprawdza publiczny API GitHub pod kątem nowego Release. Po jego pojawieniu się pobiera archiwum kodu i APK, wdraża do `/opt/dostepnosc-sal`, restartuje usługę i sprawdza `/api/v1/health`; przy błędzie wraca do poprzedniego stanu. Nie wymaga sekretów w repo ani self-hosted runnera.
- Baza `rooms_backend.db`, pliki `*.bin` i `*.apk` pozostają lokalne na serwerze produkcyjnym i są wykluczone z Git.
- Publikacja nowego Release jest wyzwalaczem deployu — nie wdrażamy przy każdym commicie.
