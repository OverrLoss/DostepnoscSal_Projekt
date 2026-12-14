import 'package:flutter/material.dart';

import '../theme/app_theme.dart';

/// Karta z instrukcją sprzętową dla sterowników ESP32 CYD i ESP8266 Wemos.
class EspGuideCard extends StatefulWidget {
  const EspGuideCard({super.key});

  @override
  State<EspGuideCard> createState() => _EspGuideCardState();
}

class _EspGuideCardState extends State<EspGuideCard> {
  int _tabIndex = 0;

  @override
  Widget build(BuildContext context) {
    return Container(
  padding: const EdgeInsets.all(14),
  decoration: BoxDecoration(
    color: const Color(0xFF000000),
    borderRadius: BorderRadius.circular(6),
    border: Border.all(color: Colors.white10),
  ),
  child: Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      Row(
        children: [
          ChoiceChip(
            avatar: const Icon(Icons.smart_display, size: 14, color: AppColors.cyan),
            label: const Text('Instrukcja ESP32 CYD', style: TextStyle(fontSize: 11)),
            selected: _tabIndex == 0,
            selectedColor: Colors.cyan.withValues(alpha: 0.25),
            onSelected: (s) => setState(() => _tabIndex = 0),
          ),
          const SizedBox(width: 8),
          ChoiceChip(
            avatar: const Icon(Icons.developer_board, size: 14, color: AppColors.warning),
            label: const Text('Instrukcja ESP8266 Wemos', style: TextStyle(fontSize: 11)),
            selected: _tabIndex == 1,
            selectedColor: Colors.orange.withValues(alpha: 0.25),
            onSelected: (s) => setState(() => _tabIndex = 1),
          ),
        ],
      ),
      const SizedBox(height: 10),
      if (_tabIndex == 0) ...[
        const Text(
          '📱 ESP32 CYD (Cheap Yellow Display 2.8" TFT Touch):',
          style: TextStyle(color: AppColors.cyan, fontWeight: FontWeight.bold, fontSize: 12),
        ),
        const SizedBox(height: 4),
        const Text(
          '• Firmware: v1.3.8 z zegarem serwerowym, Auto-OTA i odświeżaniem minutowym (bez migotania ekranu)\n'
          '• Wyświetlacz: SPI TFT LCD 320x240 + Dotyk XPT2046 + Dioda RGB (RGB LED)\n'
          '• Pamięć: NVS + MicroSD (zapisywane sieci Wi-Fi i konfiguracja sal)\n'
          '• Zmiana statusu: 1 dotknięcie dużego przycisku ZAJMIJ / ZWOLNIJ\n'
          '• Wybór limitu: dotknięcie kafelka 15m / 30m / 45m / 60m\n'
          '• Domyślny token sprzętowy: "dev_token_sala104" (lub wygenerowany powyżej)',
          style: TextStyle(color: Colors.white70, fontSize: 11, height: 1.45),
        ),
      ] else ...[
        const Text(
          '🔌 ESP8266 (Wemos D1 mini + Przyciski & Diody):',
          style: TextStyle(color: AppColors.warning, fontWeight: FontWeight.bold, fontSize: 12),
        ),
        const SizedBox(height: 4),
        const Text(
          '• D1 (GPIO 5) -> Dioda LED Zielona (Wolna)\n'
          '• D2 (GPIO 4) -> Dioda LED Czerwona (Zajęta)\n'
          '• D5 (GPIO 14) -> Przycisk 1 (WOLNA)\n'
          '• D6 (GPIO 12) -> Przycisk 2 (ZAJĘTA)\n'
          '• Tryb parowania: Przytrzymaj oba przyciski (D5+D6) > 1.5s -> sieć "Wemos-Sala-Setup"',
          style: TextStyle(color: Colors.white70, fontSize: 11, height: 1.45),
        ),
      ],
    ],
    ),
  );
  }
}
