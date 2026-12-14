import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../models/room_model.dart';
import '../services/room_sync_service.dart';
import '../theme/app_theme.dart';

/// Rejestracja nowego sterownika ESP (ESP32 CYD lub ESP8266 Wemos).
Future<void> showAddEspDeviceDialog(
  BuildContext context, {
  required List<Room> allRooms,
  required Future<void> Function() onDeviceAdded,
  required void Function(String name, String room, String token) onShowToken,
}) async {
  final nameController = TextEditingController(text: 'ESP32_CYD_Sala_');
  String selectedType = 'esp32'; // 'esp32' or 'esp8266'
  String selectedRoom = allRooms.isNotEmpty ? allRooms.first.number : '';

  await showDialog(
    context: context,
    builder: (dialogCtx) => StatefulBuilder(
      builder: (ctx, setDlgState) {
        return AlertDialog(
          backgroundColor: const Color(0xFF141414),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(6)),
          title: const Row(
            children: [
              Icon(Icons.add_circle_outline, color: AppColors.cyan),
              SizedBox(width: 10),
              Text('Zarejestruj sterownik ESP', style: TextStyle(color: Colors.white, fontSize: 17)),
            ],
          ),
          content: SingleChildScrollView(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text('Typ sprzętu:', style: TextStyle(color: Colors.white70, fontSize: 12)),
                const SizedBox(height: 8),
                Row(
                  children: [
                    Expanded(
                      child: ChoiceChip(
                        avatar: const Icon(Icons.smart_display, size: 16, color: AppColors.cyan),
                        label: const Text('ESP32 CYD', style: TextStyle(fontSize: 12, fontWeight: FontWeight.bold)),
                        selected: selectedType == 'esp32',
                        selectedColor: Colors.cyan.withValues(alpha: 0.3),
                        onSelected: (sel) {
                          if (sel) {
                            setDlgState(() {
                              selectedType = 'esp32';
                              nameController.text = 'CYD_ESP32_Sala_$selectedRoom';
                            });
                          }
                        },
                      ),
                    ),
                    const SizedBox(width: 8),
                    Expanded(
                      child: ChoiceChip(
                        avatar: const Icon(Icons.developer_board, size: 16, color: AppColors.warning),
                        label: const Text('ESP8266 Wemos', style: TextStyle(fontSize: 12, fontWeight: FontWeight.bold)),
                        selected: selectedType == 'esp8266',
                        selectedColor: Colors.orange.withValues(alpha: 0.3),
                        onSelected: (sel) {
                          if (sel) {
                            setDlgState(() {
                              selectedType = 'esp8266';
                              nameController.text = 'ESP_Wemos_Sala_$selectedRoom';
                            });
                          }
                        },
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 16),
                const Text('Nazwa urządzenia:', style: TextStyle(color: Colors.white70, fontSize: 12)),
                const SizedBox(height: 6),
                TextField(
                  controller: nameController,
                  style: const TextStyle(color: Colors.white, fontSize: 13),
                  decoration: InputDecoration(
                    filled: true,
                    fillColor: const Color(0xFF000000),
                    border: OutlineInputBorder(borderRadius: BorderRadius.circular(5), borderSide: BorderSide.none),
                    contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                  ),
                ),
                const SizedBox(height: 16),
                const Text('Przypisana sala:', style: TextStyle(color: Colors.white70, fontSize: 12)),
                const SizedBox(height: 6),
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 4),
                  decoration: BoxDecoration(
                    color: const Color(0xFF000000),
                    borderRadius: BorderRadius.circular(5),
                  ),
                  child: DropdownButtonHideUnderline(
                    child: DropdownButton<String>(
                      value: selectedRoom,
                      isExpanded: true,
                      dropdownColor: const Color(0xFF141414),
                      style: const TextStyle(color: Colors.white, fontSize: 13),
                      items: allRooms.map((r) {
                        return DropdownMenuItem<String>(
                          value: r.number,
                          child: Text('Sala ${r.number} - ${r.name} (${r.floor})'),
                        );
                      }).toList(),
                      onChanged: (val) {
                        if (val != null) {
                          setDlgState(() {
                            selectedRoom = val;
                            if (selectedType == 'esp32') {
                              nameController.text = 'CYD_ESP32_Sala_$val';
                            } else {
                              nameController.text = 'ESP_Wemos_Sala_$val';
                            }
                          });
                        }
                      },
                    ),
                  ),
                ),
              ],
            ),
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.of(ctx).pop(),
              child: const Text('Anuluj', style: TextStyle(color: Colors.white60)),
            ),
            ElevatedButton.icon(
              icon: const Icon(Icons.check, size: 16),
              label: const Text('Zarejestruj'),
              style: ElevatedButton.styleFrom(
                backgroundColor: AppColors.cyan,
                foregroundColor: Colors.black,
                shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(5)),
              ),
              onPressed: () async {
                final dev = await RoomSyncService.instance.registerDevice(
                  nameController.text.trim(),
                  selectedRoom,
                );
                if (!ctx.mounted) return;
                Navigator.of(ctx).pop();

                if (dev != null && dev['token'] != null) {
                  final rawToken = dev['token'] as String;
                  onShowToken(nameController.text.trim(), selectedRoom, rawToken);
                }
                onDeviceAdded();
              },
            ),
          ],
        );
      },
    ),
  );
}

/// Jednorazowy podgląd tokenu nowo zarejestrowanego sterownika.
void showEspDeviceTokenDialog(BuildContext context, String name, String room, String token) {
  showDialog(
    context: context,
    builder: (ctx) => AlertDialog(
      backgroundColor: const Color(0xFF141414),
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(6)),
      title: const Row(
        children: [
          Icon(Icons.key, color: AppColors.success),
          SizedBox(width: 10),
          Text('Token urządzenia', style: TextStyle(color: Colors.white, fontSize: 16)),
        ],
      ),
      content: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            'Urządzenie "$name" dla sali $room zostało zarejestrowane pomyślnie!',
            style: const TextStyle(color: Colors.white70, fontSize: 13),
          ),
          const SizedBox(height: 12),
          const Text(
            'Wprowadź poniższy token w panelu konfiguracyjnym ESP (Token jest wyświetlany tylko raz):',
            style: TextStyle(color: AppColors.warning, fontSize: 12),
          ),
          const SizedBox(height: 8),
          Container(
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(
              color: const Color(0xFF000000),
              borderRadius: BorderRadius.circular(5),
              border: Border.all(color: AppColors.success.withValues(alpha: 0.4)),
            ),
            child: Row(
              children: [
                Expanded(
                  child: SelectableText(
                    token,
                    style: const TextStyle(
                      color: AppColors.success,
                      fontFamily: 'monospace',
                      fontWeight: FontWeight.bold,
                      fontSize: 13,
                    ),
                  ),
                ),
                IconButton(
                  icon: const Icon(Icons.copy, color: AppColors.success, size: 20),
                  tooltip: 'Kopiuj token',
                  onPressed: () {
                    Clipboard.setData(ClipboardData(text: token));
                    ScaffoldMessenger.of(context).showSnackBar(
                      const SnackBar(
                        content: Text('Skopiowano token do schowka!'),
                        backgroundColor: AppColors.success,
                        duration: Duration(seconds: 2),
                      ),
                    );
                  },
                ),
              ],
            ),
          ),
        ],
      ),
      actions: [
        ElevatedButton(
          style: ElevatedButton.styleFrom(backgroundColor: const Color(0xFF2A2A2A), foregroundColor: Colors.white),
          onPressed: () => Navigator.of(ctx).pop(),
          child: const Text('Zamknij'),
        ),
      ],
    ),
  );
}
