import 'package:flutter/material.dart';

import '../services/room_sync_service.dart';
import '../theme/app_theme.dart';

/// Dialog wymuszenia odświeżenia aplikacji (web przeładowuje stronę, Android odświeża dane).
Future<void> showForceAppRefreshDialog(BuildContext context) async {
  final controller = TextEditingController(text: 'Odświeżono dane aplikacji.');
  final ctx = context;
  final ok = await showDialog<bool>(
    context: ctx,
    builder: (dialogCtx) => AlertDialog(
      backgroundColor: const Color(0xFF141414),
      title: const Text('Wymuś odświeżenie aplikacji', style: TextStyle(color: Colors.white)),
      content: SizedBox(
        width: 320,
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text(
              'Web przeładuje stronę. Android odświeży dane i pokaże komunikat —'
              ' bez zmiany wersji nie zainstaluje nowego kodu APK.',
              style: TextStyle(color: Colors.white54, fontSize: 12),
            ),
            const SizedBox(height: 12),
            TextField(
              controller: controller,
              style: const TextStyle(color: Colors.white),
              decoration: const InputDecoration(
                filled: true,
                fillColor: Colors.black,
                hintText: 'Komunikat dla użytkowników',
                hintStyle: TextStyle(color: Colors.white30),
                border: OutlineInputBorder(borderSide: BorderSide.none),
              ),
            ),
          ],
        ),
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.of(dialogCtx).pop(false),
          child: const Text('Anuluj'),
        ),
        ElevatedButton(
          onPressed: () => Navigator.of(dialogCtx).pop(true),
          child: const Text('Wymuś'),
        ),
      ],
    ),
  );
  if (ok != true) return;
  final sent = await RoomSyncService.instance.forceAppRefresh(controller.text.trim());
  if (!context.mounted) return;
  ScaffoldMessenger.of(context).showSnackBar(
    SnackBar(
      content: Text(sent ? 'Wysłano wymuszenie odświeżenia.' : 'Nie udało się wysłać wymuszenia.'),
      backgroundColor: sent ? AppColors.success : AppColors.danger,
    ),
  );
}

/// Dialog z kodem identyfikacyjnym tego urządzenia (nadawanym przez serwer).
Future<void> showDeviceCodeDialog(BuildContext context) async {
  final sync = RoomSyncService.instance;
  await sync.refreshThisDeviceCode();
  if (!context.mounted) return;
  showDialog<void>(
    context: context,
    builder: (ctx) => AlertDialog(
      title: const Text('Kod identyfikacyjny urządzenia'),
      content: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            sync.deviceCode.isEmpty
                ? 'Kod jest przypisywany automatycznie przy pierwszym połączeniu z serwerem.'
                : 'Kod tego urządzenia: ${sync.deviceCode}',
            style: const TextStyle(fontSize: 16, fontFamily: 'monospace'),
          ),
          const SizedBox(height: 10),
          const Text(
            'Wpisz ten kod w terminalu administratora, aby zarządzać urządzeniem. '
            'Kod można zmienić tylko z poziomu terminala.',
            style: TextStyle(fontSize: 12, color: AppColors.textSecondary),
          ),
        ],
      ),
      actions: [
        TextButton(onPressed: () => Navigator.of(ctx).pop(), child: const Text('Zamknij')),
      ],
    ),
  );
}
