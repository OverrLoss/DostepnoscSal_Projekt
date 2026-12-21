# Plan testów manualnych

Dokument przeznaczony dla osoby wykonującej testy przed wydaniem nowej wersji. Nie wymaga automatyzacji. Każdy scenariusz należy wykonać na instancji testowej lub na kopii bazy, nie na produkcyjnej `server/rooms_backend.db`.

Aktualny stan: aplikacja `1.3.39+44`, firmware CYD `1.3.9`, ESP8266 `1.3.11`. Przy podnoszeniu wersji zaktualizuj numer w tym dokumencie (sekcja 0 i REL-01) oraz w `README.md`/`ROADMAP.md`/`API_REFERENCE.md`/`DEVELOPER_GUIDE.md`.

## 0. Przygotowanie stanowiska

- [ ] Odnotuj wersję aplikacji z ekranu głównego i z `pubspec.yaml` (`1.3.39+44`), wersje firmware (CYD `1.3.9`, ESP8266 `1.3.11`) oraz numer tagu Git.
- [ ] Uruchom backend poleceniem `python server/sync_server.py` i potwierdź dostęp do `http://localhost:8081/docs` oraz `http://localhost:8081/`.
- [ ] Przygotuj konta: `admin`, operator z przypisaną salą i dostęp do widoku gościa (przeglądarka bez tokenu).
- [ ] Zrób kopię bazy przed testami mutującymi. Pełny zestaw testów uruchamia się przez `DB_PATH=/tmp/test.db python -m unittest discover -s server/tests -p "test_*.py"` na tymczasowej bazie; nie uruchamiaj testów mutujących na bazie produkcyjnej. Kompilacja sprawdza moduły z `.github/workflows/ci.yml` (server/core, server/db, server/routes, server/tests, build_and_deploy.py).
- [ ] Przygotuj co najmniej dwa klientów jednocześnie (na przykład dwie karty przeglądarki albo przeglądarka i telefon), aby sprawdzić aktualizacje na żywo.
- [ ] Narzędzia pomocnicze: przeglądarka z konsolą, telefon z APK, opcjonalnie `curl` lub `Invoke-RestMethod` do wywołań API.

### Zasady pracy osoby testującej

- [ ] Nie edytuj żadnych plików w repozytorium (kod, konfiguracja, wersje, pliki `.ino`, `.json`, `.yaml`, `.py`, `.dart`) — twoim zadaniem jest wyłącznie wykonanie scenariuszy i spisanie raportu
- [ ] Nie commituj, nie pushuj ani nie taguj niczego do Git
- [ ] Nie podnoś wersji aplikacji ani firmware (`pubspec.yaml`, `app_version.json`, pliki `.ino`)
- [ ] Testy mutujące wykonuj wyłącznie na tymczasowej bazie przez `DB_PATH`, nigdy na `server/rooms_backend.db`
- [ ] Nie wdrażaj zmian na serwerze produkcyjnym ani nie dotykaj plików `.cloudflared/`, tokenów, `*.apk`, `*.bin`, `*.db`
- [ ] Twoim jedynym wynikiem pracy jest raport z testów (identyfikator scenariusza, data, środowisko, wynik PASS/FAIL, uwagi)

**Rygory:** każda nieautoryzowana zmiana w kodzie, commit, testy na bazie produkcyjnej, zmiana wersji lub wdrożenie na produkcję powoduje uznanie pracy za nieważną i konieczność jej powtórzenia.

Wyniki wpisuj w tabelę na końcu pliku albo w osobny arkusz: identyfikator scenariusza, data, środowisko, wynik (PASS/FAIL), uwagi.

---

## 1. Uruchomienie i infrastruktura

| ID | Scenariusz | Oczekiwany wynik |
|---|---|---|
| INF-01 | `GET /api/v1/health`, `/api/health`, `/api/server-info`, `/api/service-info` | `200` ze `status: ok` i `database: {ok: true}`, poprawny `lanUrl`, `contract_version: 0.1`, czas pracy i rozmiar bazy. `traffic_metrics` to rzeczywiste liczniki (rosną wraz z ruchem). Przy niedostępnej bazie health zwraca `503` i `status: degraded` |
| INF-02 | Otwórz `/docs` i `/api/v1/openapi.json` | Swagger i schemat zawierają grupy Public, Auth, Rooms, Limits, Admin, Devices, System, Firmware |
| INF-03 | Otwórz adres główny serwera | Ładuje się SPA z `build/web/`. Jeśli katalogu brak, widoczny jest komunikat informacyjny zamiast strony |
| INF-04 | Wyślij `DISCOVER_ROOM_SERVER` na `255.255.255.255:8082` z innego urządzenia w LAN | Odpowiedź `ROOM_SERVER_ANNOUNCEMENT` z poprawnym `lanUrl`. Upewnij się, że serwer został uruchomiony jako skrypt, nie tylko zaimportowany |
| INF-05 | Otwórz `https://sale.pwojtaszek.5g.in` | Aplikacja działa przez tunel Cloudflare, bez błędów mixed content i certyfikatu |
| INF-06 | Zrestartuj serwer w trakcie otwartej aplikacji | Klient WS łączy się ponownie z opóźnieniem 3 s do 60 s, dane wracają bez odświeżania strony |
| INF-07 | Sprawdź nagłówki odpowiedzi (`curl -I`) dla `/` i `/api/v1/health` | `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, `Permissions-Policy`; po HTTPS także `Strict-Transport-Security` |
| INF-08 | Sprawdź cache wersjonowanych zasobów SPA oraz `index.html` | Zasoby wersjonowane: `Cache-Control: public, max-age=31536000, immutable`; `index.html`/`flutter_bootstrap.js`: `no-cache, no-store, must-revalidate` |
| INF-09 | Wywołaj `GET /../etc/passwd` oraz nieznany `/api/nie-ma-takiego` | Próba wyjścia poza katalog SPA odrzucona; nieznane `/api/*` zwraca JSON `404`, nie HTML |

---

## 2. Logowanie i role

| ID | Scenariusz | Oczekiwany wynik |
|---|---|---|
| AUTH-01 | Zaloguj się jako `admin` | Otrzymujesz token, `/api/v1/auth/me` zwraca `role: admin` i pełną listę sal |
| AUTH-02 | Zaloguj się jako operator | `role: operator`, `GET /api/v1/rooms` zwraca wyłącznie salę przypisaną do konta |
| AUTH-03 | Logowanie z błędnym hasłem | Błąd autoryzacji, brak tokenu |
| AUTH-04 | `POST /api/v1/auth/refresh` ważnym tokenem | Nowy token, stary przestaje działać |
| AUTH-05 | `POST /api/v1/auth/logout`, potem użycie tokenu | Token odrzucony |
| AUTH-06 | Gość próbuje zmienić status sali | `403 FORBIDDEN` z kodem błędu w envelope `error` |
| AUTH-07 | Operator próbuje zmienić status innej sali | `403 FORBIDDEN` |
| AUTH-08 | Operator zmienia status swojej sali | Zmiana zapisana, widoczna u admina i gościa |
| AUTH-09 | Wykonaj 11 nieudanych logowań `POST /api/v1/auth/login` z jednego IP | Po 10. próbie `429 RATE_LIMITED` z `details.retry_after_seconds`; udane logowanie zeruje licznik |
| AUTH-10 | Jako admin utwórz użytkownika z hasłem krótszym niż 8 znaków (`POST /api/v1/admin/users`) | `422` walidacji; poprawny login 3–64 znaki, rola tylko `admin`/`operator`/`guide` |

---

## 3. Statusy sal, sesje i przerwy

| ID | Scenariusz | Oczekiwany wynik |
|---|---|---|
| ROOM-01 | Z sali wolnej ustaw `occupied` z imieniem zajmującego | Status zajęty, pojawia się licznik czasu i imię w karcie sali, w bazie powstaje aktywna sesja |
| ROOM-02 | Zmień imię zajmującego przez `PATCH /rooms/{id}/occupant` | Nowa nazwa widoczna u wszystkich klientów po WS `room.updated` |
| ROOM-03 | Ustaw `occupied` z `is_break=true` | Sala zajęta, brak licznika i alertu, ewentualna sesja zakończona, w historii widać `ended_at` |
| ROOM-04 | Z przerwy przejdź ponownie na `occupied` bez `is_break` | Tworzy się nowa sesja z czasem liczonym od nowa |
| ROOM-05 | Ustaw `free` | Sesja zamknięta, licznik znika, sala wolna u wszystkich klientów |
| ROOM-06 | Sprawdź `GET /rooms/{id}/sessions` i `/alerts` | Historia zawiera sesje i alerty, maksymalnie 50 wpisów, poprawne znaczniki czasu UTC |
| ROOM-07 | Zmień status tej samej sali z dwóch klientów niemal jednocześnie | Ostatnia zmiana wygrywa, obaj klienci ostatecznie pokazują ten sam stan, nie ma dwóch aktywnych sesji |
| ROOM-08 | Ustaw `occupied` z `occupant_name` dłuższym niż 40 znaków | Walidacja odrzuca żądanie (`422`) |

---

## 4. Blokady opcji sali

| ID | Scenariusz | Oczekiwany wynik |
|---|---|---|
| LOCK-01 | Włącz `lock_status`, spróbuj zmienić status jako operator i jako admin | Operator dostaje błąd blokady, admin przechodzi (administrator omija blokady) |
| LOCK-02 | Włącz `lock_status`, wyślij `POST /api/v1/device/status` tokenem urządzenia | Zmiana odrzucona mimo uprawnień urządzenia |
| LOCK-03 | Włącz `lock_info`, spróbuj zmienić imię zajmującego i limit sali | Zmiana odrzucona dla użytkownika, admin przechodzi |
| LOCK-04 | Włącz `lock_layout`, spróbuj edytować układ sali (pozycję, skalę, kąt) jako operator | Edycja układu (pozycje/skala/kąt) jest dostępna tylko dla administratora; `lock_layout` jest flagą informacyjną zwracaną w API i nie blokuje dodatkowo admina |
| LOCK-05 | Wyłącz blokady przez `PATCH /admin/rooms/{id}/locks` | Pola w odpowiedzi i w reprezentacji sali wracają do `false` |

---

## 5. Limity czasu i alerty

| ID | Scenariusz | Oczekiwany wynik |
|---|---|---|
| LIMIT-01 | Sprawdź domyślne ustawienia: `GET /admin/settings` | `default_alert_limit_seconds = 900`, `max_alert_limit_seconds = 7200` |
| LIMIT-02 | Ustaw limit sali na krótki czas testowy i zajmij salę | Po upływie limitu pojawia się alert `occupancy_limit_exceeded`, zdarzenie WS `alert.created`, licznik pokazuje przekroczenie |
| LIMIT-03 | Zmień limit aktywnej sesji przez `PATCH /sessions/{id}/alert-limit` | `alert_due_at` przesuwa się zgodnie z nowym limitem; limit liczony jest jednak od `started_at`, nie od chwili zmiany |
| LIMIT-04 | Ustaw limit powyżej 7200 s przez `PATCH /rooms/{id}/alert-limit` | Błąd `ALERT_LIMIT_EXCEEDS_MAXIMUM` z `details.maximum_seconds` |
| LIMIT-05 | Wyślij `POST /api/v1/device/alert-limit` z wartością powyżej maksimum | `400 ALERT_LIMIT_EXCEEDS_MAXIMUM` — endpoint respektuje `max_alert_limit_seconds` |
| LIMIT-06 | Wyślij `PATCH /rooms/{id}/alert-limit` bez tokenu | `401 UNAUTHENTICATED` — gość nie zmienia limitu sali |
| LIMIT-07 | Sprawdź alerty dwukrotnie dla tej samej sesji | W bazie jest najwyżej jeden alert danego typu na sesję (unique constraint) |

---

## 6. Administracja

| ID | Scenariusz | Oczekiwany wynik |
|---|---|---|
| ADMIN-01 | Utwórz salę przez `POST /admin/rooms` | Nowa sala pojawia się na liście i na planie po przeliczeniu pozycji |
| ADMIN-02 | Edytuj nazwę, kategorię, pojemność i opis sali | Zmiany widoczne w karcie sali i w API |
| ADMIN-03 | Usuń salę z historią sesji | Sala znika, sesje i alerty są usuwane kaskadowo, brak błędów referencyjnych |
| ADMIN-04 | Zmień kolejność sal i zresetuj pozycje | `sortOrder` i `posX/posY` aktualizują się zgodnie z żądaniem, plan odświeża się |
| ADMIN-05 | Utwórz operatora i przypisz go do sali | Operator loguje się i widzi tylko swoją salę |
| ADMIN-06 | Zresetuj hasło użytkownika | Nowe hasło działa, stare tokeny użytkownika przestają być ważne |
| ADMIN-07 | Zarejestruj urządzenie | Token zwracany tylko raz, w bazie zapisany jako hash SHA-256, urządzenie widoczne na liście |
| ADMIN-08 | Zmień i usuń urządzenie | Przypisanie sali do urządzenia aktualizuje się poprawnie, usunięcie czyści `rooms.device_id` |
| ADMIN-09 | Utwórz i edytuj salę z polem `customNote` | `customNote` zapisane i zwracane w reprezentacji sali oraz widoczne w szczegółach sali |
| ADMIN-10 | Wywołaj `POST /api/v1/admin/rooms/reset-defaults` jako admin, operator i gość oraz sprawdź przycisk „Przywróć domyślne sale PRz” | Admin: `200`, domyślne nazwy/kategorie/opisy/pojemności przywrócone, `customNote` wyczyszczone, wszystkie sale wolne; operator: `403`, gość: `401`; przycisk w menu widoczny tylko dla admina |

---

## 7. Plan pięter i widoki w aplikacji

| ID | Scenariusz | Oczekiwany wynik |
|---|---|---|
| UI-01 | Przełączaj filtry pięter: parter, piętro, wszystkie | Właściwe sale, parter dodatkowo pokazuje garaż |
| UI-02 | Szukaj sali z polskimi znakami i bez nich (`GARAŻ`, `garaz`, `GARAZ`) | Wyszukiwarka znajduje te same pomieszczenia |
| UI-03 | Zoom (`-`, `+`, reset) i przeciąganie planu | Skala mieści się w zakresie 0.25x do 3.5x, plan nie ucieka z ekranu |
| UI-04 | W trybie edycji przesuń salę i zmień skalę oraz kąt | Zapis trafia do bazy, widok odświeża się u innych klientów, skala mieści się w 0.4 do 3.0 |
| UI-05 | Otwórz tryb TV / kiosk | Widoczne są oba rzuty, zegar z serwera i liczniki wolnych/zajętych sal |
| UI-06 | Przełącz widok mapa / lista i filtr statusów | Lista i mapa pokazują ten sam zestaw sal, filtr działa poprawnie |
| UI-07 | Otwórz kartę sali z różnymi statusami | Wolna, zajęta z timerem i przerwa wyświetlają się odmiennie, przerwa nie ma licznika |

---

## 8. Klient Web i Android

| ID | Scenariusz | Oczekiwany wynik |
|---|---|---|
| APP-01 | Otwórz aplikację w Chrome na różnych szerokościach okna | Układ nie łamie się, plan skaluje się do kontenera |
| APP-02 | Uruchom APK na telefonie w sieci LAN i przez Internet | Połączenie ustanowione, auto-discovery działa w LAN, publiczny URL działa poza LAN |
| APP-03 | Sprawdź ekran aktualizacji aplikacji | Informacja o wersji zgodna z `app_version.json`, przy starszej wersji pojawia się powiadomienie o aktualizacji |
| APP-04 | Pobierz i zainstaluj APK z poziomu aplikacji (na urządzeniu testowym) | Pobieranie postępuje, instalacja kończy się sukcesem, wersja po restarcie jest aktualna |
| APP-05 | Wyłącz Wi-Fi i włącz ponownie | Klient przechodzi w stan offline i wraca do synchronizacji bez restartu aplikacji |
| APP-06 | Sprawdź wersję z Google Play (wariant `play`) oraz APK `direct` z serwera | W wariancie `play` brak uprawnienia `REQUEST_INSTALL_PACKAGES` i samoaktualizacji APK — „Sprawdź aktualizacje” pokazuje komunikat „Aktualizacje instaluje Google Play.”; w wariancie `direct` samoaktualizacja APK działa |
| APP-07 | W menu web sprawdź „Pobierz aplikację na iOS” oraz „Zainstaluj na iOS (PWA)” | Pierwsze pobiera build symulatora iOS z najnowszego Release; drugie otwiera stronę serwera i pokazuje podpowiedź „W Safari: Udostępnij → Dodaj do ekranu głównego.” |

---

## 9. Urządzenia IoT i OTA

| ID | Scenariusz | Oczekiwany wynik |
|---|---|---|
| DEV-01 | Wywołaj `GET /api/v1/device/state` tokenem urządzenia z przypisaną salą | Odpowiedź zawiera status sali, aktywną sesję i sekcję `firmware` z `has_update` |
| DEV-02 | Wywołaj `GET /api/v1/device/state` bez przypisanej sali | `400 ROOM_NOT_ASSIGNED` |
| DEV-03 | Wyślij heartbeat i status z urządzenia | `last_seen_at` aktualizuje się, zmiana statusu pojawia się na ekranach jako `room.updated` |
| DEV-04 | Sprawdź `/api/v1/cyd-version` i `/api/v1/esp8266-version` | Wersje `1.3.9` i `1.3.11`, zgodne ze stałymi w plikach `.ino` |
| DEV-05 | Pobierz firmware z `/api/v1/cyd-firmware.bin` i `/api/v1/esp8266-firmware.bin?chip=esp8266` | Pliki binarne pobierają się i odpowiadają właściwym układom |
| DEV-06 | Sprawdź alias `/api/v1/esp8266-firmware.bin` bez parametru `chip` | Serwer zwraca binarkę ESP8266 (`esp8266_firmware.bin`), nie CYD |
| DEV-07 | Uruchom OTA na obu urządzeniach | Aktualizacja kończy się i nie wchodzi w pętlę restartów; rozjazd wersji jest wykluczony |
| DEV-08 | Wyślij `X-Firmware-Version` i `X-Chip-Type` w żądaniu stanu | Serwer zapisuje te wartości w rekordzie urządzenia |

---

## 10. Diagnostyka, wersje i wydanie

| ID | Scenariusz | Oczekiwany wynik |
|---|---|---|
| REL-01 | Otwórz dialog diagnostyki z menu ekranu sal | Raport zawiera platformę, wersję `1.3.39+44`, ping `/api/v1/health`, liczbę sal i dane `/api/service-info` |
| REL-02 | Skopiuj raport diagnostyczny | Schowek zawiera poprawny JSON |
| REL-03 | Porównaj wersje we wszystkich miejscach z `AGENTS.md` | `pubspec.yaml`, `app_update_service.dart`, `diagnostics_service.dart`, nagłówek `room_app_bar.dart`, fallback w `server/db/database.py`, `deploy_apk.py` i `app_version.json` są spójne; `python scripts/check_versions.py` zwraca 18/18 OK; numery wersji w `README.md`, `TEST_PLAN.md`, `ROADMAP.md`, `API_REFERENCE.md` i `DEVELOPER_GUIDE.md` są aktualne |
| REL-04 | Sprawdź tag i Release na GitHubie | Dla wersji istnieje annotowany tag `vX.Y.Z` i Release z APK, SPA i firmware |
| REL-05 | Sprawdź zawartość repozytorium | Brak `.cloudflared/`, tokenów, `*.apk`, `*.bin`, `*.db` i `__pycache__/` w Git |
| REL-06 | Zmień wersję w `pubspec.yaml` na wyższą (np. `1.3.40+45`), uruchom aplikację i sprawdź czy dialog aktualizacji pokazuje nową wersję | Aplikacja wykrywa wersję `1.3.40+45` i proponuje aktualizację |
| REL-07 | Uruchom pełny zestaw testów mutujących na `server/rooms_backend.db` i porównaj wyniki z kopią testową | Testy przechodzą na bazie produkcyjnej i testowej z identycznymi wynikami |
| REL-08 | Stwórz annotowany tag `vX.Y.Z` na commicie z nową wersją i wypchnij go (`git push origin --tags`) | Tag `vX.Y.Z` istnieje na GitHubie (dla bieżącej wersji `v1.3.39`) |

### Przydział sal dla oprowadzających (API)

| ID | Scenariusz | Oczekiwany wynik |
|---|---|---|
| GUIDE-01 | `POST /api/v1/guide/assign` dwukrotnie przez tego samego oprowadzającego | Druga odpowiedź ma `created:false` i tę samą salę |
| GUIDE-02 | Dwóch oprowadzających wywołuje `assign` równolegle | Każdy dostaje inną wolną salę |
| GUIDE-03 | Admin wyłącza `guide_assignments_enabled` i oprowadzający wywołuje `/guide/me` | 403 `FEATURE_DISABLED` |
| GUIDE-04 | Gość próbuje zwolnić salę przypisaną oprowadzającemu | 403 `FORBIDDEN` |
| GUIDE-05 | `POST /api/v1/guide/next` | Sala poprzednia wolna, nowa inna niż poprzednia, audyty `guide_released` i `guide_assigned` |
| GUIDE-06 | Admin przełącza tryb logowania na „Zakładki" i wybiera zakładkę Oprowadzający | Wpisane tylko hasło daje konto „Oprowadzający N" i ekran z przydziałem sali |
| GUIDE-07 | Ponowne logowanie tego samego oprowadzającego | Wykorzystane zostaje zapisane `user_id` — ten sam numer, nowy token |
| GUIDE-08 | „Nowy oprowadzający" w ekranie oprowadzającego | Czyści zapisany `user_id`; kolejne logowanie tworzy „Oprowadzający N+1" |
| GUIDE-09 | Zakładka Operator | Wybór sali z listy + wspólne hasło daje token operatora tej sali |
| GUIDE-10 | Tryb klasyczny | Login+hasło i szybkie profile testowe działają jak dawniej |
| GUIDE-11 | Licznik czasu w ekranie oprowadzającego |Wartość rośnie co sekundę bez odświeżania strony |
| GUIDE-12 | Dwie grupy po 20 osób, sala ma `capacity=40` | Obie dostają tę samą salę; trzecia grupa jej nie dostaje |
| GUIDE-13 | Wydarzenie w sali Aula 111 w aktywnym oknie czasu | Przydział wszystkich oprowadzających wskazuje Aulę 111; przy braku miejsca 409 `EVENT_ROOM_FULL` |
| GUIDE-14 | Ręczne zajęcie sali przez operatora/ESP | Oprowadzający nie dostaje tej sali |
| GUIDE-15 | Włączenie „Jedna sala" | Treść główna pokazuje panel sali ze statusem, przyciskami i limitem czasu |
| GUIDE-16 | Próba zmiany zablokowanej sali przez operatora/gościa | 403 lub komunikat o blokadzie; admin może zmienić |
| GUIDE-17 | Otwórz mapę z salą w przerwie i salą zablokowaną | Przerwa niebieska, zablokowana pomarańczowa, legenda pokazuje oba kolory |
| DISP-01 | Admin wybiera urządzenie po kodzie i wpisuje wiadomość | Ekran TV/kiosk pokazuje wiadomość; endpoint publiczny zwraca `mode: message` |
| DISP-02 | Admin wybiera „Pokaż kod" | Ekran pokazuje 6-znakowy kod; audyt `display_taken` |
| DISP-03 | Admin zwalnia ekran lub mija czas trwania | Ekran wraca do widoku normalnego bez odświeżania strony |
| DISP-04 | Użytkownik nie-admin wywołuje endpoint przejęcia | 401/403, ekran bez zmian |

---

## 11. Identyfikacja urządzeń po krótkim kodzie

Kod to 6 znaków (cyfry `2-9` i litery `A-Z` bez `I`/`O`), stabilny do momentu rotacji. Nie wymaga kamery ani dodatkowych zależności. Testy mutujące wykonuj wyłącznie na kopii bazy.

| ID | Scenariusz | Oczekiwany wynik |
|---|---|---|
| QR-01 | Otwórz widok TV na ekranie z ustawionym kodem urządzenia | Kod widoczny stale w nagłówku, np. `KOD: K7M3Q2` |
| QR-02 | Uruchom aplikację na czystej instalacji i naciśnij przycisk kodu w widoku głównym | Kod został automatycznie nadany przez serwer (`POST /public/devices/claim`); dialog tylko go pokazuje, bez pola ręcznego wpisu |
| QR-03 | Zaloguj się jako admin i otwórz terminal administratora z nagłówka oraz z menu | Terminal otwiera się w obu miejscach; ręczne ustawianie kodu nie jest dostępne |
| QR-04 | W panelu sterowników ESP sprawdź listę urządzeń | Każde urządzenie ma etykietę `KOD: xxxxxx`; kiosk jest oznaczony jako `TV / KIOSK`, nie jako ESP8266 w trybie parowania |
| QR-05 | W menu admina wybierz „Terminal administratora (po kodzie urządzenia)" lub ikonę w nagłówku, wpisz kod i wyszukaj | Dashboard pokazuje nazwę, typ, salę, operatora i kod urządzenia |
| QR-06 | Wpisz nieprawidłowy kod (za krótki, z literą `I`/`O` lub nieistniejący) | Komunikat o błędzie; brak danych urządzenia |
| QR-07 | Jako operator spróbuj wywołać `resolve`; jako gość — bez tokenu | Operator dostaje `403 FORBIDDEN`, gość `401 UNAUTHENTICATED`; ikona terminala jest ukryta |
| QR-08 | W zakładce Status zmień salę na wolną/zajętą/przerwę i przełącz aktywność urządzenia | Zmiany widoczne w API i na planie; wpisy `session_started`/`session_ended` pojawiają się w audycie urządzenia |
| QR-09 | W zakładce Limity ustaw limit i zapisz | Limit zapisany; wpis `room_default_limit_changed` widoczny w audycie urządzenia |
| QR-10 | W zakładce Blokady zmień `lock_status`, `lock_info`, `lock_layout` | Blokady zapisane; wpis `room_locks_changed` widoczny w audycie urządzenia; admin nadal ma dostęp do sali |
| QR-11 | W zakładce Przypisanie zmień salę i typ urządzenia (`controller`/`kiosk`/`display`) | Przypisanie i typ zapisane, dashboard odświeżony |
| QR-12 | W zakładce Token i operator wygeneruj nowy token i nowy kod | Wartości pokazane jednorazowo; stare przestają działać; audyt zawiera rotacje |
| QR-13 | W zakładce Audyt sprawdź historię urządzenia | Wpisy `device_registered`, `device_resolved`, `device_updated`, rotacje — bez surowych tokenów i kodów |
| QR-14 | Uruchom `python -m py_compile server/sync_server.py server/core/*.py server/db/*.py server/routes/*.py server/tests/*.py build_and_deploy.py`, `python -m unittest discover -s server/tests -p "test_*.py"` na tymczasowej bazie przez `DB_PATH` oraz `python scripts/check_versions.py` i `python scripts/check_file_lengths.py` | Brak błędów składni, 169 testów kontraktowych na zielono; testy nie modyfikują `server/rooms_backend.db` |
| QR-15 | Wywołaj `POST /api/v1/public/devices/claim` dwukrotnie z tym samym `client_id`, a potem rotuj kod w terminalu i odczytaj `GET /public/devices/{client_id}/code` | Ponowny claim zwraca ten sam kod; po rotacji endpoint zwraca nowy kod, a TV odświeża go w ciągu 30 s |

---

## 12. Struktura serwera, skrypty weryfikacyjne i CI

| ID | Scenariusz | Oczekiwany wynik |
|---|---|---|
| SRV-01 | Uruchom `python -m py_compile` dla `server/core/*.py`, `server/db/*.py`, `server/routes/*.py`, `server/tests/*.py` i `build_and_deploy.py` | Brak błędów składni; serwer nadal eksportuje `app`, `get_db_direct`, `init_db` z `server/sync_server.py` |
| SRV-02 | Uruchom `python scripts/check_versions.py` | Wszystkie wersje spójne (pubspec.yaml, app_version.json, database.py, app_update_service.dart, diagnostics_service.dart, room_app_bar.dart, deploy_apk.py, firmware .ino i endpointy serwera) |
| SRV-03 | Uruchom `python scripts/check_file_lengths.py` | Brak błędów — nowe pliki ≤ 500 linii, pliki z BASELINE nie rosną ponad dopuszczony przyrost |
| SRV-04 | Uruchom `bash scripts/test_deploy_harness.sh` (na atrapach) | Pełne wdrożenie, pominięcie po markerze, brak APK, zły sha256 z rollbackiem - wszystkie ścieżki przechodzą |
| SRV-05 | Uruchom `server/e2e_smoke.py` na tymczasowej bazie | Dokładnie te same testy co CI (`unittest discover`) kończą się sukcesem |
| SRV-06 | Otwórz `/docs` i `/api/v1/openapi.json` | Swagger zawiera grupy Public, Auth, Rooms, Limits, Admin, Devices, System, Firmware |
| SRV-07 | Sprawdź wyniki CI z `.github/workflows/ci.yml`: `ruff check .`, `python -m compileall -q server build_and_deploy.py`, `bash -n server/deploy_from_github.sh`, `flutter analyze`, `flutter test` | Wszystkie kroki zielone; workflow CI na `main` nie jest czerwony |

## 13. Użytkownicy, hasła, tokeny i bezpieczeństwo

| ID | Scenariusz | Oczekiwany wynik |
|---|---|---|
| SEC-01 | Zaloguj się i sprawdź format hasła w bazie | Hasła w formacie `pbkdf2_sha256$600000$...` (OWASP); starsze hashe (100k iteracji) działają i migrują przy logowaniu |
| SEC-02 | Zresetuj hasło użytkownika | Nowe hasło ≥8 znaków działa, stare tokeny przestają być ważne, rotacja unieważnia stare hasło w kontach utworzonego na jego podstawie |
| SEC-03 | Sprawdź tokeny sesji | Tokeny przechowywane jako SHA-256; logout i refresh działają na hashu; wygasłe tokeny sesji usuwane przy starcie serwera |
| SEC-04 | Wykonaj 11 nieudanych logowań z jednego IP | Po 10. próbie `429 RATE_LIMITED` z `retry_after_seconds`; udane logowanie zeruje licznik; limiter działa też dla logowania w zakładkach i parowania urządzeń |
| SEC-05 | Sprawdź nagłówki bezpieczeństwa (`curl -I`) | `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, `Permissions-Policy`; po HTTPS także `Strict-Transport-Security` |
| SEC-06 | Sprawdź ochronę ścieżek SPA | `GET /../etc/passwd` odrzucona; nieznane `/api/*` zwraca JSON 404, nie HTML; path traversal blokowany przez `realpath`/`commonpath` |
| SEC-07 | Sprawdź uprawnienia sal (`ensure_room_control`) | Operator widzi wszystkie sale, ale zmiany tylko we własnej; guide bez zmiany limitów i bez ingerencji w salę innego oprowadzającego; urządzenie tylko własna sala (brak IDOR) |
| SEC-08 | Sprawdź blokady sal (lock_status, lock_info, lock_layout) | `lock_layout` to flaga informacyjna — edycja układu tylko dla administratora; admin zawsze ma dostęp mimo blokad |

## 14. Backup, restore, metryki i konfiguracja bazy

| ID | Scenariusz | Oczekiwany wynik |
|---|---|---|
| BKP-01 | Uruchom `server/backup_db.py --keep 3` na kopii bazy (przez `DB_PATH`) | Kopia przez `sqlite3.backup` zapisana w `<katalog bazy>/backups/<nazwa>.<timestamp>.bak`, `integrity_check: ok`, retencja kopii działa, pliki `*.db-wal/-shm` w `.gitignore` |
| BKP-02 | Sprawdź `server/restore_backup.py --list` i `--restore` z `DB_PATH` ustawionym na bazę testową | `--list` wykrywa kopie z katalogu `<katalog bazy>/backups` (`<nazwa bazy>.*.bak`, respektuje `DB_PATH`/`BACKUP_DIR`); `--restore` odtwarza bazę z pełnej ścieżki lub nazwy pliku, tworzy kopię `.before-restore-*`, `integrity_check: ok`, brak uszkodzeń referencyjnych |
| BKP-03 | Sprawdź konfigurację bazy | Tryb WAL, `busy_timeout=5000`, `synchronous=NORMAL`; mniej blokad przy równoległych zapisach |
| MET-01 | Otwórz `GET /api/service-info` | Rzeczywiste `traffic_metrics`: żądania 2xx–5xx, średni/maksymalny czas odpowiedzi, pobrania APK/firmware, aktywne WebSockety; pełna ścieżka bazy ukryta |
| MET-02 | Sprawdź limity WebSocket | Limit 200 połączeń; nadmiarowe zamykane kodem 1013; równoległy broadcast z czyszczeniem zerwanych połączeń |

## 15. Wyniki

| ID | Data | Środowisko | Wynik | Uwagi |
|---|---|---|---|---|
|  |  |  |  |  |
