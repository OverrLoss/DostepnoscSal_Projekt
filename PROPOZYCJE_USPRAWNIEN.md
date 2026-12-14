# Propozycje usprawnień — audyt projektu Dostępność Sal

- **Data:** 2026-12-13
- **Repozytorium:** `OverrLoss/DostepnoscSal_Projekt`, gałąź `main`, commit `83daa64`
- **Wersja:** `1.3.35+40` (firmware: CYD `1.3.9`, ESP8266 `1.3.11`)
- **Zakres:** backend `server/`, aplikacja Flutter `lib/`, SPA/PWA `web/`, proces wydań i autodeploy, firmware, CI/testy/dokumentacja
- **Metoda:** analiza kodu, uruchomienie testów kontraktowych, próby API na tymczasowej bazie (`DB_PATH=/tmp/...`), analiza statyczna Fluttera (SDK niedostępny w środowisku). Bez zmian w repozytorium.
- **Wynik testów:** `Ran 40 tests in 5.24s — OK`.

Dokument jest propozycją, nie zobowiązaniem: kolejność i zakres do zatwierdzenia.

---

## Status wdrożenia (aktualizacja 2026-12-14)

Zrealizowane na `main` (każda zmiana w osobnym commicie, CI zielone, testy backendu 167/167, testy Flutter w CI):

- [x] **P0-1** path traversal w fallbacku SPA + JSON 404 dla `/api/*` (`test_security_contract.py`).
- [x] **P0-2** usunięte demo-tokeny urządzeń z seeda i firmware; hasło admina z `SERVER_ADMIN_PASSWORD` (`test_seed_credentials_contract.py`).
- [x] **P0-3** naprawa mojibake + migracja istniejących tekstów (`test_seed_encoding_contract.py`).
- [x] **P0-4** draft Release, fail-fast autodeployu, sha256, `flock`, rollback tylko kodu.
- [x] **P1-1** tokeny sesji hashowane SHA-256 z migracją jawnych tokenów (`test_auth_tokens_contract.py`).
- [x] **P1-2** wspólny helper autoryzacji sal (`ensure_room_control`, `test_authorization_contract.py`).
- [x] **P1-3** limiter logowania/parowania (`test_rate_limit_contract.py`).
- [x] **P1-4** walidacja `default <= max` i przycinanie limitu sesji (`test_limits_contract.py`).
- [x] **P1-5** decyzja o `lock_layout` udokumentowana.
- [x] **P1-6** health sprawdza bazę i zwraca 503 (`test_health_contract.py`).
- [x] **P1-7** `server/backup_db.py` + kopia przed deployem (`test_backup_contract.py`).
- [x] **P1-8** rollback nie przywraca bazy; wykluczenia `*.db-*` (WAL).
- [x] **P1-9** CI: `unittest discover`, `ruff check`, `compileall`, `check_versions.py`, `bash -n`.
- [x] **P1-10** dokumentacja wersji i statusów roadmapy zaktualizowana.
- [x] **P1-11** brak propozycji downgrade (`test/app_update_service_test.dart`).
- [x] **P1-12** pusta odpowiedź serwera nie wskrzesza cache.
- [x] **P2-3** limit połączeń WS i równoległy broadcast (`test_realtime_contract.py`).
- [x] **P2-4** nagłówki bezpieczeństwa, gzip, CORS bez credentials (`test_http_headers_contract.py`).
- [x] **P2-5** długi cache wersjonowanych plików SPA.
- [x] **P2-6** WAL, `busy_timeout`, `synchronous=NORMAL` (`test_db_config_contract.py`).
- [x] **P2-7** rzeczywiste metryki ruchu (`test_metrics_contract.py`).
- [x] **P2-12** PWA/iOS: ikona 180×180, manifest, viewport.
- [x] **P2-13** `PrivacyInfo.xcprivacy` + dokumentacja macOS/PWA (build macOS do wykonania przez osobę z Makiem).
- [x] **P3-2 (część)** naprawione podwójne listenery WS i wycieki subskrypcji.
- [x] **P3-3 (część)** anulowanie subskrypcji w `dispose` (`guide_screen`, `room_sync_service`).
- [x] **P3-10** `e2e_smoke.py` uruchamia te same testy co CI.
- [x] **P3-12** Dependabot dla pip/pub/github-actions.
- [x] **CI (dodatkowo)** `scripts/test_deploy_harness.sh` testuje autodeploy na atrapach w każdym runie (marker, brak APK, zły sha256, rollback kodu przy błędzie health).
- [x] **P2-1 (część)** single-flight ładowania i debounce wyszukiwania.
- [x] **P2-14 (część)** etykiety semantyczne kart sal, ograniczone skalowanie tekstu (0,9–1,3), wyższy kontrast podpowiedzi.
- [x] **P2-15 (część)** testy Flutter: model sal i kolory, odmiana liczebników, parser SVG, backoff WebSocket, helpery HTTP.
- [x] **Testy backendu (dodatkowo)** kontrakty wydarzeń, użytkowników, sal, urządzeń ESP i firmware (`test_events_contract.py`, `test_users_admin_contract.py`, `test_rooms_admin_contract.py`, `test_devices_admin_contract.py`, `test_firmware_contract.py`).
- [x] **Naprawa** spójne rozpoznawanie układu ESP8266 (`chip=wemos`) na endpointach firmware — wykryte testem kontraktowym.
- [x] **Testy backendu (dodatkowo)** kontrakty walidacji, wyświetlaczy, limitu sesji, heartbeat, publicznego widoku sal i przypisania operatora (`test_validation_contract.py`, `test_public_devices_contract.py`, `test_sessions_heartbeat_contract.py`, `test_public_rooms_contract.py`, `test_operator_assignment_contract.py`).
- [x] **Naprawa** synchronizacja `users.room_id` przy zmianie operatora sali, walidacja sali przy tworzeniu operatora, czyszczenie sesji/urządzeń przy usuwaniu sali — testy `test_admin_consistency_contract.py`.
- [x] **P3-1 (start Flutter)** wydzielone `lib/utils/plural_pl.dart` i `lib/utils/svg_path.dart` z testami.
- [x] **P3-1 (start backend)** wydzielone endpointy limitów i ustawień do `server/routes/settings.py`; `rooms.py` 512 → 339 linii (poniżej limitu).
- [x] **P3-1 (Flutter, krok 2)** wydzielone `RoomCard`, `StatsBanner`/`ViewWithSideStats` i `MapLegend`; `room_main_screen.dart` 3335 → 2918 linii.
- [x] **P3-1 (Flutter, krok 3)** wydzielone paintery mapy, zawartość sali i kafelek dodatkowej sali; `interactive_floor_map.dart` 1573 → 1314 linii.
- [x] **P3-1 (Flutter, krok 4)** wydzielone `RealtimeWebSocket` (backoff z testem) i helpery HTTP (URL/nagłówki z testami); `room_sync_service.dart` 1546 → 1419 linii.
- [x] **P3-1 (Flutter, krok 5)** wydzielone dialogi: wydarzenia oprowadzających i logowanie w zakładkach; `room_main_screen.dart` 2918 → 2584 linii.
- [x] **P3-1 (Flutter, krok 6)** wydzielone dialogi logowania klasycznego i ustawień systemowych; `room_main_screen.dart` 2584 → 1879 linii.
- [x] **P3-1 (Flutter, krok 7)** wydzielony górny pasek ekranu (`room_app_bar.dart`, wraz z przeniesieniem kontroli wersji w `check_versions.py`); `room_main_screen.dart` 1879 → 1555 linii.
- [x] **P3-1 (Flutter, krok 8)** wydzielone: lista sal z filtrami (`rooms_list_view.dart`) i panel „Moja sala” (`my_room_panel.dart`); `room_main_screen.dart` 1555 → 1267 linii.
- [x] **P3-1 (Flutter, krok 9)** wydzielone menu „Widok” i widoki map pięter (`view_menu_bar.dart`, `floor_map_views.dart`); `room_main_screen.dart` 1267 → 978 linii.
- [x] **P3-1 (Flutter, krok 10)** wydzielone API oprowadzających/wydarzeń i administracyjne (`guide_api.dart`, `admin_api.dart`); `room_sync_service.dart` 1546 → 1292 linii.
- [x] **P3-1 (Flutter, krok 11)** wydzielone API sal i urządzeń (`rooms_api.dart`, `devices_api.dart`); `room_sync_service.dart` 1292 → 851 linii.
- [x] **P3-1 (Flutter, krok 12)** wydzielone dialogi rejestracji sterownika i tokenu (`esp_device_dialogs.dart`); `esp_devices_dialog.dart` 920 → 704 linii.
- [x] **P3-1 (Flutter, krok 13)** wydzielone dane początkowe sal (`data/initial_rooms.dart`) i kafelek sterownika (`esp_device_tile.dart`); `room_database_helper.dart` 904 → 747, `esp_devices_dialog.dart` 704 → 503 linii.
- [x] **P3-1 (Flutter, krok 14)** wydzielona karta instrukcji sprzętowej (`esp_guide_card.dart`); `esp_devices_dialog.dart` 503 → 442 linie. Dodane testy danych początkowych sal i formatowania aktywności.
- [x] **P3-1 (Flutter, krok 15)** wydzielone pobieranie APK (`utils/apk_download.dart`); `room_main_screen.dart` 978 → 940 linii. Uzupełniona dokumentacja API (health 503, limity, nagłówki) i plan testów.
- [x] **P3-1 (Flutter, krok 16)** wydzielony dialog zmiany nazwy (`nick_dialog.dart`); `room_main_screen.dart` 940 → 877 linii.
- [x] **P3-1 (Flutter, krok 17)** wydzielone dialogi wymuszonego odświeżenia i kodu urządzenia (`device_actions.dart`); `room_main_screen.dart` 877 → 792 linie.
- [x] **P3-1 (reszta)** podział `room_main_screen.dart`/`interactive_floor_map.dart`/`room_sync_service.dart` — otwarte.
- [x] **P3-5** wspólna konfiguracja adresów serwera (`lib/app_config.dart`).
- [x] **P3-3 (reszta)** anulowanie subskrypcji WS i `dispose` w kluczowych ekranach.
- [x] Dodatkowo: limity długości pól logowania, czyszczenie wygasłych tokenów, kontrola wersji przed `build_and_deploy.py`, Dependabot.

Pozostałe:

- [ ] **P0-5** keystore APK — decyzja i migracja podpisu (wymaga człowieka).
- [ ] **P2-2** offline queue/outbox i rekoncyliacja lokalnej bazy z serwerem (duża zmiana Fluttera).
- [ ] **P2-8–P2-11** firmware: digest/rollback OTA, TLS pinning, tryb parowania, watchdog (wymaga kompilacji Arduino).
- [ ] **P2-14 (reszta)** kontrast, `textScaler`, rozmiary dotykowe mapy.
- [ ] **P3-1 (reszta)** dalszy podział: `room_sync_service.dart` (851 l. — logowanie/auth/WS/polling), `interactive_floor_map.dart` (1314 l.), `room_database_helper.dart` (747 l.). Ekran główny jest już podzielony (792 l.).
- [x] **P3-7 (start)** `flutter_localizations` + locale `pl` — datowniki i etykiety wbudowanych widgetów po polsku; pełna ekstrakcja literałów otwarta.
- [ ] **P3-7 (reszta)** pełne i18n treści ekranów.
- [x] **P3-9** bramka limitu długości plików w CI (`scripts/check_file_lengths.py`, baseline maleje przy refaktorach).
- [ ] **P3-13** rozmiar APK (`--split-per-abi`, R8).
- [ ] **Wydanie 1.3.36** — wersja podniesiona (1.3.36+41, commit `ef77841`), tag `v1.3.36` wypchnięty, **Release `v1.3.36` opublikowany bez assetów**. Brakuje APK (versionCode 41) i `web_1.3.36.zip` — po zbudowaniu dołącz je do istniejącego Release (`gh release upload v1.3.36 ... --clobber`). Autodeploy pomija niekompletny Release, więc produkcja pozostaje na 1.3.35 do czasu uzupełnienia assetów.

---

## TL;DR — 10 usprawnień w kolejności ryzyka

| # | Usprawnienie | Dlaczego teraz | Wysiłek |
|---|---|---|---|
| 1 | Zamknąć path traversal w fallbacku SPA (`server/routes/system.py:248-264`) | Odczyt dowolnego pliku, w tym bazy z hashami haseł i tokenami, przez LAN `:8081` | S |
| 2 | Usunąć domyślne konta i tokeny urządzeń (`admin/admin123`, `dev_token_*`) | Kod seeduje znane poświadczenia; tokeny są też zaszyte w firmware | S/M |
| 3 | Naprawić polskie znaki w `server/db/{seed,schema,migrations}.py` (mojibake) | Świeża baza ma `PiÄ™tro` zamiast `Piętro` → mapa i filtry w aplikacji są puste, nazwy sal krzaczą | S |
| 4 | Wydawać Release jako draft, publikować po uploadzie; deploy ma przerywać przy braku assetów | Wyścig „Release bez assetów” potrafi trwale zostawić produkcję na starej wersji | S |
| 5 | Zdecydować o podpisie APK (obecnie release podpisany kluczem **debug**) | Utrata `~/.android/debug.keystore` = „App not installed” u wszystkich, brak drogi aktualizacji | M |
| 6 | CI: `unittest discover` + `ruff check` + check spójności wersji | Nowe pliki testów w ogóle nie działają w CI; 14 błędów linterskich; wersję pilnuje się ręcznie w 8 miejscach | S |
| 7 | Haszować tokeny użytkowników zamiast trzymać jawne w `auth_tokens` | Wyciek bazy = przejęcie sesji wszystkich kont | M |
| 8 | Jeden helper autoryzacji sal (`admin`/`operator`/`guide`/`device`) | Guide i urządzenia mogą dziś zmieniać limit/status obcej sali (IDOR) | M |
| 9 | Health ma sprawdzać bazę i zwracać 503 przy awarii; deploy ma fail-fast | Dziś `health` nie dotyka DB, więc deploy uznaje sukces i nie robi rollbacku | S |
| 10 | Naprawić `isDifferent` w aktualizatorze (`lib/services/app_update_service.dart:103`) i zaktualizować dokumentację wersji | Aktualizator proponuje downgrade; README/ROADMAP/TEST_PLAN mówią o 1.3.31 | S |

---

## Co jest mocną stroną projektu (nie ruszać bez potrzeby)

- 40 testów kontraktowych backendu przechodzi w ~5 s; testy pokrywają role, blokady, guide, urządzenia, audit log i część regresji bezpieczeństwa (`server/tests/`).
- Hasła: PBKDF2-SHA256 z losową solą (`server/core/utils.py:20-24`). Tokeny urządzeń są hashowane (`hash_token`).
- Spójny format błędów (`DomainException`) z `request_id` i nagłówkiem `X-Request-ID` (`server/core/deps.py:48-72`).
- Warstwy `core/db/routes` są realnie rozdzielone; `API_REFERENCE.md` zgadza się z 68 endpointami z OpenAPI (0 rozjazdów ścieżek).
- Brak committowanych artefaktów i sekretów infrastruktury; `.gitignore` obejmuje APK, binarki, bazy, cache i konfigurację Cloudflare.
- Brak podatności SQL injection: dynamiczny SQL budowany wyłącznie z pól walidowanych przez Pydantic (whitelisty w `admin.py`, `devices_runtime.py`).

---

## P0 — do zrobienia natychmiast (bezpieczeństwo i dane)

### P0-1. Path traversal w fallbacku SPA
- **Dowód:** `server/routes/system.py:248-264` — `target = os.path.join(WEB_DIR, full_path)` i `os.path.isfile(target)` bez sprawdzenia, że wynik jest wewnątrz `WEB_DIR`. Sonda: `serve_web_spa("../../secret.txt")` rozwiązuje ścieżkę poza katalogiem; request `/%2e%2e/...` na uvicorn zwraca plik spoza SPA.
- **Skutek:** odczyt `server/rooms_backend.db` (hashe haseł, jawne tokeny sesji, dane urządzeń), `.env`, kodu. Cloudflare normalizuje część ścieżek, ale LAN `:8081` jest bezpośrednio dostępny.
- **Propozycja:** `real = os.path.realpath(target)`, `root = os.path.realpath(WEB_DIR)`; jeśli `os.path.commonpath([real, root]) != root` → 404. Osobno: dla `full_path.startswith("api/")` zwracać JSON 404 zamiast `index.html` (dziś nieistniejące `/api/...` zwraca HTML z kodem 200).
- **Wysiłek:** S. **Ryzyko regresji:** niskie. **Test:** nowy `test_api_36_spa_fallback_blocks_traversal` (raw ASGI, `..%2F`, wariant z backslashem).

### P0-2. Domyślne poświadczenia i tokeny urządzeń w kodzie
- **Dowód:** `server/db/migrations.py:262,269` seeduje `admin/admin123` i `operator123`; `server/db/schema.py:35,37` — `guide123`/`operator123`; `server/db/migrations.py:282-289` seeduje urządzenia z tokenami `dev_token_sala104`, `dev_token_sala112`, `dev_token_sala_aula`, `dev_token_sala_garaz`. Te same tokeny są zaszyte w firmware (`esp32_cyd/esp32_cyd.ino:135`, `esp8266_d1mini/esp8266_d1mini.ino:962`).
- **Skutek:** każdy, kto zna repo, może zalogować się jako admin lub podszyć się pod kontroler sali i zmieniać limity/statusy.
- **Propozycja:** hasło startowego admina z `SERVER_ADMIN_PASSWORD` (losowe, jednorazowo wypisane przy seedzie), wymuszona zmiana przy pierwszym logowaniu; usunięcie seedowanych tokenów i przejście na provisioning przez `claim` + kod parowania; rotacja tokenów na produkcji; usunięcie domyślnych wartości z firmware (puste NVS → tryb parowania).
- **Wysiłek:** M. **Ryzyko:** średnie (wymaga przeprocesowania urządzeń, może wyłączyć istniejące CYD/ESP do czasu provisioningu). **Zależność:** potwierdzić stan kont na produkcji (poza repo).

### P0-3. Mojibake w danych startowych backendu (świeża baza jest zepsuta)
- **Dowód:** `server/db/seed.py` (m.in. `:45-61,76,109,118`), `server/db/migrations.py` (`:48-55,64-83,105,184,305`), `server/db/schema.py` (`:122-130`) zawierają podwójnie zakodowane polskie znaki (`PiÄ™tro`, `GaraĹĽ podziemny`, `WykĹ‚adowa`, `Zabawa Ĺ›wiatĹ‚em`). Świeża baza (`DB_PATH=/tmp/...`, `init_db()`): `floors = ['PiÄ™tro', 'Parter', 'GaraĹĽ podziemny']`, nazwy sal i opisy również są uszkodzone.
- **Skutek:** aplikacja filtruje po `floor == 'Piętro'` (`lib/widgets/interactive_floor_map.dart:39,378,398`), więc na nowej instalacji mapa/listy są puste, a nazwy sal wyświetlają się jako krzaki. Migracje porównują `floor` z mojibake (`migrations.py:305`), więc na bazie z poprawnymi wartościami po cichu się nie wykonują. Korupcję wprowadził commit `0f7e7ed` (refaktor `init_db`); produkcja ma zapewne starą, poprawną bazę, ale reset/nowa instalacja odtwarza problem.
- **Propozycja:** naprawa 3 plików per linia: `line.encode("cp1250").decode("utf-8")` tylko dla linii z markerami `Ä/Ĺ` (linie z prawdziwymi znakami, np. `→`, pominąć). Po naprawie: `operator_login` oprzeć na prawdziwych polskich znakach (`ż→z`, `ł→l`, …), dodać test `test_db_01_fresh_seed_polish_encoding` (floor/nazwy/opisy bez `Ä`/`Ĺ`, dokładnie `Piętro`, `Garaż podziemny`), rozważyć jednorazową migrację naprawiającą istniejące wiersze (tylko po sprawdzeniu produkcji).
- **Wysiłek:** S (naprawa) + S (test). **Ryzyko:** średnie — duży diff w komentarzach/stringach, wymaga review, ale funkcjonalnie bezpieczny.

### P0-4. Wyścig w procesie wydania i „cichy” deploy bez assetów
- **Dowód:** `release_assets.ps1:42-46` tworzy Release z `draft = $false`, a assety (APK 57 MB, SPA, firmware) uploaduje dopiero w `:58-70`. `server/deploy_from_github.sh:46-53` brak APK traktuje jako ostrzeżenie, `:58-64` brak SPA również, a `:80` zapisuje marker i kończy jak sukces. Deploy złapany w oknie uploadu nigdy nie ponowi.
- **Skutek:** produkcja trwale na starej wersji albo z nowym backendem i starym frontendem (biały ekran potrafi wrócić — historia 1.3.33–1.3.35).
- **Propozycja:** Release `draft=true` → upload wszystkich assetów → `PATCH draft=false` (publikacja = atomowy trigger). Deploy: brak APK lub `web_*.zip` = `exit 1` bez markera; nieudane rozpakowanie SPA = rollback, nie `|| echo`; health dodatkowo sprawdza `GET /` i obecność `?v=<versionCode>`; dodać `flock` (jeden deploy naraz) i marker zapisywać **po** pozytywnym health.
- **Wysiłek:** S. **Ryzyko:** niskie.

### P0-5. APK release podpisany kluczem debug
- **Dowód:** `android/app/build.gradle.kts:34-35` — `release { signingConfig = signingConfigs.getByName("debug") }`; brak `key.properties`/keystore w repo (dobrze), ale brak też weryfikacji podpisu w `build_and_deploy.py`.
- **Skutek:** aktualizacja zależy od pliku `~/.android/debug.keystore`; jego utrata/zmiana = „App not installed” u wszystkich użytkowników i brak ścieżki naprawy bez odinstalowania.
- **Propozycja:** trwały keystore poza repo (`key.properties` w `.gitignore`, wpis w instrukcji), konfiguracja release; `apksigner verify --print-certs` w buildzie + porównanie odcisku; zaplanować migrację (użytkownicy mogą wymagać jednorazowego odinstalowania — decyzja człowieka).
- **Wysiłek:** M. **Ryzyko:** wysokie (jednorazowa zmiana tożsamości aplikacji). **Decyzja człowieka.**

---

## P1 — bezpieczeństwo, niezawodność, spójność (najbliższe 2 tygodnie)

### P1-1. Tokeny użytkowników jawnie w bazie
- **Dowód:** `server/routes/public_auth.py:235-238` i `server/core/deps.py:260-267` zapisują surowy token do `auth_tokens`; odczyt porównuje `t.token = ?` (`deps.py:89-93`). Tokeny urządzeń są już hashowane.
- **Propozycja:** `hash_token(token)` przy zapisie i porównanie hasha; migracja unieważniająca istniejące sesje (jednorazowe wylogowanie — do ustalenia okno); `DELETE FROM auth_tokens WHERE expires_at <= now` przy starcie/logowaniu + indeks.
- **Wysiłek:** M. **Ryzyko:** średnie (jednorazowe wylogowanie).

### P1-2. IDOR: guide i urządzenia mogą zmieniać obce sale
- **Dowód:** `server/routes/rooms.py:358-414` egzekwuje przypisanie tylko dla `operator` (`:369`); guide i device przechodzą. `server/routes/devices_runtime.py:224-280` — guide przez `?room_id` ustawia limit dowolnej sali. `derivatives`: `rooms.py:215-337` (guide zajmuje dowolną salę). Test empiryczny: guide i device dostały 200 dla obcej sali.
- **Propozycja:** jeden helper `ensure_room_control(actor, room_id)` (admin wszystko; operator własna; guide własna sesja/event; device tylko `device["room_id"]`) używany w endpointach statusu, limitu, zajęcia, occupant. Testy kontraktowe dla każdej roli.
- **Wysiłek:** M. **Ryzyko:** średnie (guide/urządzenia korzystają z szerokich uprawnień w UI).

### P1-3. Brak rate limitingu logowania i `claim`
- **Dowód:** `server/routes/public_auth.py:222-254` (login), `:266-320` (role-login), `:57-94` (claim) — brak liczników; 10 błędnych prób = 10×401, bez 429. `role-login` przy każdym żądaniu może tworzyć kolejne konta `guide_N`.
- **Propozycja:** licznik w pamięci per IP+login z blokadą czasową (bez nowych zależności), limit rozmiaru `username`/`password` w schematach (`max_length`), opcjonalnie PBKDF2 600k (OWASP) — świadoma decyzja wydajności na Raspberry/PC.
- **Wysiłek:** S. **Ryzyko:** niskie.

### P1-4. Walidacja `default_alert_limit <= max_alert_limit`
- **Dowód:** `server/routes/rooms.py:473-500` przyjmuje dowolne wartości; test: `default=9000` przy `max=100` → 200. Sesje używają limitu sali bez kontroli maksimum (`rooms.py:264-272`, `devices_runtime.py:155-163`).
- **Propozycja:** walidacja w `update_system_settings` (default <= max, dodatnie, rozsądne górne widełki) oraz walidacja w `CreateRoomRequest`/`UpdateRoomRequest` względem aktualnego max; test regresyjny.
- **Wysiłek:** S. **Ryzyko:** niskie.

### P1-5. `lock_layout` jest martwą flagą — zdecydować: egzekwować albo usunąć
- **Dowód:** brak wywołania `ensure_room_unlocked(..., "lock_layout")` w całym repo; jedyne zapisy układu są admin-only (`server/routes/admin.py:160-217`), a admin i tak omija blokady. `lock_layout` jest tylko przechowywany, zwracany i ustawiany.
- **Propozycja (decyzja projektowa):** (a) usunąć flagę z API/DB/UI albo (b) jeśli edycja układu ma być dostępna operatorowi — dodać endpoint z `ensure_room_unlocked(..., "lock_layout")` i egzekwować. Rekomendacja: (a), mniej kodu i mniej mylącego UI.
- **Wysiłek:** S/M. **Ryzyko:** niskie.

### P1-6. Health nie sprawdza bazy — deploy nie wykrywa awarii
- **Dowód:** `server/routes/system.py:70-82` zwraca stałe `status: ok`; `deploy_from_github.sh:83` uznaje 200 za sukces. Po uszkodzonej bazie/migracji produkcja „wstaje”, a deploy nie robi rollbacku.
- **Propozycja:** `SELECT 1` z timeoutem; błąd → 503 `{"status":"degraded","database":{"ok":false}}`; deploy traktuje 503 jako porażkę. Zachować szybkość (bez `integrity_check` per request).
- **Wysiłek:** S. **Ryzyko:** niskie.

### P1-7. Brak skryptu backupu, `restore_backup.py` odwołuje się do nieistniejącego narzędzia
- **Dowód:** `server/restore_backup.py:1` — docstring mówi o `backup_guide_db.py`, którego nie ma w repo; brak skryptu tworzącego kopię, brak testu roundtrip.
- **Propozycja:** `server/backup_db.py` (`sqlite3.Connection.backup()`, `PRAGMA integrity_check`, retencja N kopii, log wyniku), cron/systemd timer na produkcji; restore: `integrity_check` przed podmianą, `os.replace` atomowo, odmowa gdy serwer działa; test `test_db_04_backup_restore_roundtrip`.
- **Wysiłek:** M (skrypt S + test S). **Ryzyko:** niskie.

### P1-8. Rollback deployu przywraca stary snapshot bazy (utrata zapisów)
- **Dowód:** `server/deploy_from_github.sh:32` kopiuje całe `$BASE` (z `rooms_backend.db`), `:90` przywraca snapshot → zmiany statusów z okna wdrożenia przepadają. Dodatkowo `rsync --delete` z wykluczeniem `server/*.db` nie obejmuje `rooms_backend.db-wal/-shm` — przy włączonym WAL deploy usuwa pliki WAL.
- **Propozycja:** rollback tylko kodu (`rsync --exclude '*.db*'` lub kopia DB wykonana po zatrzymaniu usługi), wykluczenia `server/*.db*`, checkpoint WAL przed deployem.
- **Wysiłek:** S. **Ryzyko:** średnie (dotyka danych).

### P1-9. CI nie uruchamia nowych testów, nie lintuje i nie pilnuje wersji
- **Dowód:** `.github/workflows/ci.yml:25` wymienia 4 moduły testów z nazwy — nowy plik testów nie zostanie uruchomiony. `ruff.toml` istnieje, ale CI nie ma `ruff check`; lokalnie: 14 błędów (`BLE001`, `S110`, `PLW1510`, `DTZ003`, `EXE001`, `F541`, `I001`), `ruff format --check` — 23 pliki do formatowania. Wersja jest utrzymywana ręcznie w ~8 miejscach (`pubspec.yaml:19`, `server/app_version.json`, `server/db/database.py:29-30`, `lib/services/app_update_service.dart:52`, `diagnostics_service.dart:62`, `room_main_screen.dart:1958`, firmware `.ino`, `deploy_apk.py`).
- **Propozycja:** `python -m unittest discover -s server/tests -v`; `ruff check .` (pin wersji) + `ruff format --check` po jednorazowym formacie; `scripts/check_versions.py` (stdlib) porównujący wszystkie źródła wersji; `concurrency: cancel-in-progress`, `timeout-minutes`, `permissions: contents: read`; `compileall` zamiast ręcznej listy `py_compile`; coverage od progu ostrzegawczego.
- **Wysiłek:** S. **Ryzyko:** niskie.

### P1-10. Dokumentacja wersji jest przestarzała (1.3.31 vs 1.3.35)
- **Dowód:** `README.md:7,115`, `DEVELOPER_GUIDE.md:118`, `ROADMAP.md:3,7`, `TEST_PLAN.md:7,147`, `API_REFERENCE.md:223` — wszędzie `1.3.31 (build 36)`; `ROADMAP.md:60+` wciąż opisuje naprawione luki 2.5(b)/(c).
- **Propozycja:** zaktualizować wersje i statusy; w `ROADMAP.md` oznaczyć zrealizowane punkty 2.5 (anonimowy `alert-limit` i max w `/device/alert-limit` są już naprawione — potwierdzone testami API-29/API-33). Docelowo wersja tylko z jednego źródła + check w CI (P1-9).
- **Wysiłek:** S. **Ryzyko:** niskie.

### P1-11. Aktualizator aplikacji proponuje downgrade
- **Dowód:** `lib/services/app_update_service.dart:103` — `isDifferent = remoteCode != localCode`; przy starszej wersji na serwerze pojawia się dialog aktualizacji, instalacja kończy się `INSTALL_FAILED_VERSION_DOWNGRADE`. Sam kod ostrzega o tym w komentarzu.
- **Propozycja:** `remoteCode > localCode` + test jednostkowy `shouldUpdate(local, remote)`; komunikat dla `remote < local` tylko w diagnostyce.
- **Wysiłek:** S. **Ryzyko:** niskie.

### P1-12. Pusta poprawna odpowiedź serwera wskrzesza stary cache lokalny
- **Dowód:** `lib/services/room_database_helper.dart:716` — `remoteRooms != null && remoteRooms.isNotEmpty`; pusta lista (np. filtr bez wyników albo nowa baza) powoduje fallback do starej kopii. Użytkownik widzi sale, których już nie ma.
- **Propozycja:** rozróżnić `null` (błąd sieci) od `[]` (poprawna pusta odpowiedź) i zapisywać pusty snapshot tylko dla pełnego zapytania.
- **Wysiłek:** S. **Ryzyko:** niskie.

---

## P2 — jakość, obserwowalność, firmware (2–6 tygodni)

| # | Obszar | Problem i dowód | Propozycja | Wysiłek |
|---|---|---|---|---|
| P2-1 | Flutter — ruch sieciowy | Polling 8 s (`room_main_screen.dart:257-261`) + każde zdarzenie WS (`:238-242`) wywołuje `_loadRooms`, a to 2× pełna lista (`:283,:292`) + urządzenia; wyszukiwarka strzela na każdy znak | debounce 300 ms, single-flight + throttle ~1 s, jeden wspólny request | M |
| P2-2 | Flutter — offline | 0 wystąpień `retry`; 35 surowych `http.*` w `room_sync_service.dart`; zapisy „fire-and-forget” (`room_database_helper.dart:270,294,...`) i zapis lokalny mimo `success == false` (`:352-368`) → rozjazd lokalnej bazy z serwerem | wspólny klient z backoffem, outbox/`dirty` + rekoncyliacja; aktualizacja lokalna tylko po sukcesie | L |
| P2-3 | WebSocket | Brak limitu połączeń i auth/origin (`server/routes/system.py:49-65`, `server/core/realtime.py:22-47`); broadcast sekwencyjny; klient nie zapisuje subskrypcji (`room_sync_service.dart:1474`), reconnect bez jittera | cap połączeń, opcjonalny token/origin, `asyncio.gather`, zapis subskrypcji + jitter/backoff z testem | M |
| P2-4 | Nagłówki/CORS | `allow_origins=["*"]` + `allow_credentials=True` (`server/sync_server.py:55-61`); brak CSP/HSTS/`X-Content-Type-Options`/`Referrer-Policy`/kompresji | zawęzić originy, dodać nagłówki bezpieczeństwa; CSP dla Fluttera najpierw Report-Only; `GZipMiddleware` | S/M |
| P2-5 | Cache SPA | Wszystko `no-store`, także duże `main.dart.js` (`server/routes/system.py:250-257`); brak purge Cloudflare w repo | `index.html`/`manifest.json` no-store, pliki `?v=`/hashowane `immutable`; purge tokenem po deployu (config poza repo) | S/M |
| P2-6 | Baza | `journal_mode=delete`, brak `busy_timeout`, brak wersjonowania schematu (`PRAGMA user_version`), bezwarunkowe migracje przy każdym starcie (`server/db/database.py:37-51`, `server/db/migrations.py`) | WAL + `busy_timeout=5000`, tabela `schema_migrations`, transakcja per krok, test idempotencji | M |
| P2-7 | Obserwowalność | `traffic_metrics` to stałe `{"total_requests":150,"file_downloads":1}` (`server/routes/system.py:118-121`); brak logów strukturalnych | liczniki 2xx/4xx/5xx, avg/max ms, aktywne WS, pobrania APK/firmware; logi key=value z `request_id` dla 5xx i >1000 ms; `active_websockets` | S/M |
| P2-8 | Firmware — OTA | `has_update = os.path.exists(bin)` (`devices_runtime.py:97`), wersja na sztywno w 2 miejscach serwera, urządzenie porównuje `!=` → możliwy downgrade/pętla OTA; brak MD5/weryfikacji pobrania (`esp32_cyd.ino:1658-1699`, `:1664`), `setInsecure` (`:1604,:1718`) | jedno źródło wersji + metadane obok `.bin`, porównanie semver, digest/MD5, watchdog postępu, licznik nieudanych OTA w NVS | M |
| P2-9 | Firmware — sieć/offline | CYD poza domyślnym reconnectem nie odzyskuje łączności; akcja offline przepada (zmiana tylko lokalna), brak komunikatu błędu (`esp32_cyd.ino:983-1162`); ESP8266: brak WiFi przy starcie → trwały tryb parowania bez timeoutu, otwarty AP z hasłem WiFi (`esp8266_d1mini.ino:253-302,385-398,806`) | backoff + re-skan, kolejka akcji w NVS, timeout parowania, AP z hasłem, nie pokazywać hasła w portalu | M |
| P2-10 | Firmware — kontrakt | Brak wersji schematu JSON; `status` defaultowane do `"free"` i `is_active` do `true` po cichu (`esp32_cyd.ino:1004,1050`, `esp8266:584-586`), błędy `deserializeJson` ignorowane | `schema_version` + walidacja pól, przy błędzie utrzymać ostatni stan i pokazać awarię zamiast „WOLNE” | S/M |
| P2-11 | Firmware — bezpieczeństwo | `ArduinoOTA.setPassword("admin123")` (`esp32_cyd.ino:274`), portal ESP8266 przyjmuje `http://` i dowolny `serverUrl`/token, CYD woła limit przez `/api/v1/rooms/{roomNumber}/alert-limit` (`:1115`) bez powiązania z urządzeniem | losowe hasło OTA przy provisioningu, wymuszone HTTPS + pinning CA, użycie `/api/v1/device/alert-limit` i sprawdzanie kodów HTTP | S/M |
| P2-12 | PWA / iOS | `apple-touch-icon` 192 px RGBA z przezroczystością (`web/index.html:19`), brak splash, `manifest.json` bez `scope`/`id`/`lang`, `theme_color #000000` ≠ `background_color #141E2B`, brak service workera (offline), brak `<meta viewport>` w źródle | ikona 180×180 nieprzezroczysta, splash, `scope:"/"`,`id:"/"`,`lang:"pl"`, ujednolicone kolory, decyzja o minimalnym SW; sprawdzić build na iOS | S |
| P2-13 | iOS/macOS (issue #7) | Brak `PrivacyInfo.xcprivacy` w `ios/`/`macos/`, brak dokumentacji builda macOS; na Linuksie nie da się zbudować | dodać plik prywatności, dopracować `Info.plist`, opisać w README: unsigned/ad-hoc + Gatekeeper „Open Anyway”, PWA jako jedyna darmowa ścieżka iOS | S |
| P2-14 | Dostępność | 0 wystąpień `Semantics`/`semanticLabel` w `lib/`; fonty mapy 7–11 px (`interactive_floor_map.dart:860+`), `textFaint 0x59FFFFFF` ≈3,6:1 (`app_theme.dart:54`), chipy ~28 dp, brak obsługi `textScaler` | etykiety semantyczne per sala, minimalny rozmiar tekstu, kontrast ≥4,5:1, 48 dp, clamp skali tekstu | M |
| P2-15 | Flutter — testy | 3 pliki / 113 linii testów na 13,7 tys. linii kodu; `widget_test.dart` to smoke bez asercji logiki | testy jednostkowe: `Room.fromMap/toMap`, `RoomSession.durationFormatted`, kolejność kolorów (`room_colors.dart`), `_plural`, `shouldUpdate`, parser SVG | M |
| P2-16 | CI — artefakty | CI nie buduje SPA/APK; wydanie zależy od jednej maszyny z Flutterem 3.47.5 | workflow na tag: `flutter build web --release` + walidacja `main.dart.js` i `?v=`, artefakt do pobrania | M |

---

## P3 — dług i higiena (planowo, przy okazji)

| # | Obszar | Dowód | Propozycja | Wysiłek |
|---|---|---|---|---|
| P3-1 | Monolity Flutter | `room_main_screen.dart` 3309 l., `interactive_floor_map.dart` 1599, `room_sync_service.dart` 1541 (limit AGENTS.md: 500 twardy) | podział wg odpowiedzialności: ekran (stan/filtry, dialogi, widoki), `sync/` (http, auth, rooms, devices, events, admin, ws), `map/` (canvas, gestures, painters, legend, svg). Wysiłek L, robić etapami z testami | L |
| P3-2 | Martwe stuby | `room_sync_service.dart:1392` (`resetRemoteRooms`), `:1419` (`setRemoteFloorAvailability`) zwracają `true` bez żądania; `room_database_helper.dart:900` to samo | usunąć albo zaimplementować | S |
| P3-3 | Wycieki | `guide_screen.dart:38` subskrypcja WS bez `cancel` w `dispose`; 38 kontrolerów bez `dispose` w `lib/`; `setState(() {})` w kilku miejscach | ujednolicić `dispose`, usunąć puste `setState` | S |
| P3-4 | Ciche błędy | 23× `catch (_) {}` w `room_sync_service.dart` — brak logu i informacji dla użytkownika | jeden `_request<T>()` z logiem + mapowaniem błędów, `lastErrorMessage` zawsze wypełnione | M |
| P3-5 | Duplikacja wersji/URL | wersja 3× w Dart + 2× w Pythonie; domyślny URL 3× (`room_sync_service.dart:23`, `app_update_service.dart:78`, `diagnostics_service.dart:76`) | jeden `lib/app_version.dart` + `AppConfig.baseUrl`, generowany lub checkowany w CI | S |
| P3-6 | Architektura sync | `RoomSyncService.instance` w widgetach i w warstwie DB (`room_database_helper.dart:5`) — cykl DB↔sieć, brak mockowania | interfejs `RoomApi`/`RoomRepository` wstrzykiwany z `main.dart` | M |
| P3-7 | i18n | 815 literałów PL w kodzie, brak `flutter_localizations`; date picker po angielsku (`main.dart` bez delegacji) | dodać delegacje `pl` + `intl` (S), pełna ekstrakcja później (L) | S/L |
| P3-8 | Wydajność Fluttera | mutacja `_baseAngleDeg` w `build` (`interactive_floor_map.dart:1255`), stałe listy tworzone co build, liniowe `_findRoom`, brak `const` | przenieść obliczenia poza `build`, `const`, indeks sal | M |
| P3-9 | CI — higiena | limity 300/400/500 linii istnieją tylko w AGENTS.md; 19 plików ≥300, 11 >500 linii | `scripts/check_file_lengths.py` z whitelistą w CI | S |
| P3-10 | Martwe narzędzia | `server/e2e_smoke.py` duplikuje listę testów i nie jest w CI; `restore_backup.py` cytuje nieistniejący skrypt | usunąć/ podpiąć pod `unittest discover`, naprawić docstring | S |
| P3-11 | Geometria planu | `svg_polygon_ids()` parsuje pliki `.dart` regexem (`server/db/seed.py:116-124`); trzy źródła prawdy numerów sal | przy okazji roadmapy 2.2 wynieść geometrię do JSON/SVG z jednym źródłem | M |
| P3-12 | Zależności/audyt | brak Dependabota i `pip-audit`; CI nie skanuje sekretów | Dependabot + GitHub secret scanning (zero kodu), opcjonalnie `pip-audit` | S |
| P3-13 | Rozmiar APK | uniwersalny APK ~57 MB (`server/app_version.json`), brak R8/shrinkResources | `--split-per-abi` + R8 (ryzyko: Release zakłada jeden APK) | M |

---

## Plan wdrożenia (propozycja)

**Etap 1 — „quick wins” (1–2 dni, same S):** P0-1, P0-3, P0-4, P1-4, P1-6, P1-9, P1-10, P1-11, P1-12, P3-2. Efekt: zamknięta dziura traversal, poprawna świeża baza, deterministyczne wydania, CI łapie regresje i rozjazdy wersji.

**Etap 2 — twardnienie (3–5 dni, S/M):** P0-2, P1-1, P1-2, P1-3, P1-5, P1-7, P1-8, P0-5 (decyzja + keystore). Efekt: brak domyślnych poświadczeń, hashowane tokeny, brak IDOR, backup i bezpieczny rollback.

**Etap 3 — stabilność i obserwowalność (1–2 tygodnie, M):** P2-2 (outbox), P2-3, P2-5, P2-6, P2-7, P2-8, P2-9, P2-10, P2-11, P2-15. Efekt: offline bez utraty zmian, OTA bez pętli, realne metryki i health.

**Etap 4 — porządki i UX (2–4 tygodnie):** P3-1 (podział Fluttera), P2-1, P2-4, P2-12, P2-13, P2-14, P2-16, reszta P3. Efekt: czytelny kod, lepsza dostępność, dopracowane PWA i macOS (issue #7).

Szacunki są zgrubne (1 osoba; w tym środowisku brak Fluttera i Arduino — buildy i tak wymagają maszyny z SDK).

---

## Decyzje wymagające człowieka (zgodnie z AGENTS.md)

1. **Rotacja poświadczeń produkcyjnych** — hasła demo, tokeny urządzeń; czy produkcja ma jeszcze domyślne konta (stan bazy poza repo).
2. **Keystore APK** — jednorazowa zmiana podpisu oznacza dla użytkowników odinstalowanie/reinstalację; wybrać moment (np. przy okazji 1.4.0).
3. **Podniesienie wersji, tag `vX.Y.Z`, GitHub Release** — tylko po zatwierdzeniu; po zmianach zaktualizować `CHANGELOG.md`.
4. **Zakres refaktoru Fluttera** — podział 3309-liniowego ekranu to duży diff; ustalić, czy robimy etapami, czy przed wydaniem.
5. **WAL/migracje na produkcji** — wymaga okna serwisowego i backupu.

---

## Weryfikacja tez z `ROADMAP.md` 2.5 (stan faktyczny kodu)

| Teza | Status | Dowód |
|---|---|---|
| Tokeny użytkowników jawnie | **potwierdzona** | `public_auth.py:235-238`, `deps.py:89-93,260-267` |
| Anonimowy `PATCH /rooms/{id}/alert-limit` | **już naprawione** | `rooms.py:367-368` wymaga user/device; test API-29 |
| Brak max w `/api/v1/device/alert-limit` | **już naprawione** | `devices_runtime.py:256-260`; test API-33 |
| `lock_layout` nieegzekwowany | **potwierdzona (flaga martwa)** | brak `ensure_room_unlocked(..., "lock_layout")`; layout tylko admin |
| Brak walidacji `default <= max` | **potwierdzona** | `rooms.py:473-500`; test: 9000 przy max 100 → 200 |
| `traffic_metrics` stałe | **potwierdzona** | `system.py:118-121`; dwa wywołania identyczne |

Wniosek: `ROADMAP.md` wymaga aktualizacji — dwie luki są zamknięte, a została martwa flaga i brak walidacji ustawień.

---

## Jak odtworzyć dowody

```bash
cd /root/Projekt_inf_sale

# testy kontraktowe (40 testów)
python3 -m venv /tmp/venv && /tmp/venv/bin/pip install -r requirements.txt
DB_PATH=/tmp/audit.db /tmp/venv/bin/python -m unittest \
  server.tests.test_contract server.tests.test_guide_contract \
  server.tests.test_device_display_contract server.tests.test_app_refresh_contract

# świeża baza i polskie znaki
DB_PATH=/tmp/fresh.db /tmp/venv/bin/python - <<'EOF'
import os; os.environ['DB_PATH']='/tmp/fresh.db'
from server.sync_server import init_db
import sqlite3; init_db(); c=sqlite3.connect('/tmp/fresh.db')
print(sorted({r[0] for r in c.execute("SELECT floor FROM rooms")}))
EOF

# lint i format
/tmp/venv/bin/pip install ruff
/tmp/venv/bin/ruff check server/ build_and_deploy.py
/tmp/venv/bin/ruff format --check server/ build_and_deploy.py

# sonda path traversal i stałych metryk — patrz testy z sekcji P1-9/P0-1
```

---

## Załącznik: pełna lista znalezisk

| ID | Priorytet | Obszar | Lokalizacja | Wysiłek |
|---|---|---|---|---|
| P0-1 | P0 | backend | `server/routes/system.py:248-264` | S |
| P0-2 | P0 | backend/firmware | `migrations.py:262,269,282-289`, `schema.py:35,37`, `esp32_cyd.ino:135`, `esp8266_d1mini.ino:962` | M |
| P0-3 | P0 | backend | `server/db/seed.py:45-61`, `migrations.py:48-55,305`, `schema.py:122-130` | S |
| P0-4 | P0 | wydania | `release_assets.ps1:42-70`, `server/deploy_from_github.sh:46-90` | S |
| P0-5 | P0 | Android | `android/app/build.gradle.kts:34-35` | M |
| P1-1 | P1 | backend | `public_auth.py:235-238`, `deps.py:89-93,260-267` | M |
| P1-2 | P1 | backend | `rooms.py:358-414,215-337`, `devices_runtime.py:224-280` | M |
| P1-3 | P1 | backend | `public_auth.py:57-94,222-320` | S |
| P1-4 | P1 | backend | `rooms.py:473-500` | S |
| P1-5 | P1 | backend/UI | brak użycia `lock_layout`; `admin.py:160-217` | S/M |
| P1-6 | P1 | backend | `system.py:70-82` | S |
| P1-7 | P1 | backend | `server/restore_backup.py`, brak skryptu backupu | M |
| P1-8 | P1 | wydania | `deploy_from_github.sh:32,40-44,90` | S |
| P1-9 | P1 | CI | `.github/workflows/ci.yml:25`, `ruff.toml` | S |
| P1-10 | P1 | docs | `README.md:7,115`, `ROADMAP.md:3,7`, `TEST_PLAN.md:7,147` itd. | S |
| P1-11 | P1 | Flutter | `app_update_service.dart:103` | S |
| P1-12 | P1 | Flutter | `room_database_helper.dart:716` | S |
| P2-1…P2-16 | P2 | — | jak w tabeli P2 | S–L |
| P3-1…P3-13 | P3 | — | jak w tabeli P3 | S–L |
