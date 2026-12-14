import 'package:flutter/material.dart';

import '../models/room_model.dart';
import '../services/occupant_nick.dart';
import '../services/room_sync_service.dart';
import '../theme/app_theme.dart';

/// Ustawianie / zmiana nazwy użytkownika; sale zajęte pod starą nazwą dostają nową.
Future<void> editMyNick(
  BuildContext context, {
  required String myNick,
  required List<Room> rooms,
  required void Function(String nick) onNickChanged,
  required Future<void> Function() onRoomsChanged,
}) async {
  final controller = TextEditingController(text: myNick);
  final result = await showDialog<String>(
    context: context,
    builder: (ctx) => AlertDialog(
      backgroundColor: AppColors.surface,
      title: const Text(
        'Twoja nazwa',
        style: TextStyle(color: AppColors.textPrimary, fontSize: 17, fontWeight: FontWeight.w600),
      ),
      content: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Text(
            'Będzie widoczna przy salach, które zajmujesz.',
            style: TextStyle(color: AppColors.textSecondary, fontSize: 13),
          ),
          const SizedBox(height: 12),
          TextField(
            controller: controller,
            autofocus: true,
            maxLength: 40,
            textCapitalization: TextCapitalization.words,
            textInputAction: TextInputAction.done,
            style: const TextStyle(color: AppColors.textPrimary),
            decoration: const InputDecoration(hintText: 'Nick lub imię'),
            onSubmitted: (v) => Navigator.of(ctx).pop(v.trim()),
          ),
        ],
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.of(ctx).pop(),
          child: const Text('Anuluj', style: TextStyle(color: AppColors.textSecondary)),
        ),
        ElevatedButton(
          style: ElevatedButton.styleFrom(
            backgroundColor: AppColors.primary,
            foregroundColor: AppColors.onPrimary,
            elevation: 0,
          ),
          onPressed: () => Navigator.of(ctx).pop(controller.text.trim()),
          child: const Text('Zapisz'),
        ),
      ],
    ),
  );
  if (result == null || result == myNick) return;

  final oldNick = myNick;
  await OccupantNick.save(result);
  if (!context.mounted) return;
  onNickChanged(result);

  // Sale zajęte pod starą nazwą dostają nową
  if (oldNick.isNotEmpty) {
    final mine = rooms.where((r) => r.occupantName == oldNick).toList();
    for (final r in mine) {
      await RoomSyncService.instance.changeRoomOccupant(r.number, result.isEmpty ? null : result);
    }
    if (mine.isNotEmpty) await onRoomsChanged();
  }

  if (context.mounted) {
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(result.isEmpty ? 'Usunięto Twoją nazwę' : 'Twoja nazwa: $result'),
        duration: const Duration(seconds: 2),
      ),
    );
  }
}
