import 'package:flutter/material.dart';

import '../models/room_model.dart';
import '../services/room_sync_service.dart';
import '../theme/app_theme.dart';

/// Dialog administracyjny do zarządzania wydarzeniami dla oprowadzających.
Future<void> showGuideEventsDialog(BuildContext context, List<Room> rooms) async {
  final sync = RoomSyncService.instance;
  if (!sync.isAdmin) return;
  final dialogContext = context;
  List<Map<String, dynamic>> events = await sync.fetchAdminEvents();
  String? roomId;
  final titleController = TextEditingController(text: 'Powitanie');
  final durationController = TextEditingController(text: '15');
  DateTime startsAt = DateTime.now().add(const Duration(minutes: 10));
  bool busy = false;
  String message = '';

  await showDialog(
    // ignore: use_build_context_synchronously
    context: dialogContext,
    builder: (dialogCtx) => StatefulBuilder(
      builder: (ctx, setDialogState) {
        Future<void> pickDateTime() async {
          final date = await showDatePicker(
            context: ctx,
            initialDate: startsAt,
            firstDate: DateTime.now().subtract(const Duration(days: 1)),
            lastDate: DateTime.now().add(const Duration(days: 7)),
          );
          if (date == null || !ctx.mounted) return;
          final time = await showTimePicker(
            context: ctx,
            initialTime: TimeOfDay.fromDateTime(startsAt),
          );
          if (time == null) return;
          setDialogState(() {
            startsAt = DateTime(date.year, date.month, date.day, time.hour, time.minute);
          });
        }

        Future<void> reload() async {
          events = await sync.fetchAdminEvents();
          if (ctx.mounted) setDialogState(() {});
        }

        return AlertDialog(
          backgroundColor: const Color(0xFF141414),
          title: const Text('Wydarzenia dla oprowadzających',
              style: TextStyle(color: Colors.white, fontSize: 17, fontWeight: FontWeight.bold)),
          content: SizedBox(
            width: 380,
            child: SingleChildScrollView(
              child: Column(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  const Text('W oknie wydarzenia przydział kieruje wszystkich do wybranej sali.',
                      style: TextStyle(color: Colors.white70, fontSize: 12)),
                  const SizedBox(height: 12),
                  DropdownButton<String>(
                    value: roomId,
                    hint: const Text('Wybierz salę', style: TextStyle(color: Colors.white54)),
                    dropdownColor: const Color(0xFF2A2A2A),
                    isExpanded: true,
                    style: const TextStyle(color: Colors.white),
                    items: rooms.map((r) => DropdownMenuItem<String>(value: r.number, child: Text(r.number))).toList(),
                    onChanged: (v) => setDialogState(() => roomId = v),
                  ),
                  TextField(
                    controller: titleController,
                    style: const TextStyle(color: Colors.white),
                    decoration: const InputDecoration(
                      filled: true,
                      fillColor: Colors.black,
                      hintText: 'Nazwa wydarzenia (np. Powitanie)',
                      hintStyle: TextStyle(color: Colors.white30),
                      border: OutlineInputBorder(borderSide: BorderSide.none),
                    ),
                  ),
                  const SizedBox(height: 8),
                  Row(
                    children: [
                      Expanded(
                        child: OutlinedButton.icon(
                          icon: const Icon(Icons.access_time, size: 16),
                          label: Text(
                            '${startsAt.hour.toString().padLeft(2, '0')}:${startsAt.minute.toString().padLeft(2, '0')} '
                            '${startsAt.day}.${startsAt.month}.${startsAt.year}',
                          ),
                          onPressed: pickDateTime,
                        ),
                      ),
                      const SizedBox(width: 8),
                      SizedBox(
                        width: 70,
                        child: TextField(
                          controller: durationController,
                          keyboardType: TextInputType.number,
                          style: const TextStyle(color: Colors.white),
                          decoration: const InputDecoration(
                            filled: true,
                            fillColor: Colors.black,
                            hintText: 'min',
                            hintStyle: TextStyle(color: Colors.white30),
                            border: OutlineInputBorder(borderSide: BorderSide.none),
                          ),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 10),
                  ElevatedButton.icon(
                    icon: const Icon(Icons.add, size: 16),
                    label: const Text('Dodaj wydarzenie'),
                    style: ElevatedButton.styleFrom(backgroundColor: AppColors.warning, foregroundColor: Colors.black),
                    onPressed: roomId == null || busy
                        ? null
                        : () async {
                            setDialogState(() => busy = true);
                            final ok = await sync.createGuideEvent(
                              roomId: roomId!,
                              title: titleController.text.trim(),
                              startsAt: startsAt,
                              durationMinutes: int.tryParse(durationController.text.trim()) ?? 15,
                            );
                            if (!ctx.mounted) return;
                            setDialogState(() {
                              busy = false;
                              message = ok ? 'Dodano.' : sync.lastErrorMessage;
                            });
                            if (ok) await reload();
                          },
                  ),
                  if (message.isNotEmpty)
                    Padding(
                      padding: const EdgeInsets.only(top: 6),
                      child: Text(message, style: const TextStyle(color: AppColors.success, fontSize: 11)),
                    ),
                  const SizedBox(height: 14),
                  if (events.isEmpty)
                    const Text('Brak zaplanowanych wydarzeń.', style: TextStyle(color: Colors.white54, fontSize: 12))
                  else
                    ...events.map((e) => Row(
                          children: [
                            Expanded(
                              child: Text(
                                '${e['title']} · ${e['room_name']} · ${e['starts_at']}',
                                style: const TextStyle(color: Colors.white70, fontSize: 11),
                              ),
                            ),
                            IconButton(
                              icon: const Icon(Icons.delete_outline, color: AppColors.danger, size: 18),
                              onPressed: () async {
                                await sync.deleteGuideEvent(e['id'].toString());
                                await reload();
                              },
                            ),
                          ],
                        )),
                ],
              ),
            ),
          ),
        );
      },
    ),
  );
}
