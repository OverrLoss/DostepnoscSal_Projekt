# Historia zmian

Wpisy w sekcji bieżącej wersji opisują zmiany wprowadzone bez podnoszenia numeru wersji. Dopisuj nowe pozycje, nigdy nie usuwaj ani nie nadpisuj istniejących. Przed commitem i przed wydaniem sprawdź `git log <ostatni tag>..HEAD` i uzupełnij brakujące wpisy — także zmiany innych kontrybutorów. Notatki Release powstają z tej sekcji.

## 1.3.36 (2026-12-14)

- Autodeploy: Release bez wymaganych assetów (APK + SPA) jest pomijany z komunikatem zamiast serii nieudanych wdrożeń i restartów; test harnessa zaktualizowany.
- Wydanie: usunięty roboczy draft Release — pozostaje sama wersja 1.3.36+41 z tagiem `v1.3.36`; Release powstanie po zbudowaniu APK i SPA.
- Wydanie: podniesienie wersji do 1.3.36+41 i tag `v1.3.36`; publikacja Release oczekuje na APK oraz SPA (draft oznaczony „APK BRAK — do zbudowania”).
- CI: Dependabot ograniczony do miesięcznych aktualizacji patch/minor (major bumpy ignorowane); zamknięte PR-y major dla `actions/checkout`, `actions/setup-python` i `cupertino_icons`.
- Dokumentacja: aktualizacja statusu wdrożenia po wydzieleniu akcji urządzenia.
- Refaktor Fluttera: dialogi wymuszonego odświeżenia i kodu urządzenia w `lib/widgets/device_actions.dart` — `room_main_screen.dart` z 877 do 792 linii.
- Dokumentacja: aktualizacja statusu wdrożenia po wydzieleniu dialogu nazwy.
- Refaktor Fluttera: dialog zmiany nazwy użytkownika w `lib/widgets/nick_dialog.dart` — `room_main_screen.dart` z 940 do 877 linii.
- Dokumentacja: aktualizacja statusu wdrożenia po rozszerzeniu testów autodeployu.
- CI: test autodeployu sprawdza także rollback kodu, gdy health nie odpowiada po restarcie (marker i poprzedni kod zachowane) — `scripts/test_deploy_harness.sh`.
- Naprawa: dezaktywacja użytkownika (`is_active: false`) odpina go od sali — czyści `users.room_id` i `rooms.operator_id`, więc nieaktywny operator nie blokuje przypisania.
- Testy: dezaktywacja i ponowna aktywacja operatora z przypisaniem sali (`test_admin_consistency_contract.py`).
- Testy: spójność administracyjna — odrzucanie operatora z nieistniejącą salą, przejmowanie sali przez nowego operatora, przenoszenie przypisania, czyszczenie sesji/urządzeń/operatora przy usuwaniu sali (`test_admin_consistency_contract.py`).
- Naprawa: korekta przypisania nowego operatora — walidacja sali przed zapisem użytkownika, nowy operator zachowuje przypisanie (poprzedni commit czyścił je omyłkowo).
- Naprawa: spójność przypisań operatorów — tworzenie operatora dla nieistniejącej sali odrzucane (400), nowy operator odpina poprzedniego z tej samej sali, edycja użytkownika nie zostawia dwóch operatorów na jednej sali.
- Naprawa: usuwanie sali kończy aktywne sesje i odłącza operatorów oraz urządzenia (brak osieroconych rekordów).
- Testy: spójność przypisania operatora sali — synchronizacja `users.room_id`, odbieranie uprawnień poprzedniemu operatorowi, czyszczenie przypisania, odrzucanie nieistniejącej roli (`test_operator_assignment_contract.py`).
- Naprawa: zmiana operatora sali przez `PATCH /api/v1/admin/rooms/{id}` synchronizuje `users.room_id` — poprzedni operator traci przypisanie i uprawnienia, nowy je otrzymuje; nieistniejący/wrong-role operator jest odrzucany.
- Dokumentacja: aktualizacja `AGENTS.md` (nagłówek wersji w `room_app_bar.dart`, uprawnienia operatora, skrypty kontrolne) i `DEVELOPER_GUIDE.md` (pełny zakres CI).
- Testy: kontrakt publicznego widoku sal — brak pól wewnętrznych, filtry pięter (Parter z garażem), szczegóły, aktywna sesja w podglądzie, widoczność sal dla ról (`test_public_rooms_contract.py`).
- Testy: limit aktywnej sesji (admin, walidacja, 403 dla operatora, nieaktywna sesja) i heartbeat urządzenia (aktualizacja `last_seen_at`, wymagany token) — `test_sessions_heartbeat_contract.py`.
- Testy: kontrakt publicznej rejestracji wyświetlaczy — idempotentny claim, walidacja, kod publiczny po rotacji, rozwiązywanie kodu, ponowny claim po usunięciu (`test_public_devices_contract.py`).
- Testy: walidacja danych wejściowych — limity sal, urządzeń, wydarzeń, przydziału oprowadzających, kolejności sal i haseł ustawień (`test_validation_contract.py`).
- Bezpieczeństwo: limity długości i zakresów pól we wszystkich żądaniach administracyjnych — sale (nazwa/opis/pojemność/pozycja), urządzenia, wydarzenia, przydział oprowadzających, kolejność sal, hasła ustawień.
- Dokumentacja: aktualizacja statusu po naprawie i testach firmware (136 testów backendu).
- Testy: kontrakt firmware — wersje ESP32/ESP8266 i aliasy, `firmware_url`, cache-control, 404 przy braku binarki, pobranie pliku z licznikiem metryk (`test_firmware_contract.py`).
- Naprawa: spójne rozpoznawanie układu ESP8266 na endpointach firmware — alias `chip=wemos` zwraca teraz `chip: esp8266` i poprawny `firmware_url` (wcześniej raportował `esp32` przy pobieraniu binarki ESP8266).
- Dokumentacja: aktualizacja statusu po pobieraniu APK i uzupełnieniu dokumentacji.
- Refaktor Fluttera: pobieranie APK w `lib/utils/apk_download.dart` — `room_main_screen.dart` z 978 do 940 linii.
- Dokumentacja: `TEST_PLAN.md` — health 200/503, nagłówki bezpieczeństwa i cache, ochrona ścieżek SPA, limity żądań i walidacja użytkowników; aktualne polecenia testów i kontroli CI.
- Dokumentacja: `API_REFERENCE.md` — health 200/503 `degraded`, walidacja użytkowników, limity żądań (`429 RATE_LIMITED`), nagłówki bezpieczeństwa i polityka cache SPA.
- Dokumentacja: aktualizacja statusu po testach urządzeń ESP (131 testów backendu).
- Testy: kontrakt zarządzania urządzeniami ESP — rejestracja, lista, rozwiązywanie kodu parowania, audyt, rotacja tokenu/kodu, edycja i usuwanie, 403 dla operatora (`test_devices_admin_contract.py`).
- Dokumentacja: aktualizacja statusu po karcie instrukcji ESP i testach danych sal.
- Testy Flutter: unikalność numerów i pięter danych początkowych sal oraz formatowanie znacznika aktywności (`test/initial_rooms_test.dart`).
- Refaktor Fluttera: karta instrukcji sprzętowej w `lib/widgets/esp_guide_card.dart` — `esp_devices_dialog.dart` z 504 do 442 linii.
- Dokumentacja: aktualizacja statusu po wydzieleniu danych sal i kafelka sterownika.
- Refaktor Fluttera: kafelek sterownika ESP w `lib/widgets/esp_device_tile.dart` — `esp_devices_dialog.dart` z 704 do 509 linii.
- Refaktor Fluttera: dane początkowe sal w `lib/data/initial_rooms.dart` — `room_database_helper.dart` z 904 do 747 linii.
- Dokumentacja: aktualizacja statusu po wydzieleniu dialogów sterowników ESP.
- Refaktor Fluttera: dialogi rejestracji sterownika i tokenu w `lib/widgets/esp_device_dialogs.dart` — `esp_devices_dialog.dart` z 920 do 704 linii.
- Dokumentacja: aktualizacja statusu po podziale API sal i urządzeń.
- Refaktor Fluttera: API urządzeń ESP w `lib/services/devices_api.dart` (usunięty nieużywany stub `setRemoteFloorAvailability`) — `room_sync_service.dart` z 1005 do 851 linii.
- Refaktor Fluttera: API sal (odczyt, statusy, blokady, geometria, kolejność) w `lib/services/rooms_api.dart` — `room_sync_service.dart` z 1292 do 1005 linii.
- Dokumentacja: aktualizacja statusu po podziale serwisu synchronizacji.
- Refaktor Fluttera: API administracyjne (użytkownicy, ustawienia) w `lib/services/admin_api.dart` — `room_sync_service.dart` z 1367 do 1292 linii.
- Refaktor Fluttera: API oprowadzających i wydarzeń w `lib/services/guide_api.dart` — `room_sync_service.dart` z 1419 do 1317 linii.
- Dokumentacja: aktualizacja statusu po wydzieleniu menu widoku i map pięter.
- Refaktor Fluttera: widoki map pięter i karta piętra w `lib/widgets/floor_map_views.dart` — `room_main_screen.dart` z 1145 do 978 linii.
- Refaktor Fluttera: menu „Widok” w `lib/widgets/view_menu_bar.dart` — `room_main_screen.dart` z 1267 do 1145 linii.
- Dokumentacja: aktualizacja statusu po wydzieleniu listy sal i panelu „Moja sala”.
- Refaktor Fluttera: panel „Moja sala” w `lib/widgets/my_room_panel.dart` — `room_main_screen.dart` z 1412 do 1220 linii.
- Refaktor Fluttera: lista sal z wyszukiwarką i filtrami w `lib/widgets/rooms_list_view.dart` — `room_main_screen.dart` z 1555 do 1412 linii.
- Dokumentacja: aktualizacja statusu po testach sal i wydzieleniu górnego paska (125 testów backendu).
- Refaktor Fluttera: górny pasek ekranu w `lib/widgets/room_app_bar.dart` — `room_main_screen.dart` z 1879 do 1555 linii.
- Testy: kontrakt zarządzania salami przez administratora — tworzenie/duplikat, edycja, blokady vs operator, pozycja/układ/ścieżka, kolejność, reset pozycji, usuwanie, 403 dla nie-admina (`test_rooms_admin_contract.py`).
- Dokumentacja: aktualizacja statusu po testach wydarzeń i walidacji użytkowników (118 testów backendu).
- Bezpieczeństwo: walidacja pól użytkownika (login, hasło ≥8 znaków, rola, długości) i minimalna długość nowego hasła przy resecie; testy kontraktowe zarządzania użytkownikami (`test_users_admin_contract.py`).
- Testy: kontrakt wydarzeń oprowadzających — uprawnienia, tworzenie/listowanie, walidacja dat i sal, usuwanie, filtr wydarzeń przeszłych (`test_events_contract.py`).
- Dokumentacja: aktualizacja statusu po dialogach, lokalizacji i podziale ekranu głównego.
- Refaktor Fluttera: dialog ustawień systemowych w `lib/widgets/sync_settings_dialog.dart` — `room_main_screen.dart` z 2279 do 1879 linii.
- Refaktor Fluttera: dialog logowania klasycznego w `lib/widgets/auth_dialog.dart` — `room_main_screen.dart` z 2584 do 2279 linii.
- Dokumentacja: aktualizacja statusu po wydzieleniu dialogów i testach autodeployu.
- CI: `scripts/test_deploy_harness.sh` testuje autodeploy na atrapach (pełne wdrożenie, pominięcie po markerze, brak APK, zły sha256 z rollbackiem) i jest uruchamiany w workflow.
- Refaktor Fluttera: dialog logowania w zakładkach w `lib/widgets/tabbed_auth_dialog.dart` — `room_main_screen.dart` z 2761 do 2584 linii.
- Refaktor Fluttera: dialog wydarzeń oprowadzających w `lib/widgets/guide_events_dialog.dart` — `room_main_screen.dart` z 2918 do 2761 linii.
- Dokumentacja: aktualizacja statusu po wydzieleniu WebSocketa i helperów HTTP.
- Refaktor Fluttera: budowa URL-i i nagłówków API w `lib/services/sync_http.dart` z testami — `room_sync_service.dart` z 1454 do 1419 linii.
- Refaktor Fluttera: klient WebSocket w `lib/services/realtime_ws.dart` z testem backoffu — `room_sync_service.dart` z 1546 do 1454 linii.
- Dokumentacja: aktualizacja statusu po podziale mapy Fluttera.
- Refaktor Fluttera: kafelek dodatkowej sali w `lib/widgets/room_map_content.dart` — `interactive_floor_map.dart` z 1356 do 1314 linii.
- Refaktor Fluttera: zawartość sali rysowanej na mapie w `lib/widgets/room_map_content.dart` — `interactive_floor_map.dart` z 1483 do 1356 linii.
- Refaktor Fluttera: paintery i clipper mapy w `lib/widgets/map_painters.dart` — `interactive_floor_map.dart` z 1573 do 1483 linii.
- Dokumentacja: aktualizacja statusu po refaktorach Fluttera i bramce limitu długości plików.
- Refaktor Fluttera: legenda mapy w `lib/widgets/map_legend.dart` — `room_main_screen.dart` z 2988 do 2918 linii; zaktualizowany baseline limitu długości.
- Refaktor Fluttera: pasek statystyk i układ „statystyki obok widoku” w `lib/widgets/stats_banner.dart` — `room_main_screen.dart` z 3096 do 2988 linii.
- CI: `scripts/check_file_lengths.py` pilnuje twardego limitu 500 linii — nowe pliki muszą się mieścić, a istniejący dług może tylko maleć (baseline w skrypcie).
- Refaktor Fluttera: karta sali wydzielona do `lib/widgets/room_card.dart` (widget bez stanu, callbacki) — `room_main_screen.dart` zmniejszony z 3335 do 3096 linii.
- Dokumentacja: aktualizacja statusu wdrożenia (podział backendu, rotacja haseł, 104 testy).
- Testy: izolacja stanu współdzielonej bazy testowej (limity i sesje przywracane po modułach), poprawny import w testach rotacji haseł.
- Bezpieczeństwo: rotacja wspólnego hasła oprowadzających/operatorów unieważnia stare hasło w kontach utworzonych na jego podstawie; testy `test_password_rotation_contract.py`.
- Refaktor: endpointy limitów i ustawień systemowych przeniesione do `server/routes/settings.py`; `rooms.py` zmniejszony z 512 do 339 linii (poniżej limitu z AGENTS.md), kontrakt API bez zmian.
- Dokumentacja: aktualizacja statusu wdrożenia po testach modelu/pluralizacji/SVG i migracji haseł.
- Refaktor: parser ścieżek SVG w `lib/utils/svg_path.dart` z testami (mniejszy `interactive_floor_map.dart`, fundament pod edycję geometrii).
- Refaktor: odmiana polskich rzeczowników w `lib/utils/plural_pl.dart` z testami jednostkowymi (mniejszy `room_main_screen.dart`).
- Bezpieczeństwo: hasła w formacie `pbkdf2_sha256$600000$...` (OWASP); starsze hashe (100 000 iteracji) nadal działają i są automatycznie migrowane przy logowaniu; testy `test_password_hash_contract.py`.
- Wydania: `build_and_deploy.py` blokuje build przy niespójnych wersjach (`scripts/check_versions.py`) i ma flagę `--check-versions-only` do szybkiej kontroli.
- Dokumentacja: aktualny zestaw poleceń weryfikacji przed wydaniem w `DEVELOPER_GUIDE.md` (ruff, `check_versions.py`, `e2e_smoke.py`, kopia bazy, CI).
- Bezpieczeństwo: limity długości pól logowania (`username` ≤64, `password` ≤128) chronią przed kosztownym hashowaniem; wygasłe tokeny sesji są usuwane przy starcie; testy w `test_rate_limit_contract.py` i `test_auth_tokens_contract.py`.
- Dostępność: skalowanie tekstu ograniczone do 0,9–1,3 (duże czcionki systemowe nie rozbijają mapy), wyższy kontrast tekstów podpowiedzi.
- Aplikacja: adres serwera i APK w jednym miejscu (`lib/app_config.dart`) zamiast powtórzeń w czterech plikach.
- Testy: jednostkowe testy modelu sal i kolorów statusów (`test/room_model_test.dart`) — mapowanie pól, przerwa, alert, blokady, priorytet kolorów.
- CI: Dependabot dla zależności Pythona, Fluttera i GitHub Actions (tygodniowe PR, bez automatycznego merge).
- Dostępność: karty sal mają etykietę semantyczną (numer, nazwa, status, także blokada/przerwa/przekroczony czas) dla czytników ekranu.
- Aplikacja: pojedyncze ładowanie danych (single-flight) i debounce wyszukiwania 300 ms — mniej zapytań sieciowych przy pollingu i zdarzeniach WebSocket.
- Aplikacja: subskrypcje WebSocket są zapisywane i anulowane w `dispose` (`guide_screen`, `room_sync_service`) — koniec wycieków i podwójnych listenerów po reconnectach.
- Narzędzia: `server/e2e_smoke.py` uruchamia teraz dokładnie te same testy co CI (`unittest discover`) na tymczasowej bazie, zamiast nieaktualnej listy modułów.
- Cache SPA: pliki `*.js`/`*.wasm` z `?v=<versionCode>` dostają `max-age=31536000, immutable`, a `index.html` i pliki bez wersji pozostają `no-store` (mniej pobierania, bez powrotu białego ekranu).
- HTTP: nagłówki bezpieczeństwa (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`, HSTS za HTTPS), kompresja gzip i CORS bez `allow_credentials` przy wildcard; testy `test_http_headers_contract.py`.
- WebSocket: limit 200 połączeń (nadmiarowe zamykane kodem 1013) i równoległy broadcast z czyszczeniem zerwanych połączeń; testy `test_realtime_contract.py`.
- PWA/iOS: ikona Apple 180×180 bez przezroczystości, `viewport`, ujednolicone kolory i `id`/`scope`/`lang` w manifeście; dokumentacja PWA i builda macOS (bez podpisu Apple) w README; dodane `PrivacyInfo.xcprivacy` dla iOS/macOS.
- Baza: tryb WAL, `busy_timeout=5000` i `synchronous=NORMAL` dla połączeń (mniej blokad przy równoległych zapisach); pliki `*.db-wal/-shm` w `.gitignore`; testy `test_db_config_contract.py`.
- Obserwowalność: rzeczywiste `traffic_metrics` w `/api/service-info` (żądania 2xx–5xx, średni/maksymalny czas odpowiedzi, pobrania APK/firmware, aktywne WebSockety); ukryta pełna ścieżka bazy; testy `test_metrics_contract.py`.
- Bezpieczeństwo: wspólny helper autoryzacji sal (`ensure_room_control`) — operator tylko własna sala, guide bez zmiany limitów i bez ingerencji w salę innego oprowadzającego, urządzenie tylko własna sala (zamyka IDOR); testy `test_authorization_contract.py`.
- Dokumentacja: decyzja o `lock_layout` (flaga informacyjna, edycja układu tylko dla administratora) i aktualizacja API/roadmapy.
- Bezpieczeństwo: tokeny sesji są przechowywane jako SHA-256, a jawne tokeny z istniejących baz są migrowane bez wylogowywania; logout i refresh działają na hashu; testy `test_auth_tokens_contract.py`.
- Baza: `server/backup_db.py` (kopia przez `sqlite3.backup`, `integrity_check`, retencja kopii) uruchamiana przed restartem w autodeployu; testy `test_backup_contract.py` i naprawiony docstring `restore_backup.py`.
- Bezpieczeństwo: usunięte seedowanie demo-urządzeń ze znanymi tokenami i domyślne tokeny w firmware; hasło startowego administratora można ustawić przez `SERVER_ADMIN_PASSWORD` (fallback `admin123` tylko dewelopersko, z ostrzeżeniem); testy `test_seed_credentials_contract.py`.
- Bezpieczeństwo: limiter prób w pamięci dla logowania, logowania w zakładkach i parowania urządzeń (429 z `retry_after_seconds`), zerowany po udanym logowaniu; testy `test_rate_limit_contract.py`.
- Aplikacja: poprawna pusta odpowiedź serwera zastępuje lokalną kopię cache (zamiast przywracać stare sale), lista przefiltrowana nadal tylko ją uzupełnia.
- Aplikacja: aktualizacja jest proponowana tylko dla nowszego `versionCode` (koniec propozycji downgrade przy starszej wersji na serwerze); test `test/app_update_service_test.dart`.
- Dokumentacja: aktualizacja wersji w README, przewodniku, planie testów i API oraz statusów roadmapy (naprawione luki limitów, otwarte hashowanie tokenów i `lock_layout`).
- CI: `unittest discover` zamiast ręcznej listy modułów (nowe pliki testów są uruchamiane), `ruff check` z przypiętą wersją, `compileall`, kontrola spójności wersji (`scripts/check_versions.py`), składnia skryptu deployu, `concurrency`/`permissions`/`timeouty`; naprawa 14 błędów linterskich.
- System: `GET /api/v1/health` sprawdza bazę danych i zwraca 503 `degraded` przy awarii, więc autodeploy poprawnie robi rollback; test `test_health_contract.py`.
- Walidacja: limit domyślny nie może przekraczać maksymalnego (ustawienia globalne i limity sal), a limit sesji jest przycinany do maksimum; testy w `server/tests/test_limits_contract.py`.
- Wydania: `release_assets.ps1` tworzy Release jako draft i publikuje go po uploadzie (weryfikacja tagu, obowiązkowe APK i SPA, kontrola rozmiarów); `deploy_from_github.sh` przerywa przy niekompletnym Release, weryfikuje sha256 assetów, blokuje równoległe wdrożenia (`flock`), przy rollbacku przywraca tylko kod (baza zostaje) i sprawdza SPA po restarcie.
- Naprawa: podwójne kodowanie polskich znaków w `server/db/{seed,schema,migrations}.py` — świeża baza ma poprawne kondygnacje (`Piętro`, `Garaż podziemny`) i nazwy sal; migracja naprawia istniejące teksty, testy regresyjne kodowania.
- Bezpieczeństwo: fallback SPA blokuje path traversal (`realpath`/`commonpath`) i zwraca JSON 404 dla nieistniejących ścieżek `/api/*`; test regresyjny w `server/tests/test_security_contract.py`.
- Audyt: dokument `PROPOZYCJE_USPRAWNIEN.md` z priorytetyzowanymi usprawnieniami (P0–P3), dowodami w kodzie i planem wdrożenia; bez zmian funkcjonalnych.

## 1.3.35

- Naprawa: `build_and_deploy.py` wersjonuje również adres `flutter_bootstrap.js?v=<versionCode>` w `index.html`, więc przeglądarka pobiera świeży bootstrap z nowym `mainJsPath` zamiast trzymać starszy plik z cache.
- Weryfikacja lokalna: przeglądarka ładuje `main.dart.js?v=40` i `flutter_bootstrap.js?v=40`, brak błędów konsoli, mapa renderuje się poprawnie.

## 1.3.34

- Naprawa: biały ekran SPA po wydaniu 1.3.33. Cloudflare cache'ował odpowiedź fallbackową JSON pod `/main.dart.js` (`cf-cache-status: HIT`) z czasów błędnych ścieżek — fallback zwraca teraz nagłówki `no-cache/no-store`.
- Wydawanie: `build_and_deploy.py` wpisuje wersjonowany `mainJsPath: main.dart.js?v=<versionCode>` do `flutter_bootstrap.js`, więc każdy Release pobiera nowy plik z pominięciem cache.

## 1.3.33

- Naprawa: po przeniesieniu `database.py` do `server/db/` ścieżki oparte o `__file__` wskazywały na `server/` zamiast katalogu projektu. `WEB_DIR` prowadził do `server/build/web`, przez co strona główna zwracała komunikat API zamiast SPA — przywrócono poprawne `BASE_DIR`, `PROJECT_ROOT`, `WEB_DIR`, `DB_PATH` i `APP_VERSION_FILE`.
- Zasady repozytorium: zmiany są testowane lokalnie i commitowane automatycznie; o podniesieniu wersji i Releaseu decyduje człowiek.

## 1.3.32

- Geometria: sala 107 (`room-1-29`) połączona z poligonem `room-1-31` — zamiast kształtu litery L z wycięciem sala ma teraz pełny prostokąt. `room-1-31` usunięty z rzutu i oznaczony jako poligon usunięty, żeby nie powstawała osobna pusta sala.
- Refaktor serwera: moduły `server/core/`, `server/db/`, `server/routes/`, `server/tests/`; `server/sync_server.py` pozostaje punktem wejścia i eksportuje `app`, `get_db_direct`, `init_db`.
- CI: poprawiona lista `py_compile` po podziale serwera i zasada sprawdzania wyniku workflow po każdym pushu/PR.
- Dokumentacja: `README.md`, przewodnik deweloperski, plan testów, dokumentacja API i roadmapa zaktualizowane do nowej struktury i wersji.
- Zasady repozytorium: limity długości plików i podział na moduły domenowe w `AGENTS.md`.

## 1.3.31

- Refaktor serwera: `server/sync_server.py` rozbity na shim aplikacji i moduły domenowe (`database.py`, `db_init.py`, `db_schema.py`, `db_migrations.py`, `db_seed.py`, `deps.py`, `realtime.py`, `device_helpers.py`, `schemas.py`, `utils.py`).
- Endpointy API wydzielone do routerów: `routes_public_auth.py`, `routes_rooms.py`, `routes_guide.py`, `routes_admin.py`, `routes_devices_admin.py`, `routes_devices_runtime.py`, `routes_system.py`; zachowany dotychczasowy kontrakt API i punkt wejścia serwera.
- Kompatybilność: `sync_server.py` nadal eksportuje `app`, `get_db_direct`, `init_db`; `database.py` ma lazy re-export nazw przeniesionych do warstwy init/seed.
- Jakość: CI rozszerzone o nowe moduły serwera w `py_compile`, `ruff.toml` uzupełniony o reguły B008 dla routerów FastAPI; testy kontraktowe serwera i testy Flutter przechodzą.

## 1.3.30

- Firmware CYD: krótki kod urządzenia wyświetlany na ekranie; wersja 1.3.9 zgodna z serwerem (brak pętli OTA).
- Firmware ESP8266: kod parowania w panelu WWW i odświeżanie po rotacji z panelu administratora; wersja 1.3.11.
- Wydawanie: binarki firmware jako assety Release pobierane przez auto-deploy; skrypt deployu aktualizuje się sam z `main`.
- Narzędzia: zbiorczy test E2E API i odtwarzanie bazy z kopii.
- Dokumentacja: spójne wersje aplikacji i firmware.
- Wydawanie: `release_assets.ps1` obsługuje istniejący Release i pomija assety; błąd pobrania firmware przerywa auto-deploy z rollbackiem.

## 1.3.29

- Identyfikacja urządzeń krótkim kodem, panel administratora i poprawki uprawnień/blokad z gałęzi `feature/device-qr-pairing`.
- Logowanie w zakładkach włączane przez admina: oprowadzający (tylko hasło), operator (sala + wspólne hasło), admin (login + hasło). Tryb klasyczny z szybkimi profilami zachowany.
- Przydział wolnych sal dla oprowadzających: liczba osób grupy, współdzielenie sali w ramach `capacity`, wydarzenia z wymuszeniem sali i odświeżanie licznika czasu.
- „Jedna sala" pokazuje na całym ekranie panel w stylu operatora.
- Blokada sal 1–7, Portierni, Kafeterii, 24–32, 18–20, 123–125, 109 i 107 dla nie-administratorów.
- Nowe kolory sal: pomarańczowy dla zablokowanych i niebieski dla przerwy; legenda mapy rozszerzona.
- Górny pasek i kontrolki widoku zwinięte do menu: „Widok" (mapa/lista, piętro, jedna sala, TV, opcje admina) oraz jedno menu akcji; na górze zostają tylko rola, status i „..." .
- Przejęcie ekranu TV/kiosk z panelu administratora: pokazanie kodu urządzenia lub krótkiej wiadomości, czas trwania i zwolnienie ekranu; ekran odświeża się przez WS `device.updated` lub co 30 s.
- Wymuszone odświeżenie aplikacji bez zmiany wersji: admin wysyła token i komunikat; web przeładowuje stronę, Android odświeża dane i pokazuje komunikat.
- Firmware: krótki kod urządzenia wyświetlany na ekranie CYD i w panelu WWW ESP8266; wersje podniesione do 1.3.9 (CYD) i 1.3.11 (ESP8266).
- Narzędzia: zbiorczy test E2E API, odtwarzanie bazy z kopii i poprawiona detekcja Pythona w `server_control.ps1`.
- Wydawanie: binarki firmware są assetami Release i są pobierane przez auto-deploy razem z APK oraz SPA.
- Naprawa: wersja firmware CYD zgodna z serwerem (1.3.9) — brak pętli OTA; kod parowania zapisywany do pamięci tylko przy zmianie. Dokumentacja wersji firmware uaktualniona.
- ESP8266: kod parowania odświeżany z serwera co 5 min, więc rotacja kodu w panelu admina pojawia się też w portalu urządzenia; przy braku rejestracji urządzenie wykonuje `claim`.
- Auto-deploy: skrypt na serwerze pobiera najnowszą wersję z `main`, bez ręcznej podmiany pliku.
- Repozytorium: lokalne katalogi `Academic-Scheduler-main/` i `backup/` wykluczone z Git.

## 1.3.28

- Przywrócenie wszystkich zmian układu sal i interfejsu (mapy parteru i piętra, edycja linii sal, nowe ikony PWA) przy numerze wersji 1.3.28.
- Infrastruktura wydawania: GitHub jako źródło kodu, automatyczne wdrożenie na prywatnym serwerze po nowym Release, tunel Cloudflare poza repozytorium.
- Self-update: pobieranie APK przy każdej różnicy wersji między telefonem a serwerem, także przy wersji starszej.
- Usunięcie wewnętrznej ściany w sali 7 na parterze (`room-0-12`).
- Dokumentacja: opis infrastruktury uogólniony do prywatnego serwera z tunelem Cloudflare, bez szczegółów hostingu.
- Mapa wypełnia całą dostępną przestrzeń karty (skala wg większego wymiaru, proporcje przez FittedBox); górny limit skali podniesiony do 6.0.
- Usunięto puste marginesy płótna mapy (wysokość 520→340, przesunięcie planu 118→8); etykieta piętra przeniesiona w prawy górny róg z tłem.
- Powrót do dopasowania całego planu do okna (skala wg mniejszego wymiaru) — cała mapa jest widoczna naraz, bez przewijania.
- Uprawnienia: operator widzi wszystkie sale (zmiany nadal tylko w przypisanej sali). Przełącznik „Jedna sala" z wyborem pokoju dostępny dla każdej roli, zapisywany w ustawieniach widoku.
- Przydział wolnych sal dla oprowadzających (warstwa serwerowa): rola `guide`, `guide_id` w sesjach, endpointy `guide/me|assign|next|release` oraz `admin/guides`, audyt i WS. Konflikt zajęcia sali zwraca 409 zamiast 500.
- Globalny przełącznik `guide_assignments_enabled` w ustawieniach systemu — po wyłączeniu endpointy `guide/*` zwracają 403 `FEATURE_DISABLED`.
- Testy kontraktu przydziału na tymczasowej bazie przez `DB_PATH` (`server/test_guide_contract.py`).
- Identyfikacja urządzeń krótkim kodem: nowe pola `device_type`/`pair_code_hash`/`pair_code_hint`, endpointy `resolve`/`get`/`audit`/rotacji kodu i tokenu, kod w widoku TV i panelu sterowników, dashboard administratora z zakładkami (status, limity, blokady, przypisanie, token i operator, audyt). Bez kamery i nowych zależności.
- Testy kontraktu API: izolacja bazy przez `DB_PATH`, aktualizacja numerów sal po migracjach (`Aula 103_104`), zgodność oczekiwań dla gościa (`403 FORBIDDEN`) oraz nowe przypadki identyfikacji i rotacji urządzenia.
- Automatyczne przypisywanie kodu TV/kiosk przez serwer (`POST /api/v1/public/devices/claim`, `GET /public/devices/{client_id}/code`), odświeżanie kodu na wyświetlaczu po rotacji oraz wydzielony terminal administratora w nagłówku i menu; usunięto ręczne ustawianie kodu na TV.
- Naprawa: kod TV jest ponawiany (`claim`) gdy serwer był niedostępny przy starcie lub gdy zmieniono adres serwera; zapis do pamięci następuje dopiero po udanym zapisie w preferencjach, a widok TV odświeża się natychmiast przez notifier.
- Naprawa: automatycznie zarejestrowane TV/kioski nie są już pokazywane jako sterowniki ESP w trybie parowania; panel sterowników klasyfikuje urządzenia po `device_type`, nie po nazwie, i nie oznacza kiosków etykietą Auto-OTA.
- Naprawa: publiczny `POST /public/devices/claim` jest odporny na równoległe żądania z tym samym `client_id` i na kolizję kodu — zamiast 500 zwraca idempotentny wynik lub 409 po wyczerpaniu prób.
- Naprawa: pole limitu w terminalu administratora jest inicjowane z `default_alert_limit_seconds` sali — zapis bez edycji nie obniża już limitu do 900 s.
- Naprawa: zapis blokad i limitu jest wstrzymywany, gdy dane sali nie zostały pobrane; PATCH blokad wysyła tylko jawnie zmienione flagi zamiast zerować pozostałe.
- Naprawa: zmiana kodu w terminalu unieważnia dane poprzedniego urządzenia, a po zmianie przypisania sali terminal ponownie ładuje jej limit i blokady.
- Naprawa: rotacja kodu i usunięcie urządzenia wysyłają publiczne zdarzenie WS `device.updated` (bez kodu i tokenu); TV natychmiast ponawia odczyt kodu zamiast czekać do 30 s.
- Naprawa: `capabilities` są egzekwowane — urządzenia `kiosk`/`display` z tokenem nie mogą już zmieniać statusu ani limitu sali (`403 FORBIDDEN`); dodano przypadek API-24.
- Naprawa: audyt urządzenia uwzględnia również operacje wykonane na przypisanej sali (zmiany limitu, blokad, statusu); dodano API-25 i stabilne sortowanie wpisów z tej samej sekundy.
- Naprawa: ikona terminala administratora znika natychmiast po wygaśnięciu sesji (subskrypcja `authNotifier` zamiast jednorazowego odczytu `isAdmin`).
- Dokumentacja funkcji kodu: spójny opis `pair_code_hash`/`pair_code_hint` i jednorazowości tokenu, scenariusze QR-04…QR-10 zgodne z faktycznymi nazwami i statusami, komunikat po rotacji kodu informuje o automatycznym odświeżeniu.
- Testy kontraktu API-26…API-28: normalizacja i walidacja długości kodu, `403`/`401` na endpointach admina, `404` dla nieistniejącego urządzenia oraz asercje braku tokenu/kodu/hashy w audycie.
- Naprawa (zastana): `PATCH /api/v1/rooms/{id}/alert-limit` odrzuca teraz gościa (`401 UNAUTHENTICATED`); dodano API-29 i poprawiono kontrakt API.
- Naprawa (zastana): sekcja wyboru limitu w panelu sali jest ukryta dla gościa.
- Naprawa (zastana): tryb TV nie pozwala już gościowi ani operatorowi obcej sali zmieniać statusu; respektuje blokadę `lock_status` i pokazuje błąd odrzucony przez serwer.
- Naprawa (zastana): „Zajmij wszystkie na piętrze" jest dostępne tylko dla administratora i wysyła zmiany statusu na serwer zamiast modyfikować wyłącznie lokalną bazę.
- Naprawa (zastana): usuwanie sali wymaga roli administratora i wywołuje usunięcie na serwerze przed usunięciem lokalnym; brak błędu serwera blokuje zmianę.
- Naprawa (zastana): `Authorization: Bearer` bez tokenu nie powoduje już `IndexError`/500 — bezpieczne parsowanie, `401 UNAUTHENTICATED`; dodano API-30.
- Naprawa (zastana): przełącznik „Jedna sala" — lista wyboru i wybór sali używają listy nieograniczonej, reset nieistniejącej sali przywraca filtry, a podwójne ładowanie i wyścigi są zabezpieczone tokenem sekwencji.
- Naprawa (zastana): operator ma podgląd wszystkich sal w API (`/rooms`, `/rooms/{id}`, `sessions`, `alerts`); mutacje nadal ograniczone do przypisanej sali.
- Naprawa (zastana): bezpieczne wyświetlanie `last_seen_at` w panelu sterowników — nie rzuca `RangeError` dla krótkich znaczników czasu.
- Naprawa (zastana): `X-Request-ID` jest faktycznie dodawane do odpowiedzi (nagłówek) i pasuje do `request_id` w błędach; API-31.
- Dokumentacja: `DB_PATH` konfigurowalny, firmware ESP8266 `1.3.10`, usunięte odniesienia do nieistniejących `PRZYGOTUJ_KOMPUTER.bat`/`run_server_and_tunnel.bat`.
- Naprawa (zastana): nieistniejące `room_id` przy rejestracji i przypisaniu urządzenia zwraca `400`, nie `500`; API-32.
- Naprawa (zastana): spójność operatora — `rooms.operator_id` synchronizowane z `users.room_id`, czyszczone przy zmianie roli/sali; operator w dashboardzie urządzenia czytany z aktualnych danych; domyślne konta seedują przypisanie.
- Naprawa (zastana): `POST /api/v1/device/alert-limit` sprawdza `max_alert_limit_seconds` (`ALERT_LIMIT_EXCEEDS_MAXIMUM`); API-33; usunięto rozjazd w dokumentacji.
- UI: ekran oprowadzającego z przydziałem sali, przyciskami „Następna sala"/„Zakończ" i „Nowy oprowadzający".
- Logowanie w zakładkach włączane przez admina: oprowadzający (tylko hasło, numer przypisywany raz na urządzenie), operator (lista sal + wspólne hasło), admin (login + hasło). Tryb klasyczny z szybkimi profilami testowymi zachowany.
- Ustawienia logowania (tryb i hasła wspólne) w panelu administracyjnym; hasła zapisywane jako hashe i nie zwracane w API.
- Licznik czasu na ekranie oprowadzającego odświeża się co sekundę z czasu serwera i dodatkowo co 10 s przywraca stan z API oraz po odblokowaniu ekranu.
- Pole liczby osób w grupie (bez oprowadzającego) przy przydziale; kilka grup może współdzielić salę w ramach `capacity`, sesje ręczne/ESP pozostają wyłączne.
- Wydarzenia w salach z harmonogramem (sala, godzina, czas trwania) — w oknie wydarzenia przydział kieruje wszystkich oprowadzających do tej sali, z zachowaniem limitu osób. Panel wydarzeń w menu administratora.
- „Jedna sala" wyświetla na całym ekranie panel w stylu operatora (status, przerwa, limit czasu) zamiast filtrować mapę.
- Jednorazowa blokada (`lock_status`, `lock_info`, `lock_layout`) sal 1–7, Portierni, Kafeterii, 24–32, 18–20, 123–125, 109 i 107 — zmiany może wykonać tylko administrator.
- Nowe kolory sal: pomarańczowy dla zablokowanych i niebieski dla przerwy; legenda na mapie rozszerzona o oba stany.
