# Instrukcja Uruchomienia i Rozwoju Projektu (Developer Guide)

Niniejszy przewodnik opisuje krok po kroku, jak uruchomić, skompilować i rozwijać system **Dostępność Sal** na nowym urządzeniu (Windows, macOS lub Linux). Aktualny kontrakt API to `v0.1` z prefiksem `/api/v1`; szczegóły znajdują się w [`API_REFERENCE.md`](API_REFERENCE.md).

---

## 1. Wymagania wstępne

1. **Python 3.10+** w `PATH`.
   - Sprawdzenie: `python --version`.
2. **Zależności backendu** z [`requirements.txt`](requirements.txt): FastAPI, uvicorn, pydantic oraz httpx dla testów kontraktu.
   - Instalacja: `python -m pip install -r requirements.txt`.
   - (Opcjonalnie) `python -m pip install -r requirements.txt`.
3. **Flutter SDK** 3.24 lub nowszy, tylko do przebudowy aplikacji.
   - Sprawdzenie: `flutter doctor`.
4. **Android Studio / Android SDK**, JDK 17+ i Android SDK Command-line Tools — tylko przy kompilacji `.apk`.
6. **Arduino IDE 2.x lub `arduino-cli`** — tylko przy kompilacji firmware ESP8266 i ESP32 CYD.

Backend nie wymaga instalacji systemu bazodanowego. SQLite jest w bibliotece standardowej Pythona, a bazę `server/rooms_backend.db` serwer tworzy i migruje przy pierwszym starcie.

---

## 2. Pierwsze uruchomienie krok po kroku

### Krok 1: Zależności Pythona

W głównym katalogu projektu:

```bash
python -m pip install -r requirements.txt
```

Bez tego kroku `python server/sync_server.py` zakończy się błędem `ModuleNotFoundError: No module named 'fastapi'`.

### Krok 2: Zależności Fluttera

```bash
flutter pub get
```

### Krok 3: Uruchomienie backendu

W nowym oknie terminala:

```bash
python server/sync_server.py
```

Serwer:

- inicjalizuje i migruje bazę `server/rooms_backend.db`, w tym sale Politechniki Rzeszowskiej,
- uruchamia REST API i WebSocket na porcie **8081** (domyślnie, nadpisanie przez zmienną `PORT`),
- uruchamia responder UDP na porcie **8082** dla auto-discovery w sieci LAN,
- udostępnia dokumentację Swagger pod `http://localhost:8081/docs` i schemat OpenAPI pod `/api/v1/openapi.json`,
- serwuje zbudowaną aplikację web z `build/web/` pod adresem głównym. Jeśli katalog nie istnieje, zwraca komunikat informacyjny zamiast strony.

> [!TIP]
> Na Windowsie `server_control.ps1 {start|stop|restart|status}` uruchamia i zarządza lokalnym backendem. Tunel Cloudflare konfiguruje się poza repozytorium.

### Krok 4: Uruchomienie aplikacji Flutter w trybie deweloperskim

Przeglądarka:

```bash
flutter run -d chrome
```

Podłączony telefon Android:

```bash
flutter run -d <id-urządzenia>
```

Aplikacja domyślnie łączy się z `https://sale.pwojtaszek.5g.in` (na Webie z origin strony), a w sieci LAN potrafi wykryć serwer przez UDP.

---

## 3. Kontrakt API i dane

Główne grupy endpointów (`/api/v1`):

- `public/rooms` — publiczny odczyt sal dla gości,
- `auth/*` — logowanie, wylogowanie, odświeżanie tokenu, dane użytkownika,
- `rooms/*` — status sali, osoba zajmująca, historia sesji i alertów, limity,
- `admin/*` — sala, układ planu, użytkownicy, urządzenia, ustawienia systemu,
- `device/*` — stan sali dla kontrolera, heartbeat, raport, limit alertu,
- `ws` — aktualizacje `room.updated` i tyknięcia zegara,
- `health`, `app-version`, `cyd-version`, `esp8266-version`, `firmware/*` — informacje systemowe i OTA.

Tabele bazy: `system_settings`, `rooms`, `users`, `devices`, `occupancy_sessions`, `alerts`, `audit_logs`. Status sali to `free` lub `occupied`; przerwa to `occupied` z `is_break=1` i bez aktywnej sesji. Role: `admin`, `operator` i gość. Blokady `lock_status`, `lock_info` i `lock_layout` są sprawdzane przy zapisie po stronie serwera.

Pełna lista endpointów, ciała żądań i odpowiedzi: [`API_REFERENCE.md`](API_REFERENCE.md).

---

## 4. Kompilacja wersji produkcyjnych

### 4.1. Aplikacja Web

```bash
flutter build web --release
```

Pliki trafiają do `build/web/` i są serwowane przez backend pod adresem głównym. Nie usuwaj tego katalogu we wdrożeniu.

### 4.2. Aplikacja Android

```bash
flutter build apk --release
```

Gotowy plik: `build/app/outputs/flutter-apk/app-release.apk`. Skrypt `build_and_deploy.py --apk-only` kopiuje go do `server/`, `build/web/` i katalogu głównego jako `DostepnoscSal.apk` oraz wersjonowaną kopię.

### 4.3. Podniesienie wersji

Przed publikacją zwiększ numer w:

- `pubspec.yaml` (`version: 1.3.35+40`),
- `lib/services/app_update_service.dart` (wersja lokalna Web),
- `lib/services/diagnostics_service.dart`,
- `lib/screens/room_main_screen.dart` (nagłówek),
- `server/db/database.py` (awaryjne metadane `/api/app-version`),
- `server/deploy_apk.py` (wartości domyślne wdrożenia).

Następnie uruchom `python build_and_deploy.py`, który wygeneruje `server/app_version.json` z nowym numerem i rozmiarem APK. Plik zapisywany jest w UTF-8 bez BOM; modyfikuj go z Pythona lub przez ten skrypt. Po wdrożeniu utwórz annotowany tag `vX.Y.Z`, wypchnij go i opublikuj Release z APK, SPA i firmware zgodnie z [`AGENTS.md`](AGENTS.md).

---

## 5. Domena publiczna

Repozytorium nie zawiera żadnej konfiguracji tunelu ani tokenów. Domenę `sale.pwojtaszek.5g.in` obsługuje tunel Cloudflare na prywatnym serwerze (port 8081). W przypadku pracy lokalnej wystarczy `python server/sync_server.py` i `http://localhost:8081`.

---

## 6. Mikrokontrolery

### 6.1. ESP8266 Wemos D1 mini

Kod: [`esp8266_d1mini/esp8266_d1mini.ino`](esp8266_d1mini/esp8266_d1mini.ino).

Połączenia:

- dioda zielona (sala wolna): anoda przez rezystor 220 Ω do pinu **D1** (GPIO 5), katoda do GND,
- dioda czerwona (sala zajęta): anoda przez rezystor 220 Ω do pinu **D2** (GPIO 4), katoda do GND.

W kodzie ustaw `ssid`, `password` oraz `targetRoomNumber`, w Arduino IDE wybierz płytkę **LOLIN(WEMOS) D1 R2 & mini** i port urządzenia.

### 6.2. ESP32 CYD

Kod: [`esp32_cyd/esp32_cyd.ino`](esp32_cyd/esp32_cyd.ino), konfiguracja wyświetlacza w `User_Setup.h`, szczegóły w [`esp32_cyd/README_CYD.md`](esp32_cyd/README_CYD.md). Urządzenie czyta stan sali z `/api/v1/device/state`, wysyła heartbeat i wykonuje OTA, gdy wersja serwera różni się od `CYD_FIRMWARE_VERSION`.

Wersje firmware: CYD **1.3.9**, ESP8266 **1.3.11**. Po zmianie firmware zbuduj binarkę `arduino-cli` i podmień plik w `server/`. Rozjazd wersji między urządzeniem a endpointami powoduje pętlę OTA.

---

## 7. Ważne zasady architektoniczne

1. **Polskie znaki w wyszukiwarce sal.** `toUpperCase()` w starszych silnikach JS nie zawsze radzi sobie z diakrytykami. `lib/widgets/interactive_floor_map.dart` zawiera dopasowania bez znaków (`GARAZ` / `GARAŻ`).
2. **Web kontra mobilne.** Nie importuj `dart:io` w plikach współdzielonych z Webem. Używaj conditional exports, np. `network_discovery_io.dart` i `network_discovery_web.dart`.
3. **Skala planu.** Geometria sal jest relatywna do płótna `360.0 x 520.0` px i skaluje się automatycznie. Zmieniając rzuty, zachowaj te proporcje.
4. **Ścieżki.** Używaj `%~dp0`, `$PSScriptRoot`, `os.path.dirname(__file__)` oraz `ANDROID_HOME`/`LOCALAPPDATA`. Zakaz sztywnych `C:\...` i plików poza folderem projektu.
5. **Baza testowa.** `DB_PATH` w `server/db/database.py` domyślnie wskazuje `server/rooms_backend.db`, ale jest nadpisywalne zmienną środowiskową. Testy mutujące uruchamia się na tymczasowej bazie, nigdy na produkcyjnej.
6. **Brak modułów pobocznych.** Widok sal jest jedynym ekranem aplikacji; nieużywane moduły pogodowe, kontaktowe i gra w węża zostały usunięte razem z niepotrzebnymi zależnościami i uprawnieniami.
7. **Kod identyfikacyjny urządzenia.** Każdy wpis w `devices` ma 6-znakowy kod (`pair_code_hint`, hash w `pair_code_hash`) i typ (`controller`/`kiosk`/`display`). Kod jest wyświetlany w trybie TV i w panelu sterowników; administrator ustawia kod tego urządzenia przyciskiem w nagłówku i wpisuje kody w dashboardzie (`POST /api/v1/admin/devices/resolve`). Kod nie jest tokenem uwierzytelniającym — zarządzanie zawsze wymaga roli `admin`. Konfigurowalna zmienna `DB_PATH` pozwala uruchamiać testy API na tymczasowej bazie.

---

## 8. Weryfikacja przed wydaniem

```bash
python -m pip install -r requirements.txt ruff==0.17.7
ruff check .
python -m compileall -q server build_and_deploy.py
python scripts/check_versions.py
python -m unittest discover -s server/tests -p "test_*.py"
python server/e2e_smoke.py          # to samo co CI, na tymczasowej bazie
flutter analyze
flutter test
bash -n server/deploy_from_github.sh
```

Testy kontraktu API wymagają zależności z `requirements.txt` i używają `DB_PATH`; `e2e_smoke.py` sam tworzy tymczasową bazę. Testy akceptacyjne wykonuje się manualnie według [`TEST_PLAN.md`](TEST_PLAN.md).

Przed wydaniem warto dodatkowo:

```bash
python server/backup_db.py --keep 7   # kopia bazy z integrity_check
git status                            # brak niezacommitowanych plików
git log --oneline $(git describe --tags --abbrev=0)..HEAD   # wpisy do CHANGELOG
```

CI (`.github/workflows/ci.yml`) uruchamia `ruff`, kompilację, `scripts/check_versions.py`, `scripts/check_file_lengths.py`, testy backendu, `bash -n` i testy autodeployu (`scripts/test_deploy_harness.sh`) oraz `flutter analyze`/`flutter test`; czerwony run blokuje wydanie.
