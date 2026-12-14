import 'package:flutter/material.dart';

import '../models/room_model.dart';
import '../services/room_database_helper.dart';
import '../services/room_sync_service.dart';
import '../theme/app_theme.dart';

/// Panel „Moja sala”: status, przerwa, osoba i limit czasu dla przypisanej sali.
Future<void> openMyRoomPanel(
  BuildContext context, {
  required String myNick,
  required Future<void> Function() onRoomChanged,
}) async {
  final sync = RoomSyncService.instance;
  final roomNumber = sync.operatorRoomId;
  if (roomNumber == null) return;
  final all = await RoomDatabaseHelper.instance.getRooms();
  Room? room;
  try {
    room = all.firstWhere((r) => r.number == roomNumber);
  } catch (_) {}
  if (room == null || !context.mounted) return;

  int minutes = ((room.defaultAlertLimitSeconds ?? 900) / 60).round().clamp(15, 120);
  final currentRoom = room;

  Future<void> apply(Future<bool> Function() action, String message) async {
    final messenger = ScaffoldMessenger.of(context);
    final ok = await action();
    if (!context.mounted) return;
    Navigator.of(context).pop();
    await onRoomChanged();
    messenger.showSnackBar(
      SnackBar(content: Text(ok ? message : 'Nie udało się zapisać zmiany.'),
          backgroundColor: ok ? AppColors.success : AppColors.danger),
    );
  }

  await showDialog(
    context: context,
    builder: (ctx) => StatefulBuilder(
      builder: (ctx, setPanelState) => AlertDialog(
        backgroundColor: const Color(0xFF141414),
        title: Text('Moja sala: ${currentRoom.displayName}',
            style: const TextStyle(color: Colors.white, fontSize: 17)),
        content: SingleChildScrollView(
          child: SizedBox(
            width: 320,
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Container(
                  padding: const EdgeInsets.all(12),
                  decoration: BoxDecoration(
                    color: Colors.black,
                    borderRadius: BorderRadius.circular(8),
                    border: Border.all(color: AppColors.glassStroke),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Text('AKTUALNY STATUS',
                          style: TextStyle(color: Colors.white54, fontSize: 11, fontWeight: FontWeight.bold)),
                      const SizedBox(height: 6),
                      Text(currentRoom.statusText,
                          style: const TextStyle(color: Colors.white, fontSize: 18, fontWeight: FontWeight.bold)),
                      if (currentRoom.durationFormatted.isNotEmpty) ...[
                        const SizedBox(height: 4),
                        Text('Czas: ${currentRoom.durationFormatted}',
                            style: const TextStyle(color: Colors.white70, fontSize: 13)),
                      ],
                    ],
                  ),
                ),
                const SizedBox(height: 16),
                const Text('ZMIANA STATUSU',
                    style: TextStyle(color: Colors.white54, fontSize: 11, fontWeight: FontWeight.bold)),
                const SizedBox(height: 8),
                Row(
                  children: [
                    Expanded(
                      child: ElevatedButton(
                        style: ElevatedButton.styleFrom(backgroundColor: AppColors.success, foregroundColor: Colors.black),
                        onPressed: () => apply(
                          () => RoomSyncService.instance.changeRoomStatus(currentRoom.number, 'free'),
                          'Sala oznaczona jako dostępna.',
                        ),
                        child: const Text('DOSTĘPNA', style: TextStyle(fontSize: 11, fontWeight: FontWeight.bold)),
                      ),
                    ),
                    const SizedBox(width: 6),
                    Expanded(
                      child: ElevatedButton(
                        style: ElevatedButton.styleFrom(backgroundColor: AppColors.warning, foregroundColor: Colors.black),
                        onPressed: () => apply(
                          () => RoomDatabaseHelper.instance.setBreakStatus(
                              currentRoom.id ?? 0, currentRoom.number, true),
                          'Sala w przerwie (bez timera).',
                        ),
                        child: const Text('PRZERWA', style: TextStyle(fontSize: 11, fontWeight: FontWeight.bold)),
                      ),
                    ),
                    const SizedBox(width: 6),
                    Expanded(
                      child: ElevatedButton(
                        style: ElevatedButton.styleFrom(backgroundColor: AppColors.danger, foregroundColor: Colors.white),
                        onPressed: () => apply(
                          () => RoomSyncService.instance.changeRoomStatus(
                              currentRoom.number, 'occupied', occupantName: myNick.isNotEmpty ? myNick : null),
                          'Sala oznaczona jako zajęta.',
                        ),
                        child: const Text('ZAJĘTA', style: TextStyle(fontSize: 11, fontWeight: FontWeight.bold)),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 16),
                const Text('CZAS SESJI (LIMIT)',
                    style: TextStyle(color: Colors.white54, fontSize: 11, fontWeight: FontWeight.bold)),
                const SizedBox(height: 8),
                Row(
                  children: [
                    Expanded(
                      child: DropdownButton<int>(
                        value: minutes,
                        dropdownColor: const Color(0xFF141414),
                        isExpanded: true,
                        style: const TextStyle(color: Colors.white),
                        items: [15, 30, 45, 60, 90, 120]
                            .map((m) => DropdownMenuItem<int>(value: m, child: Text('$m min')))
                            .toList(),
                        onChanged: (v) async {
                          if (v == null) return;
                          setPanelState(() => minutes = v);
                          final ok = await RoomSyncService.instance.setRoomAlertLimit(currentRoom.number, v * 60);
                          if (ctx.mounted) {
                            ScaffoldMessenger.of(ctx).showSnackBar(
                              SnackBar(
                                  content: Text(ok ? 'Limit czasu: $v min' : 'Nie udało się zapisać limitu.'),
                                  backgroundColor: ok ? AppColors.success : AppColors.danger),
                            );
                          }
                        },
                      ),
                    ),
                  ],
                ),
              ],
            ),
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(ctx).pop(),
            child: const Text('Zamknij', style: TextStyle(color: Colors.white60)),
          ),
        ],
      ),
    ),
  );
}

Future<void> _toggleBreak(Room room) async {
  final sync = RoomSyncService.instance;
  if (!sync.isLoggedIn) {
    if (context.mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Gość może tylko oglądać dostępność sal.'), backgroundColor: AppColors.danger),
      );
    }
    return;
  }
  if (room.lockStatus && !sync.isAdmin) {
    if (context.mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Zmiana statusu tej sali jest zablokowana.'), backgroundColor: AppColors.danger),
      );
    }
    return;
  }
  if (sync.isLoggedIn && sync.isOperator && sync.operatorRoomId != room.number) {
    if (context.mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text('Brak uprawnień: Jesteś operatorem sali ${sync.operatorRoomId}. Nie możesz modyfikować sali ${room.number}.'),
          backgroundColor: AppColors.danger,
        ),
      );
    }
    return;
  }
  final success = await RoomDatabaseHelper.instance.setBreakStatus(
    room.id ?? 0,
    room.number,
    !room.isBreak,
  );
  await onRoomChanged();
  if (context.mounted) {
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(success
            ? (room.isBreak ? 'Przerwa zakończona.' : 'Sala ${room.number} w przerwie (bez timera).')
            : 'Nie udało się zmienić przerwy sali ${room.number}.'),
        backgroundColor: success ? AppColors.success : AppColors.danger,
      ),
    );
  }
}
