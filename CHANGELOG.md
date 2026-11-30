# Historia zmian

Wpisy w sekcji bieżącej wersji opisują zmiany wprowadzone bez podnoszenia numeru wersji. Dopisuj nowe pozycje, nigdy nie usuwaj ani nie nadpisuj istniejących. Przed commitem i przed wydaniem sprawdź `git log <ostatni tag>..HEAD` i uzupełnij brakujące wpisy — także zmiany innych kontrybutorów. Notatki Release powstają z tej sekcji.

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
- UI: ekran oprowadzającego z przydziałem sali, przyciskami „Następna sala"/„Zakończ" i „Nowy oprowadzający".
- Logowanie w zakładkach włączane przez admina: oprowadzający (tylko hasło, numer przypisywany raz na urządzenie), operator (lista sal + wspólne hasło), admin (login + hasło). Tryb klasyczny z szybkimi profilami testowymi zachowany.
- Ustawienia logowania (tryb i hasła wspólne) w panelu administracyjnym; hasła zapisywane jako hashe i nie zwracane w API.
- Licznik czasu na ekranie oprowadzającego odświeża się co sekundę z czasu serwera i dodatkowo co 10 s przywraca stan z API oraz po odblokowaniu ekranu.
- Pole liczby osób w grupie (bez oprowadzającego) przy przydziale; kilka grup może współdzielić salę w ramach `capacity`, sesje ręczne/ESP pozostają wyłączne.
- Wydarzenia w salach z harmonogramem (sala, godzina, czas trwania) — w oknie wydarzenia przydział kieruje wszystkich oprowadzających do tej sali, z zachowaniem limitu osób. Panel wydarzeń w menu administratora.
- „Jedna sala" wyświetla na całym ekranie panel w stylu operatora (status, przerwa, limit czasu) zamiast filtrować mapę.
- Jednorazowa blokada (`lock_status`, `lock_info`, `lock_layout`) sal 1–7, Portierni, Kafeterii, 24–32, 18–20, 123–125, 109 i 107 — zmiany może wykonać tylko administrator.
