# Historia zmian

Wpisy w sekcji bieżącej wersji opisują zmiany wprowadzone bez podnoszenia numeru wersji. Dopisuj nowe pozycje, nigdy nie usuwaj ani nie nadpisuj istniejących. Przed commitem i przed wydaniem sprawdź `git log <ostatni tag>..HEAD` i uzupełnij brakujące wpisy — także zmiany innych kontrybutorów. Notatki Release powstają z tej sekcji.

## 1.3.39 (2026-12-17)

- Wersja: podniesiono do 1.3.39 (44).
- Wydanie: AAB dla Google Play (1.3.39/44) bez uprawnienia `REQUEST_INSTALL_PACKAGES` oraz APK `direct` z samoaktualizacją; wdrożenie serwera 1.3.39 przez Release.
- Android/Google Play: warianty produktu `play` i `direct`; wariant `play` usuwa z manifestu `REQUEST_INSTALL_PACKAGES`, a `direct` zachowuje samoaktualizację APK.
- Sale: zaktualizowano domyślne nazwy, kategorie, opisy i pojemności sal wg plakatu X Edycji Nocy Nauki PRz (`server/db/seed.py`, `lib/data/initial_rooms.dart`) i usunięto stare migracje renumeryzacji parteru; wszystkie sale domyślnie wolne, blokady i `SVG_ASSIGNED` bez zmian.
- Backend: obsługa `customNote` przy tworzeniu i edycji sali (`POST /api/v1/admin/rooms`, `PATCH /api/v1/admin/rooms/{id}`); dodano `POST /api/v1/admin/rooms/reset-defaults` (tylko administrator) przywracający domyślne metadane sal i zwalniający wszystkie sale; przycisk „Przywróć domyślne sale PRz” jest tylko dla administratora i korzysta z tego endpointu.
- Naprawy: WebSocket `/api/v1/ws` — `websockets` w `requirements.txt` i instalacja w venv usługi przy autodeployu, klient obsługuje nieudany handshake bez nieobsłużonego wyjątku; usunięto logi SQLite `duplicate column name` przez sprawdzanie `PRAGMA table_info(rooms)`.
- UI: przyciski „Usuń salę”/„Edytuj dane” w szczegółach sali widoczne tylko dla administratora; etykiety statystyk zawijane zamiast ucinane, przyciski statusu bez łamania wyrazów, krótszy podtytuł nagłówka, etykiety mapy dopasowane do wielokąta sali, responsywny nagłówek tablicy TV (`TvDashboardHeader`).
- Naprawy: autodeploy przycina białe znaki z `wc -c` (zgodność z macOS/BSD), harness testuje stub `wc` z wiodącymi spacjami; `server/restore_backup.py --list/--restore` korzysta z `DB_PATH`/`BACKUP_DIR` i katalogu `<baza>/backups`; alias `/api/v1/esp8266-firmware.bin` bez parametru `chip` zwraca firmware ESP8266.
- Testy i dokumentacja: zaktualizowano wersje i opis testów w README, TEST_PLAN, DEVELOPER_GUIDE, API_REFERENCE i ROADMAP.
- Plan testów: odświeżono `TEST_PLAN.md` do 1.3.39+44 — usunięto wiersz INF-10 wskazujący nieistniejący skrypt `sprawdz_wszystko.py`, zaktualizowano LIMIT-05/06, LOCK-04 i BKP-01/02, dodano scenariusze ADMIN-09/10 (`customNote`, `reset-defaults`), APP-06/07 (Google Play, iOS/PWA) i SRV-07 (CI) oraz notkę o aktualizacji numeru wersji przy wydaniu.

- Bezpieczeństwo: ArduinoOTA w CYD używa losowego, unikalnego dla urządzenia hasła zapisanego w NVS (`cyd_config/ota_pass`) i wypisywanego na porcie szeregowym zamiast `admin123`; zaktualizowano `esp32_cyd/README_CYD.md` i przebudowano `server/cyd_firmware.bin`.
- Backend: migracja z przestarzałego `@app.on_event("startup")` na `lifespan` (z anulowaniem zadań w tle przy zamknięciu); CORS domyślnie dopuszcza tylko domenę produkcyjną i lokalne adresy (`CORS_ORIGINS`), bez credentials.
- Refaktor: podzielono `server/routes/public_auth.py` na moduły `public_auth.py`, `public_devices.py` i `public_rooms.py`; rozdzielono `app_update_service.dart` na części `app_update_info.dart` i `app_update_dialogs.dart`; wydzielono `EspPairingBanner` i `WebAppInfoCard`; cztery pliki powyżej miękkiego limitu 400 linii zmniejszono poniżej progu i usunięto `esp_devices_dialog.dart` z baseline.
- Desktop: poprawiono branding Linux/Windows/macOS (`dostepnosc_sal`, `io.github.overrloss.roomavailability`, `pl.prz.dostepnoscsal.RunnerTests`, tytuły okien i metadane plików „Dostępność Sal”).
- Dokumentacja: README i API_REFERENCE opisują `CORS_ORIGINS` oraz nowe hasło ArduinoOTA CYD.

## 1.3.38 (2026-12-16)

- Android/Google Play: dodano warianty produktu `play` i `direct`; wariant `play` usuwa z manifestu `REQUEST_INSTALL_PACKAGES`, bo Google Play nie dopuszcza samoaktualizacji APK, a wariant `direct` zachowuje ją dla instalacji z serwera.
- Wydanie: nowy AAB dla Google Play (1.3.38/43) bez uprawnienia do instalowania pakietów; APK `app-direct-release.apk` pozostaje kanałem sideload z samoaktualizacją.
- Wersja: podniesiono do 1.3.38 (43).
- Naprawy: WebSocket `/api/v1/ws` — `websockets` w `requirements.txt` i instalacja w venv usługi przy autodeployu, klient obsługuje nieudany handshake bez nieobsłużonego wyjątku; usunięto logi SQLite `duplicate column name` przez sprawdzanie `PRAGMA table_info(rooms)`.
- UI: przyciski „Usuń salę”/„Edytuj dane” w szczegółach sali widoczne tylko dla administratora; etykiety statystyk zawijane zamiast ucinane, przyciski statusu bez łamania wyrazów, krótszy podtytuł nagłówka, etykiety mapy dopasowane do wielokąta sali, responsywny nagłówek tablicy TV (`TvDashboardHeader`).
- Backend: obsługa `customNote` przy tworzeniu i edycji sali (`POST /api/v1/admin/rooms`, `PATCH /api/v1/admin/rooms/{id}`).
- Sale: zaktualizowano domyślne nazwy, kategorie, opisy i pojemności sal wg plakatu X Edycji Nocy Nauki PRz (`server/db/seed.py`, `lib/data/initial_rooms.dart`) oraz usunięto stare migracje renumeryzacji parteru; wszystkie sale domyślnie wolne, blokady i `SVG_ASSIGNED` bez zmian.
- Backend: dodano `POST /api/v1/admin/rooms/reset-defaults` (tylko administrator) przywracający domyślne metadane sal i zwalniający wszystkie sale; przycisk „Przywróć domyślne sale PRz” jest tylko dla administratora i korzysta z tego endpointu.

## 1.3.37 (2026-12-16)

- UI: w menu web dodano pobieranie buildu iOS (symulator) oraz opcję „Zainstaluj na iOS (PWA)” z instrukcją „Udostępnij → Dodaj do ekranu głównego”; PWA nie wymaga konta Apple Developer i nie ma trybu offline.
- Backend: scalono gałąź `feature/frontend-backend-communication` — wspólna logika statusu sali w `server/core/room_service.py`, jedno źródło wersji firmware w `server/core/firmware.py`, uproszczone trasy `rooms.py` i `devices_runtime.py`.
- Frontend: jedno źródło wersji aplikacji w `AppConfig` (nagłówek używa `AppConfig.appVersion`), ujednolicona obsługa błędów API (`setError` z kodem statusu), `changeRoomStatus` i `setRoomAlertLimit` zwracają zaktualizowaną salę.
- Naprawy: brakujące importy `ws_manager`, `parse_iso` i `timedelta` po refaktorze, `setBreakStatus` zwraca `Room?` wraz z wywołaniem w panelu głównym, sortowanie importów w `system.py`.
- Android/Google Play: w wersji zainstalowanej z Google Play (instalator `com.android.vending`) wykryto instalator i wyłączono samoaktualizację APK; aktualizacje dostarcza sklep, a „Sprawdź aktualizacje” pokazuje odpowiedni komunikat.
- Wydawanie: `release_assets.ps1` wykrywa istniejący asset Release o innym rozmiarze niż lokalny plik i przerywa pracę z komunikatem o użyciu `-Force` zamiast go pomijać; poprawnie odczytuje pojedynczy obiekt z listy assetów.
- Android/Google Play: nowy `applicationId` i `namespace` `io.github.overrloss.roomavailability`, podpis release z `android/key.properties` i keystore poza repozytorium (bez tego pliku build używa klucza debug); wpisy `android/key.properties` i `*.jks` dodano do `.gitignore`, a instrukcję budowania AAB dopisano do `README.md`.

## 1.3.36 (2026-12-14)

- CI: workflow `Apple builds` (macOS runner) buduje aplikację na macOS (podpis ad-hoc) i iOS dla symulatora, dołącza je do opublikowanego Release jako `DostepnoscSal_macOS_vX.Y.Z.zip` i `DostepnoscSal_iOS_Simulator_vX.Y.Z.zip`; ręczne uruchomienie przez Actions zapisuje je jako artefakty. Nie wymaga konta Apple Developer ani sekretów. Instrukcja uruchomienia w `README.md`. Przed buildem wybierany jest najnowszy stabilny Xcode z runnera (SDK iOS 27 / macOS 27).
- iOS/macOS: pliki `PrivacyInfo.xcprivacy` podpięte do targetu `Runner` w `project.pbxproj`.
- macOS: `PRODUCT_NAME` zmieniony na `DostepnoscSal` (plik `DostepnoscSal.app`) — z polskimi znakami w nazwie pliku build Xcode 27 kończył się błędem CodeSign `code object is not signed at all`; nazwa widoczna dla użytkownika (`CFBundleName`, `CFBundleDisplayName`) pozostaje „Dostępność Sal”.
- iOS: opcjonalny `ios/Flutter/Local.xcconfig` (ignorowany przez git, wzór w `Local.xcconfig.example`) pozwala podpisać build własnym Team ID na iPhonie.
- Wydanie: Release `v1.3.36` uzupełniony assetami (APK 59,3 MB / sha256, `web_v1.3.36.zip`, firmware) i wdrożony na produkcję — `/api/app-version` 1.3.36 (41), SPA `v=41`, health `ok`.
- Wydanie: opublikowany GitHub Release `v1.3.36` (wersja 1.3.36+41) bez assetów; APK i SPA dołączone po zbudowaniu, autodeploy pomija niekompletny Release.
- Bezpieczeństwo: limity pól żądań i walidacja użytkownika; hasła `pbkdf2_sha256$600000` z migracją, tokeny sesji SHA-256 z migracją, rate-limiting logowania i parowania, rotacja wspólnego hasła unieważnia stare, usunięcie demo-tokenów oraz wsparcie `SERVER_ADMIN_PASSWORD`.
- Naprawy: spójność operatorów i sal — edycja sali synchronizuje przypisanie, usuwanie sprząta sesje i urządzenia, dezaktywacja odpina salę; ESP8266 poprawnie zwraca `chip: esp8266` i `firmware_url` dla aliasu `chip=wemos`; naprawa podwójnego kodowania polskich znaków w bazie.
- Wydania i deploy: `/api/v1/health` zwraca 503 `degraded` przy awarii bazy, co uruchamia rollback autodeployu; test rollbacku przy braku health; weryfikacja sha256 i `flock` w deployu; `check_versions.py` blokuje build przy niespójnych wersjach; Release zawiera kompletny APK i SPA.
- Testy: 136 testów backendu kontraktowego (użytkownicy, wydarzenia, sale, urządzenia, firmware, walidacja, rejestracja wyświetlaczy, sesje i heartbeat, spójność administracyjna, hasła i tokeny, rate limit, health, metryki, konfiguracja bazy, nagłówki HTTP, realtime, backup) — jednym zestawem.
- Refaktor: podział monolitów Fluttera na moduły (ekran główny, serwis synchronizacji, dialogi, mapa, widgety, API) z zachowaniem kontraktu oraz bramka długości plików.
- CI: `unittest discover`, ruff, `check_versions.py`, `check_file_lengths.py`, testy autodeployu i rollbacku; Dependabot ograniczony do aktualizacji patch/minor.
- Dokumentacja: zbiorcza aktualizacja README, przewodnika, API, planu testów, roadmapy i statusów wdrożenia.
- UI: w menu web dodano „Pobierz aplikację na iOS” — otwiera build symulatora iOS z najnowszego Release (przeznaczony do Xcode, nie do instalacji na telefonie).
- UI: w menu web dodano „Zainstaluj na iOS (PWA)” — otwiera stronę z instrukcją „Udostępnij → Dodaj do ekranu głównego” w Safari (darmowa aplikacja bez konta Apple Developer).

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
