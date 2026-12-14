import 'package:flutter/material.dart';

import '../models/room_model.dart';
import '../theme/app_theme.dart';
import '../utils/last_seen_format.dart';

/// Kafelek zarejestrowanego sterownika ESP z akcjami zmiany sali i usunięcia.
class EspDeviceTile extends StatelessWidget {
  const EspDeviceTile({
    super.key,
    required this.device,
    required this.allRooms,
    required this.deviceType,
    required this.onAssign,
    required this.onDelete,
  });

  final Map<String, dynamic> device;
  final List<Room> allRooms;
  final String deviceType;
  final void Function(String deviceId, String room) onAssign;
  final void Function(String deviceId, String name) onDelete;

  @override
  Widget build(BuildContext context) {
    final dev = device;
    final devId = dev['id'] as String? ?? dev['deviceId'] as String? ?? 'ESP_???';
    final devName = dev['name'] as String? ?? devId;
    final roomNum = dev['room_id'] as String? ?? dev['roomNumber'] as String?;
    final isActive = dev['is_active'] == 1 || dev['is_active'] == true;
    final lastSeen = dev['last_seen_at'] as String?;
    final type = deviceType;
    final isEsp32 = type == 'esp32';
    final isDisplay = type == 'kiosk' || type == 'display';
    final pairCode = dev['pair_code_hint'] as String?;

    // Find room info if assigned
    Room? assignedRoom;
    if (roomNum != null && roomNum.isNotEmpty) {
      try {
        assignedRoom = allRooms.firstWhere((r) => r.number == roomNum);
      } catch (_) {}
    }
    final isAvail = assignedRoom?.isAvailable ?? true;
    final hasRoom = roomNum != null && roomNum.isNotEmpty;

    return Container(
      margin: const EdgeInsets.only(bottom: 8),
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: const Color(0xFF000000),
        borderRadius: BorderRadius.circular(5),
        border: Border.all(
          color: hasRoom
              ? (isAvail ? AppColors.success.withValues(alpha: 0.4) : AppColors.danger.withValues(alpha: 0.4))
              : Colors.white12,
        ),
      ),
      child: Row(
        children: [
          // Type icon
          Container(
            padding: const EdgeInsets.all(8),
            decoration: BoxDecoration(
              color: isDisplay
                  ? AppColors.primary.withValues(alpha: 0.15)
                  : (isEsp32
                      ? AppColors.cyan.withValues(alpha: 0.15)
                      : AppColors.warning.withValues(alpha: 0.15)),
              borderRadius: BorderRadius.circular(4),
            ),
            child: Icon(
              isDisplay
                  ? Icons.tv
                  : (isEsp32 ? Icons.smart_display : Icons.developer_board),
              color: isDisplay
                  ? AppColors.primary
                  : (isEsp32 ? AppColors.cyan : AppColors.warning),
              size: 20,
            ),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    Text(
                      devName,
                      style: const TextStyle(
                        color: Colors.white,
                        fontWeight: FontWeight.bold,
                        fontSize: 13,
                      ),
                    ),
                    const SizedBox(width: 6),
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 5, vertical: 2),
                      decoration: BoxDecoration(
                        color: isDisplay
                            ? AppColors.primary.withValues(alpha: 0.2)
                            : (isEsp32
                                ? AppColors.cyan.withValues(alpha: 0.2)
                                : AppColors.warning.withValues(alpha: 0.2)),
                        borderRadius: BorderRadius.circular(4),
                      ),
                      child: Text(
                        isDisplay
                            ? (type == 'kiosk' ? 'TV / KIOSK' : 'WYŚWIETLACZ')
                            : (isEsp32 ? 'ESP32 CYD' : 'ESP8266 Wemos'),
                        style: TextStyle(
                          color: isDisplay
                              ? AppColors.primary
                              : (isEsp32 ? AppColors.cyan : AppColors.warning),
                          fontSize: 9,
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                    ),
                    if (!isDisplay) ...[
                      const SizedBox(width: 6),
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 5, vertical: 2),
                        decoration: BoxDecoration(
                          color: AppColors.success.withValues(alpha: 0.15),
                          borderRadius: BorderRadius.circular(4),
                        ),
                        child: const Text(
                          'Auto-OTA Aktywne',
                          style: TextStyle(
                            color: AppColors.success,
                            fontSize: 9,
                            fontWeight: FontWeight.bold,
                          ),
                        ),
                      ),
                    ],
                    if (!isActive) ...[
                      const SizedBox(width: 6),
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 5, vertical: 2),
                        decoration: BoxDecoration(
                          color: AppColors.danger.withValues(alpha: 0.2),
                          borderRadius: BorderRadius.circular(4),
                        ),
                        child: const Text(
                          'NIEAKTYWNY',
                          style: TextStyle(color: AppColors.danger, fontSize: 9, fontWeight: FontWeight.bold),
                        ),
                      ),
                    ],
                    if (pairCode != null && pairCode.isNotEmpty) ...[
                      const SizedBox(width: 6),
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 5, vertical: 2),
                        decoration: BoxDecoration(
                          color: AppColors.primary.withValues(alpha: 0.2),
                          borderRadius: BorderRadius.circular(4),
                        ),
                        child: Text(
                          'KOD: $pairCode',
                          style: const TextStyle(
                            color: AppColors.primary,
                            fontSize: 9,
                            fontWeight: FontWeight.bold,
                            fontFamily: 'monospace',
                          ),
                        ),
                      ),
                    ],
                  ],
                ),
                const SizedBox(height: 3),
                Text(
                  hasRoom
                      ? 'Przypisano: Sala $roomNum (${assignedRoom?.name ?? "..."}) • Stan: ${isAvail ? "WOLNA" : "ZAJĘTA"}'
                      : 'Brak przypisanej sali (Oczekuje na przypisanie)',
                  style: TextStyle(
                    color: hasRoom ? (isAvail ? AppColors.success : AppColors.danger) : Colors.white54,
                    fontSize: 11,
                  ),
                ),
                if (lastSeen != null && lastSeen.isNotEmpty)
                  Text(
                    'Ostatnia aktywność: ${formatLastSeen(lastSeen)} UTC',
                    style: const TextStyle(color: Colors.white30, fontSize: 10),
                  ),
              ],
            ),
          ),
          PopupMenuButton<String>(
            icon: const Icon(Icons.more_vert, color: Colors.white70, size: 20),
            color: const Color(0xFF2A2A2A),
            onSelected: (val) {
              if (val == '__delete__') {
                onDelete(devId, devName);
              } else {
                onAssign(devId, val);
              }
            },
            itemBuilder: (ctx) => [
              const PopupMenuItem(
                enabled: false,
                child: Text('Zmień przypisaną salę:', style: TextStyle(color: Colors.white70, fontSize: 11)),
              ),
              ...allRooms.map((r) => PopupMenuItem(
                    value: r.number,
                    child: Text('Sala ${r.number} (${r.name})', style: const TextStyle(color: Colors.white, fontSize: 12)),
                  )),
              const PopupMenuDivider(),
              const PopupMenuItem(
                value: '__delete__',
                child: Row(
                  children: [
                    Icon(Icons.delete_outline, color: AppColors.danger, size: 16),
                    SizedBox(width: 8),
                    Text('Usuń kontroler', style: TextStyle(color: AppColors.danger, fontSize: 12)),
                  ],
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }
}
