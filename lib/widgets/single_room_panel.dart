import 'package:flutter/material.dart';
import '../models/room_model.dart';
import '../services/room_database_helper.dart';
import '../services/room_sync_service.dart';
import '../theme/app_theme.dart';

/// Panel jednej sali w stylu dawnego panelu operatora — zajmuje całą treść ekranu.
class SingleRoomPanel extends StatefulWidget {
  const SingleRoomPanel({super.key, required this.roomNumber, required this.onChanged});

  final String roomNumber;
  final VoidCallback onChanged;

  @override
  State<SingleRoomPanel> createState() => _SingleRoomPanelState();
}

class _SingleRoomPanelState extends State<SingleRoomPanel> {
  Room? _room;
  int _minutes = 15;
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    final all = await RoomDatabaseHelper.instance.getRooms();
    Room? found;
    try {
      found = all.firstWhere((r) => r.number == widget.roomNumber);
    } catch (_) {}
    if (!mounted) return;
    setState(() {
      _room = found;
      if (found != null) {
        _minutes = ((found.defaultAlertLimitSeconds ?? 900) / 60).round().clamp(15, 120);
      }
      _loading = false;
    });
  }

  Future<void> _apply(Future<Room?> Function() action, String message) async {
    final messenger = ScaffoldMessenger.of(context);
    final ok = await action() != null;
    if (!mounted) return;
    await _load();
    widget.onChanged();
    messenger.showSnackBar(
      SnackBar(
        content: Text(ok ? message : 'Nie udało się zapisać zmiany.'),
        backgroundColor: ok ? AppColors.success : AppColors.danger,
      ),
    );
  }

  bool get _canEdit {
    final sync = RoomSyncService.instance;
    if (sync.isAdmin) return true;
    if (_room?.lockStatus ?? false) return false;
    if (sync.isOperator && sync.operatorRoomId != widget.roomNumber) return false;
    return sync.isLoggedIn;
  }

  @override
  Widget build(BuildContext context) {
    if (_loading) {
      return const Center(child: CircularProgressIndicator(color: AppColors.primary));
    }
    final room = _room;
    if (room == null) {
      return Center(
        child: Text('Sala ${widget.roomNumber} nie istnieje.',
            style: const TextStyle(color: Colors.white54)),
      );
    }

    return Center(
      child: SingleChildScrollView(
        padding: const EdgeInsets.all(20),
        child: Container(
          width: 380,
          padding: const EdgeInsets.all(20),
          decoration: BoxDecoration(
            color: AppColors.glass,
            borderRadius: BorderRadius.circular(12),
            border: Border.all(color: AppColors.glassStroke),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            mainAxisSize: MainAxisSize.min,
            children: [
              Text(
                room.displayName,
                textAlign: TextAlign.center,
                style: const TextStyle(color: Colors.white, fontSize: 24, fontWeight: FontWeight.bold),
              ),
              const SizedBox(height: 6),
              Text(
                '${room.floor} · ${room.category}',
                textAlign: TextAlign.center,
                style: const TextStyle(color: Colors.white54, fontSize: 12),
              ),
              const SizedBox(height: 18),
              Container(
                padding: const EdgeInsets.all(14),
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
                    Text(room.statusText,
                        style: const TextStyle(color: Colors.white, fontSize: 20, fontWeight: FontWeight.bold)),
                    if (room.durationFormatted.isNotEmpty) ...[
                      const SizedBox(height: 4),
                      Text('Czas: ${room.durationFormatted}',
                          style: const TextStyle(color: Colors.white70, fontSize: 13)),
                    ],
                    if (room.lockStatus || room.lockInfo || room.lockLayout)
                      const Padding(
                        padding: EdgeInsets.only(top: 8),
                        child: Text('Sala zablokowana dla nie-administratorów.',
                            style: TextStyle(color: AppColors.warning, fontSize: 11)),
                      ),
                  ],
                ),
              ),
              const SizedBox(height: 18),
              const Text('ZMIANA STATUSU',
                  style: TextStyle(color: Colors.white54, fontSize: 11, fontWeight: FontWeight.bold)),
              const SizedBox(height: 8),
              Row(
                children: [
                  Expanded(
                    child: ElevatedButton(
                      style: ElevatedButton.styleFrom(
                        backgroundColor: AppColors.success,
                        foregroundColor: Colors.black,
                        padding: const EdgeInsets.symmetric(horizontal: 6),
                      ),
                      onPressed: _canEdit
                          ? () => _apply(
                                () => RoomSyncService.instance.changeRoomStatus(room.number, 'free'),
                                'Sala dostępna.',
                              )
                          : null,
                      child: const FittedBox(
                        fit: BoxFit.scaleDown,
                        child: Text('DOSTĘPNA', maxLines: 1, style: TextStyle(fontSize: 11, fontWeight: FontWeight.bold)),
                      ),
                    ),
                  ),
                  const SizedBox(width: 6),
                  Expanded(
                    child: ElevatedButton(
                      style: ElevatedButton.styleFrom(
                        backgroundColor: AppColors.warning,
                        foregroundColor: Colors.black,
                        padding: const EdgeInsets.symmetric(horizontal: 6),
                      ),
                      onPressed: _canEdit
                          ? () => _apply(
                                () => RoomDatabaseHelper.instance.setBreakStatus(room.id ?? 0, room.number, true),
                                'Sala w przerwie.',
                              )
                          : null,
                      child: const FittedBox(
                        fit: BoxFit.scaleDown,
                        child: Text('PRZERWA', maxLines: 1, style: TextStyle(fontSize: 11, fontWeight: FontWeight.bold)),
                      ),
                    ),
                  ),
                  const SizedBox(width: 6),
                  Expanded(
                    child: ElevatedButton(
                      style: ElevatedButton.styleFrom(
                        backgroundColor: AppColors.danger,
                        foregroundColor: Colors.white,
                        padding: const EdgeInsets.symmetric(horizontal: 6),
                      ),
                      onPressed: _canEdit
                          ? () => _apply(
                                () => RoomSyncService.instance.changeRoomStatus(room.number, 'occupied'),
                                'Sala zajęta.',
                              )
                          : null,
                      child: const FittedBox(
                        fit: BoxFit.scaleDown,
                        child: Text('ZAJĘTA', maxLines: 1, style: TextStyle(fontSize: 11, fontWeight: FontWeight.bold)),
                      ),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 18),
              const Text('CZAS SESJI (LIMIT)',
                  style: TextStyle(color: Colors.white54, fontSize: 11, fontWeight: FontWeight.bold)),
              const SizedBox(height: 8),
              DropdownButton<int>(
                value: _minutes,
                dropdownColor: const Color(0xFF141414),
                isExpanded: true,
                style: const TextStyle(color: Colors.white),
                items: [15, 30, 45, 60, 90, 120]
                    .map((m) => DropdownMenuItem<int>(value: m, child: Text('$m min')))
                    .toList(),
                onChanged: !_canEdit
                    ? null
                    : (v) async {
                        if (v == null) return;
                        setState(() => _minutes = v);
                        final ok = await RoomSyncService.instance.setRoomAlertLimit(room.number, v * 60) != null;
                        if (mounted) {
                          // ignore: use_build_context_synchronously
                          ScaffoldMessenger.of(context).showSnackBar(
                            SnackBar(
                              content: Text(ok ? 'Limit: $v min' : 'Nie udało się zapisać limitu.'),
                              backgroundColor: ok ? AppColors.success : AppColors.danger,
                            ),
                          );
                        }
                      },
              ),
            ],
          ),
        ),
      ),
    );
  }
}
