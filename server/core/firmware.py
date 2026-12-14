"""Jedno źródło wersji firmware dla urządzeń IoT.

Wartości muszą być spójne z stałymi w plikach .ino:
  - esp32_cyd/esp32_cyd.ino: CYD_FIRMWARE_VERSION
  - esp8266_d1mini/esp8266_d1mini.ino: ESP8266_FIRMWARE_VERSION

Skrypt scripts/check_versions.py weryfikuje spójność z plikami .ino.
"""

from __future__ import annotations

FIRMWARE_VERSIONS: dict[str, str] = {
    "esp32": "1.3.9",
    "esp8266": "1.3.11",
    "cyd": "1.3.9",
    "wemos": "1.3.11",
}


def firmware_version(chip: str | None = None) -> str:
    """Zwraca wersję firmware dla danego chipa (domyślnie esp32)."""
    if chip is None:
        return FIRMWARE_VERSIONS["esp32"]
    c = chip.lower()
    if "8266" in c or "wemos" in c:
        return FIRMWARE_VERSIONS["esp8266"]
    return FIRMWARE_VERSIONS["esp32"]


def firmware_filename(chip: str | None = None) -> str:
    """Zwraca nazwę pliku binarnego firmware dla danego chipa."""
    if chip is None:
        return "cyd_firmware.bin"
    c = chip.lower()
    if "8266" in c or "wemos" in c:
        return "esp8266_firmware.bin"
    return "cyd_firmware.bin"
