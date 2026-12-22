# Dostępność Sal

[![Flutter](https://img.shields.io/badge/Flutter-3.47%2B-02569B?logo=flutter&logoColor=white)](https://flutter.dev)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115%2B-009485?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![SQLite](https://img.shields.io/badge/SQLite-3-003B57?logo=sqlite&logoColor=white)](https://sqlite.org)
[![Wersja](https://img.shields.io/badge/Wersja-1.3.39%20%2B44-brightgreen)](#wersjonowanie-i-powrót)

System monitorowania i zarządzania dostępnością sal wykładowych, laboratoriów oraz stref specjalnych budynku Politechniki Rzeszowskiej. Łączy plan piętra w przeglądarce i aplikacji mobilnej, backend HTTP/WebSocket, bazę SQLite oraz kontrolery ESP32 CYD i ESP8266 przy salach.

**Publiczny adres:** [https://sale.pwojtaszek.5g.in](https://sale.pwojtaszek.5g.in)

## Funkcjonalności
 
- **Plan budynku z rzeczywistych rzutów SVG** — parter i piętro, autoskalowanie, zoom, przypisanie sal do konkretnych pomieszczeń i swobodne przesuwanie układu w trybie edycji.
- **Statusy sal** — `free` (wolna), `occupied` (zajęta) oraz przerwa (`occupied` z `is_break=1`), która nie tworzy sesji, timera ani alertu. Zajęcie sali uruchamia sesję z limitem czasu i alertem po jego przekroczeniu.
- **Aktualizacje na żywo** — WebSocket `/api/v1/ws` rozsyła zdarzenie `room.updated` po każdej zmianie, z fallbackiem pollingowym i ze zegarem serwera dla ukrytych kart przeglądarki.
- **Uprawnienia** — logowanie tokenem, role administratora (pełny dostęp), operatora (tylko status i limit czasu przypisanej sali) i gościa (podgląd). Zmiany są zapisywane w logu audytowym.
- **Blokady opcji sali** — niezależne flagi `lock_status`, `lock_info` i `lock_layout`. Administrator zawsze ma dostęp.
- **Zarządzanie z poziomu API** — CRUD sal, pozycje i kolejność na planie, konta użytkowników, reset haseł, rejestracja i konfiguracja urządzeń. Dokumentacja Swagger pod `/docs`.
- **Tryb TV / kiosk** — pełnoekranowy widok obu kondygnacji ze zegarem i statystykami.
- **Węzły IoT** — ESP32 CYD z ekranem dotykowym (firmware `1.3.9`) i ESP8266 Wemos D1 mini (`1.3.11`), automatyczne OTA z serwera.
- **Identyfikacja urządzeń krótkim kodem** — każde urządzenie (TV/kiosk i sterowniki) otrzymuje 6-znakowy kod automatycznie od serwera przy pierwszym połączeniu; kod jest wyświetlany stale w trybie TV i w panelu sterowników. Administrator wpisuje go w terminalu administratora i zarządza urządzeniem (status, limity, blokady, przypisanie, token, operator, audyt). Bez kamery i nowych zależności.
- **Aktualizacje aplikacji Android** — sprawdzanie wersji, pobieranie APK i instalacja z poziomu aplikacji na podstawie `server/app_version.json`.

## Architektura

| Warstwa | Technologia | Lokalizacja |
|---|---|---|
| Aplikacja | Flutter / Dart (Android, Web) | `lib/` |
| Backend | Python 3.10+ (CI: 3.13), FastAPI, uvicorn, WebSocket | `server/sync_server.py` (punkt wejścia), `server/core/`, `server/db/`, `server/routes/` |
| Baza danych | SQLite | `server/rooms_backend.db` |
| Web SPA | zbudowana aplikacja Flutter | `build/web/` |
| IoT | ESP32 CYD, ESP8266 (Arduino C++) | `esp32_cyd/`, `esp8266_d1mini/` |
| Produkcja | prywatny serwer z tunelem Cloudflare, autodeploy po nowym Release | poza repozytorium |
| Wdrożenie | Python + Flutter + arduino-cli | `build_and_deploy.py` |
| Zależności Pythona | FastAPI, uvicorn, pydantic, httpx | `requirements.txt` |

Serwer nasłuchuje na porcie **8081** (HTTP, WebSocket i Swagger) oraz **8082** (UDP discovery w sieci lokalnej).

Struktura backendu:

- `server/sync_server.py` — punkt wejścia: aplikacja FastAPI, middleware, startup, dołączenie routerów i UDP beacon.
- `server/core/` — zależności autoryzacji, realtime/WebSocket, schematy Pydantic, narzędzia i helpery urządzeń.
- `server/db/` — konfiguracja bazy, schemat, dane startowe, migracje i inicjalizacja.
- `server/routes/` — endpointy REST/WebSocket podzielone tematycznie.
- `server/tests/` — testy kontraktowe na tymczasowej bazie (`DB_PATH`).

## Szybki start

### Wymagania

- Python 3.10+ w `PATH` (Windows do prac deweloperskich, Linux jako produkcja).
- Zależności backendu z `requirements.txt`: `python -m pip install -r requirements.txt`.
- Flutter SDK 3.47.5 (wersja przyjęta w CI) — tylko do przebudowy aplikacji.
- `arduino-cli` i odpowiednie rdzenie — tylko do kompilacji firmware.

### Uruchomienie

Po sklonowaniu repozytorium zainstaluj zależności Pythona (`python -m pip install -r requirements.txt`) i uruchom backend poleceniem `python server/sync_server.py` (lub `server_control.ps1 -Action start` na Windowsie). Tunel i domena są obsługiwane poza repozytorium.

Ręczne uruchomienie backendu bez skryptów:

```bash
python -m pip install -r requirements.txt
python server/sync_server.py
```

Dostępne adresy:

- lokalnie: `http://localhost:8081` oraz dokumentacja `http://localhost:8081/docs`
- w sieci LAN: `http://<adres-ip>:8081`
- publicznie: `https://sale.pwojtaszek.5g.in`

## Konfiguracja i bezpieczeństwo

- Domena `sale.pwojtaszek.5g.in` jest obsługiwana przez tunel Cloudflare; konfiguracja tunelu nie jest częścią repozytorium.
- Zmienne środowiskowe backendu: `PORT` (domyślnie `8081`), `SERVER_SECRET_KEY` (domyślnie losowy klucz przy każdym starcie), `CORS_ORIGINS` (lista originów po przecinku; domyślnie domena produkcyjna i `localhost:8081`) oraz `DB_PATH` (domyślnie `server/rooms_backend.db`).
- Konfiguracja serwera jest względna względem katalogu projektu; skrypty używają `%~dp0`, `$PSScriptRoot` i `__file__`.
- Pliki `*.apk`, `*.bin`, `*.db` oraz konfiguracja tunelu są wykluczone z Git — nie trafiają do repozytorium.
- Hasła kont demo (`admin`, operatorzy) i tokeny urządzeń przed wdrożeniem produkcyjnym należy zmienić.

## Kompilacja i wdrożenie

```bash
python -m pip install -r requirements.txt ruff==0.17.7
ruff check .
python -m compileall -q server build_and_deploy.py
python scripts/check_versions.py
python -m unittest discover -s server/tests -p "test_*.py"
flutter analyze
flutter test
python build_and_deploy.py
```

Skrypt `build_and_deploy.py` buduje Web i APK, kopiuje pliki do katalogów serwera oraz aktualizuje `server/app_version.json`. Po wdrożeniu zrestartuj serwer.

### Podpisywanie i Google Play

Release jest podpisywany kluczem z `android/key.properties` i keystore trzymanym poza repozytorium. Bez `key.properties` build używa klucza debug. Keystore trzeba zbackupować — jego utrata blokuje przyszłe aktualizacje. Do Google Play buduj AAB: `flutter build appbundle --release --flavor play`; APK do serwera: `flutter build apk --release --flavor direct`.

Firmware:

```bash
arduino-cli compile --export-binaries --fqbn "esp32:esp32:esp32:PartitionScheme=min_spiffs" esp32_cyd/esp32_cyd.ino
arduino-cli compile --export-binaries --fqbn "esp8266:esp8266:d1_mini" esp8266_d1mini/esp8266_d1mini.ino
```

Wersje firmware muszą być spójne w kodzie urządzenia i w endpointach serwera — rozjazd powoduje ciągłe restarty OTA.

### Kopia zapasowa bazy

```bash
python server/backup_db.py --keep 7
```

Skrypt tworzy spójną kopię przez `sqlite3.backup`, sprawdza `PRAGMA integrity_check` i usuwa najstarsze kopie. Autodeploy wykonuje kopię przed restartem usługi.

### Aplikacja macOS (bez płatnego podpisu)

Build wymaga komputera z macOS i Xcode (nie da się go wykonać na Linuksie):

```bash
flutter pub get
flutter build macos --release
# opcjonalnie podpis ad-hoc (nie usuwa ostrzeżenia Gatekeeper):
codesign --force --deep --sign - build/macos/Build/Products/Release/*.app
ditto -c -k --keepParent build/macos/Build/Products/Release/*.app DostepnoscSal-macOS.zip
```

Aplikacja jest niepodpisana certyfikatem Apple, więc przy pierwszym uruchomieniu Gatekeeper pokaże ostrzeżenie — użytkownik wybiera „Otwórz mimo to” (macOS 15: Ustawienia → Prywatność i bezpieczeństwo → „Otwórz mimo to”) albo wykonuje `xattr -d com.apple.quarantine DostepnoscSal.app`. Pliki `PrivacyInfo.xcprivacy` (`ios/Runner/`, `macos/Runner/`) są podpięte do targetu `Runner` w `project.pbxproj`.

### Gotowe buildy macOS i iOS (symulator) z GitHuba

Przy każdym opublikowanym Release workflow `Apple builds` dołącza do niego:

- `DostepnoscSal_macOS_vX.Y.Z.zip` — aplikacja na macOS (podpis ad-hoc, bez konta Apple Developer),
- `DostepnoscSal_iOS_Simulator_vX.Y.Z.zip` — aplikacja dla symulatora iOS w Xcode.

Build można też uruchomić ręcznie: zakładka **Actions → Apple builds → Run workflow**; pliki pojawią się w sekcji *Artifacts* przebiegu.

Uruchomienie na macOS: rozpakuj ZIP, przy pierwszym otwarciu macOS zablokuje aplikację od niezidentyfikowanego dewelopera — otwórz **Ustawienia systemowe → Prywatność i ochrona → Otwórz mimo to** albo wykonaj:

```bash
xattr -dr com.apple.quarantine DostepnoscSal.app
```

Symulator iOS: rozpakuj ZIP, uruchom symulator (`open -a Simulator`) i zainstaluj aplikację:

```bash
xcrun simctl install booted Runner.app
```

Z kodu źródłowego w Xcode: `flutter pub get`, potem otwórz `macos/Runner.xcworkspace` lub `ios/Runner.xcworkspace` i uruchom schemat `Runner` (na fizycznym iPhonie wybierz własny Team w *Signing & Capabilities*).

### Własny iPhone (darmowe Apple ID)

```bash
cp ios/Flutter/Local.xcconfig.example ios/Flutter/Local.xcconfig   # wpisz DEVELOPMENT_TEAM
flutter run -d <id iPhone'a>
```

`Local.xcconfig` jest ignorowany przez git, więc podpis nie trafia do repozytorium. Gdy Xcode zgłosi zajęty bundle ID `pl.prz.dostepnoscsal`, zmień go lokalnie w Signing & Capabilities i nie commituj tej zmiany. Na telefonie włącz Tryb dewelopera, a po pierwszym starcie zaufaj kontu w Ustawienia → Ogólne → VPN i zarządzanie urządzeniem. Aplikacja z darmowym kontem wygasa po 7 dniach.

### iOS i PWA

Publiczne udostępnianie niepodpisanego IPA z własnej strony nie jest możliwe bez płatnego konta Apple. Darmową ścieżką jest PWA: w Safari na iPhonie wybierz „Udostępnij” → „Dodaj do ekranu głównego”. Manifest i meta iOS są kompletne (ikona 180×180, `standalone`, kolory), a service worker jest celowo wyrejestrowany — aplikacja zawsze pobiera świeży bundle, kosztem braku trybu offline.

## Wersjonowanie i powrót

Każda wydana wersja ma annotowany tag `vX.Y.Z` oraz GitHub Release z APK, paczką SPA (`web_vX.Y.Z.zip`) i binarkami firmware. Aby wrócić do poprzedniej wersji:

```bash
git tag -l
git checkout v1.3.39
```

Bieżąca wersja: **1.3.39 (build 44)**, firmware CYD **1.3.9**, ESP8266 **1.3.11**.

## Dokumentacja

| Plik | Zawartość |
|---|---|
| [`DEVELOPER_GUIDE.md`](DEVELOPER_GUIDE.md) | Uruchomienie, zależności, kompilacja i konfiguracja środowiska |
| [`API_REFERENCE.md`](API_REFERENCE.md) | Aktualne endpointy REST, WebSocket i protokół UDP |
| [`TEST_PLAN.md`](TEST_PLAN.md) | Scenariusze do weryfikacji manualnej przed wydaniem |
| [`ROADMAP.md`](ROADMAP.md) | Stan obecny i plan rozwoju |
| [`AGENTS.md`](AGENTS.md) | Zasady pracy w repozytorium |
| [`requirements.txt`](requirements.txt) | Zależności backendu i testów kontraktu |

## Produkcja i automatyczna aktualizacja

Kod źródłowy jest wyłącznie na GitHub (`main`). Stały serwer działa na prywatnym serwerze z tunelem Cloudflare i obsługuje `https://sale.pwojtaszek.5g.in`. Repozytorium nie zawiera tokenów ani konfiguracji tunelu.

Po opublikowaniu nowego tagu `vX.Y.Z` i Release z APK, SPA i firmware'ami, serwer sam pobiera nową wersję z GitHub i restartuje backend. Baza danych, firmware'y i APK zostają lokalnie na serwerze. Aby sprawdzić wdrożoną wersję:

```bash
curl https://sale.pwojtaszek.5g.in/api/v1/app-version
```

Lokalny `server_control.ps1` służy tylko do uruchamiania backendu podczas rozwoju na Windowsie — nie zarządza tunelem ani produkcją.
