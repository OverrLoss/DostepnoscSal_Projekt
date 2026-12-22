import 'package:flutter/material.dart';
import '../models/room_model.dart';
import '../theme/app_theme.dart';

/// Baner wykrytych sterowników w trybie parowania z wyborem sali.
class EspPairingBanner extends StatelessWidget {
  final List<Map<String, dynamic>> pairingDevices;
  final List<Room> allRooms;
  final Map<String, String> selectedRoomForDevice;
  final void Function(String deviceId, String roomNumber) onSelectRoom;
  final void Function(String deviceId, String roomNumber) onAssign;

  const EspPairingBanner({
    super.key,
    required this.pairingDevices,
    required this.allRooms,
    required this.selectedRoomForDevice,
    required this.onSelectRoom,
    required this.onAssign,
  });

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        gradient: LinearGradient(
          colors: [
            Colors.orange.withValues(alpha: 0.25),
            Colors.amber.withValues(alpha: 0.15),
          ],
        ),
        borderRadius: BorderRadius.circular(6),
        border: Border.all(color: AppColors.warning, width: 1.5),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Row(
            children: [
              Icon(Icons.sensors, color: AppColors.warning, size: 18),
              SizedBox(width: 8),
              Text(
                'Wykryto urządzenie w trybie parowania!',
                style: TextStyle(
                  color: AppColors.warning,
                  fontWeight: FontWeight.bold,
                  fontSize: 13,
                ),
              ),
            ],
          ),
          const SizedBox(height: 6),
          const Text(
            'Wciśnięto przyciski konfiguracji. Wybierz salę, aby przypisać kontroler:',
            style: TextStyle(color: Colors.white70, fontSize: 11),
          ),
          const SizedBox(height: 10),
          ...pairingDevices.map((dev) {
            final devId = dev['deviceId'] as String? ?? dev['id'] as String? ?? 'ESP_???';
            final currentSelection = selectedRoomForDevice[devId] ??
                (allRooms.isNotEmpty ? allRooms.first.number : '');

            return Container(
              margin: const EdgeInsets.only(bottom: 8),
              padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
              decoration: BoxDecoration(
                color: const Color(0xFF000000),
                borderRadius: BorderRadius.circular(4),
              ),
              child: Row(
                children: [
                  Text(
                    devId,
                    style: const TextStyle(
                      color: Colors.white,
                      fontWeight: FontWeight.bold,
                      fontFamily: 'monospace',
                      fontSize: 12,
                    ),
                  ),
                  const Spacer(),
                  DropdownButton<String>(
                    value: currentSelection,
                    dropdownColor: const Color(0xFF141414),
                    style: const TextStyle(color: Colors.white, fontSize: 12),
                    underline: const SizedBox(),
                    items: allRooms.map((r) {
                      return DropdownMenuItem<String>(
                        value: r.number,
                        child: Text('Sala ${r.number} (${r.name})'),
                      );
                    }).toList(),
                    onChanged: (val) {
                      if (val != null) {
                        onSelectRoom(devId, val);
                      }
                    },
                  ),
                  const SizedBox(width: 8),
                  ElevatedButton.icon(
                    style: ElevatedButton.styleFrom(
                      backgroundColor: AppColors.warning,
                      foregroundColor: Colors.black,
                      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                      textStyle: const TextStyle(fontWeight: FontWeight.bold, fontSize: 11),
                    ),
                    icon: const Icon(Icons.link, size: 14),
                    label: const Text('Przypisz'),
                    onPressed: () => onAssign(devId, currentSelection),
                  ),
                ],
              ),
            );
          }),
        ],
      ),
    );
  }
}
