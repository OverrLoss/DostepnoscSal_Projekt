#!/usr/bin/env python3
"""Sprawdza spójność wersji aplikacji i firmware w repozytorium.

Źródła wersji aplikacji: pubspec.yaml, server/app_version.json, fallbacki w kodzie
Pythona i Darta oraz nagłówek ekranu głównego. Firmware: stałe w .ino i literały
w endpointach serwera. Kod wyjścia 1 oznacza rozjazd wersji.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def read(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


def search(pattern: str, relative: str, group: int = 1) -> str | None:
    match = re.search(pattern, read(relative), re.MULTILINE | re.DOTALL)
    return match.group(group) if match else None


def main() -> int:
    errors: list[str] = []

    name = search(r"^version:\s*([0-9]+\.[0-9]+\.[0-9]+)\+([0-9]+)$", "pubspec.yaml")
    code = search(r"^version:\s*[0-9]+\.[0-9]+\.[0-9]+\+([0-9]+)$", "pubspec.yaml")
    if not name or not code:
        print("FAIL: nie można odczytać wersji z pubspec.yaml")
        return 1
    version_name, version_code = name, int(code)
    print(f"Wersja z pubspec.yaml: {version_name} ({version_code})")

    def expect(label: str, actual: str | None, expected: str) -> None:
        if actual == expected:
            print(f"OK   {label}: {actual}")
        else:
            errors.append(f"{label}: oczekiwano {expected}, jest {actual}")
            print(f"FAIL {label}: oczekiwano {expected}, jest {actual}")

    app_version = json.loads(read("server/app_version.json"))
    expect("server/app_version.json versionName", app_version.get("versionName"), version_name)
    expect("server/app_version.json versionCode", str(app_version.get("versionCode")), str(version_code))

    expect(
        "server/db/database.py versionName",
        search(r'"versionName":\s*"([^"]+)"', "server/db/database.py"),
        version_name,
    )
    expect(
        "server/db/database.py versionCode",
        search(r'"versionCode":\s*([0-9]+)', "server/db/database.py"),
        str(version_code),
    )
    expect(
        "lib/services/app_update_service.dart versionName",
        search(r"'versionName':\s*'([^']+)'", "lib/services/app_update_service.dart"),
        version_name,
    )
    expect(
        "lib/services/app_update_service.dart versionCode",
        search(r"'versionCode':\s*([0-9]+)", "lib/services/app_update_service.dart"),
        str(version_code),
    )
    expect(
        "lib/services/diagnostics_service.dart app_version",
        search(r"'app_version':\s*'([^']+)'", "lib/services/diagnostics_service.dart"),
        f"{version_name}+{version_code}",
    )
    expect(
        "lib/widgets/room_app_bar.dart nagłówek wersji",
        search(r"wersja\s+([0-9]+\.[0-9]+\.[0-9]+)", "lib/widgets/room_app_bar.dart"),
        version_name,
    )
    expect(
        "server/deploy_apk.py fallback versionName",
        search(r'versionName \(np\. [0-9.]+\): "\).strip\(\) or "([^"]+)"', "server/deploy_apk.py"),
        version_name,
    )
    expect(
        "server/deploy_apk.py fallback versionCode",
        search(r'versionCode \(np\. [0-9]+\): "\).strip\(\) or "([0-9]+)"', "server/deploy_apk.py"),
        str(version_code),
    )
    expect("lib/app_config.dart wersja assetu iOS", search(r'DostepnoscSal_iOS_Simulator_v([0-9.]+)\.zip', "lib/app_config.dart"), version_name)

    cyd_version = search(r'CYD_FIRMWARE_VERSION\s*=\s*"([^"]+)"', "esp32_cyd/esp32_cyd.ino")
    esp_version = search(r'ESP8266_FIRMWARE_VERSION\s*=\s*"([^"]+)"', "esp8266_d1mini/esp8266_d1mini.ino")
    server_esp, server_cyd = (
        search(r'version = "([0-9.]+)" if norm_chip == "esp8266" else "([0-9.]+)"', "server/routes/system.py", 1),
        search(r'version = "([0-9.]+)" if norm_chip == "esp8266" else "([0-9.]+)"', "server/routes/system.py", 2),
    )
    server_esp_dr, server_cyd_dr = (
        search(r'fw_ver = "([0-9.]+)" if is_esp8266 else "([0-9.]+)"', "server/routes/devices_runtime.py", 1),
        search(r'fw_ver = "([0-9.]+)" if is_esp8266 else "([0-9.]+)"', "server/routes/devices_runtime.py", 2),
    )
    for label, value in (
        ("esp32_cyd/esp32_cyd.ino CYD_FIRMWARE_VERSION", cyd_version),
        ("esp8266_d1mini/esp8266_d1mini.ino ESP8266_FIRMWARE_VERSION", esp_version),
    ):
        if value:
            print(f"OK   {label}: {value}")
        else:
            errors.append(f"{label}: brak stałej wersji")
            print(f"FAIL {label}: brak stałej wersji")
    expect("server/routes/system.py wersja ESP8266", server_esp, esp_version or "?")
    expect("server/routes/system.py wersja CYD", server_cyd, cyd_version or "?")
    expect("server/routes/devices_runtime.py wersja ESP8266", server_esp_dr, esp_version or "?")
    expect("server/routes/devices_runtime.py wersja CYD", server_cyd_dr, cyd_version or "?")

    if errors:
        print("\nNiespójności wersji:")
        for error in errors:
            print(f"  - {error}")
        return 1
    print("\nWersje spójne.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
