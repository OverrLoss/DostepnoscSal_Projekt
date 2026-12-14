import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';

import '../app_config.dart';
import '../services/room_sync_service.dart';
import '../theme/app_theme.dart';

/// Dialog ustawień systemowych (limity czasu, tryb logowania, hasła ról).
Future<void> showSyncSettingsDialog(
  BuildContext context, {
  required Future<void> Function() onSettingsChanged,
}) async {
  final serverController = TextEditingController(text: RoomSyncService.instance.serverUrl);
  final guidePasswordController = TextEditingController();
  final operatorPasswordController = TextEditingController();
  bool isDetectingLan = false;
  bool hasAutoChecked = false;
  bool settingsLoaded = false;
  bool savingSettings = false;
  String settingsMessage = '';
  String loginMode = 'classic';

  await showDialog(
    context: context,
    builder: (ctx) => StatefulBuilder(
      builder: (dialogCtx, setDialogState) {
        if (!hasAutoChecked && (!kIsWeb || Uri.base.scheme != 'https') && RoomSyncService.instance.detectedLanUrl == null) {
          hasAutoChecked = true;
          Future.microtask(() async {
            setDialogState(() => isDetectingLan = true);
            await RoomSyncService.instance.discoverLocalServerUrl();
            if (dialogCtx.mounted) {
              setDialogState(() => isDetectingLan = false);
            }
          });
        }

        if (RoomSyncService.instance.isAdmin && !settingsLoaded) {
          settingsLoaded = true;
          Future.microtask(() async {
            final settings = await RoomSyncService.instance.getAdminSettings();
            if (settings == null || !dialogCtx.mounted) return;
            setDialogState(() {
              loginMode = settings['login_mode']?.toString() ?? 'classic';
            });
          });
        }

        final currentState = RoomSyncService.instance.connectionState;
        Color badgeColor;
        String badgeText;
        switch (currentState) {
          case SyncConnectionState.connected:
            badgeColor = AppColors.success;
            badgeText = 'Połączono (Synchronizacja Live)';
            break;
          case SyncConnectionState.connecting:
            badgeColor = AppColors.warning;
            badgeText = 'Sprawdzanie połączenia...';
            break;
          case SyncConnectionState.offline:
            badgeColor = AppColors.danger;
            badgeText = 'Offline (Baza lokalna)';
            break;
          case SyncConnectionState.error:
            badgeColor = AppColors.warning;
            badgeText = 'Błąd połączenia';
            break;
        }

        return AlertDialog(
          backgroundColor: const Color(0xFF141414),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(6)),
          title: const Row(
            children: [
              Icon(Icons.cloud_sync, color: AppColors.primary),
              SizedBox(width: 10),
              Text(
                'Synchronizacja & Web',
                style: TextStyle(color: Colors.white, fontSize: 18, fontWeight: FontWeight.bold),
              ),
            ],
          ),
          content: SingleChildScrollView(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                  decoration: BoxDecoration(
                    color: const Color(0xFF000000),
                    borderRadius: BorderRadius.circular(5),
                    border: Border.all(color: badgeColor.withValues(alpha: 0.5)),
                  ),
                  child: Row(
                    children: [
                      Container(
                        width: 10,
                        height: 10,
                        decoration: BoxDecoration(color: badgeColor, shape: BoxShape.circle),
                      ),
                      const SizedBox(width: 8),
                      Expanded(
                        child: Text(
                          badgeText,
                          style: TextStyle(color: badgeColor, fontWeight: FontWeight.bold, fontSize: 13),
                        ),
                      ),
                    ],
                  ),
                ),
                const SizedBox(height: 16),
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    const Text(
                      'Adres serwera synchronizacji:',
                      style: TextStyle(color: Colors.white70, fontSize: 13),
                    ),
                    if (isDetectingLan)
                      const Row(
                        children: [
                          SizedBox(
                            width: 12,
                            height: 12,
                            child: CircularProgressIndicator(strokeWidth: 2, color: AppColors.cyan),
                          ),
                          SizedBox(width: 6),
                          Text('Wykrywanie...', style: TextStyle(color: AppColors.cyan, fontSize: 11)),
                        ],
                      ),
                  ],
                ),
                const SizedBox(height: 6),
                TextField(
                  controller: serverController,
                  style: const TextStyle(color: Colors.white, fontSize: 13),
                  decoration: InputDecoration(
                    filled: true,
                    fillColor: const Color(0xFF000000),
                    hintText: AppConfig.defaultServerUrl,
                    hintStyle: const TextStyle(color: Colors.white30),
                    border: OutlineInputBorder(borderRadius: BorderRadius.circular(5), borderSide: BorderSide.none),
                    contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                    suffixIcon: IconButton(
                      icon: const Icon(Icons.wifi_find, color: AppColors.cyan, size: 20),
                      tooltip: 'Pobierz adres serwera z sieci Wi-Fi (Auto)',
                      onPressed: isDetectingLan
                          ? null
                          : () async {
                              setDialogState(() => isDetectingLan = true);
                              final detected = await RoomSyncService.instance.discoverLocalServerUrl();
                              if (!dialogCtx.mounted) return;
                              setDialogState(() {
                                isDetectingLan = false;
                                if (detected != null && detected.isNotEmpty) {
                                  serverController.text = detected;
                                }
                              });
                              if (detected != null && detected.isNotEmpty) {
                                ScaffoldMessenger.of(dialogCtx).showSnackBar(
                                  SnackBar(
                                    content: Text('Pobrano adres serwera lokalnego: $detected'),
                                    duration: const Duration(seconds: 2),
                                    backgroundColor: const Color(0xFF000000),
                                  ),
                                );
                              }
                            },
                    ),
                  ),
                ),
                const SizedBox(height: 10),
                Wrap(
                  spacing: 8,
                  runSpacing: 6,
                  children: [
                    ActionChip(
                      avatar: const Icon(Icons.cloud, size: 14, color: AppColors.primary),
                      backgroundColor: const Color(0xFF2A2A2A),
                      label: const Text(AppConfig.defaultServerUrl, style: TextStyle(color: AppColors.primary, fontSize: 11)),
                      onPressed: () {
                        serverController.text = AppConfig.defaultServerUrl;
                      },
                    ),
                    if (!kIsWeb || Uri.base.scheme != 'https')
                      ActionChip(
                        avatar: isDetectingLan
                          ? const SizedBox(
                              width: 12,
                              height: 12,
                              child: CircularProgressIndicator(strokeWidth: 2, color: AppColors.cyan),
                            )
                          : const Icon(Icons.wifi, size: 14, color: AppColors.cyan),
                      backgroundColor: const Color(0xFF141414),
                      side: const BorderSide(color: AppColors.cyan, width: 0.8),
                      label: Text(
                        isDetectingLan
                            ? 'Wykrywanie w sieci...'
                            : (RoomSyncService.instance.detectedLanUrl != null
                                ? 'Lokalnie (${RoomSyncService.instance.detectedLanUrl!.replaceFirst("http://", "")})'
                                : 'Lokalnie Wi-Fi (Pobierz auto)'),
                        style: const TextStyle(color: AppColors.cyan, fontSize: 11, fontWeight: FontWeight.bold),
                      ),
                      onPressed: isDetectingLan
                          ? null
                          : () async {
                              setDialogState(() => isDetectingLan = true);
                              final detected = await RoomSyncService.instance.discoverLocalServerUrl();
                              if (!dialogCtx.mounted) return;
                              setDialogState(() {
                                isDetectingLan = false;
                                if (detected != null && detected.isNotEmpty) {
                                  serverController.text = detected;
                                }
                              });
                              if (detected != null && detected.isNotEmpty) {
                                ScaffoldMessenger.of(dialogCtx).showSnackBar(
                                  SnackBar(
                                    content: Text('Pobrano adres serwera w sieci Wi-Fi: $detected'),
                                    duration: const Duration(seconds: 2),
                                    backgroundColor: const Color(0xFF000000),
                                  ),
                                );
                              } else {
                                ScaffoldMessenger.of(dialogCtx).showSnackBar(
                                  const SnackBar(
                                    content: Text('Nie udało się automatycznie wykryć serwera. Upewnij się, że komputer z serwerem i telefon są w tej samej sieci Wi-Fi.'),
                                    duration: Duration(seconds: 3),
                                    backgroundColor: AppColors.danger,
                                  ),
                                );
                              }
                            },
                    ),
                  ],
                ),
                const SizedBox(height: 16),
                Container(
                  padding: const EdgeInsets.all(12),
                  decoration: BoxDecoration(
                    color: Colors.blueGrey.withValues(alpha: 0.15),
                    borderRadius: BorderRadius.circular(5),
                    border: Border.all(color: AppColors.textSecondary.withValues(alpha: 0.3)),
                  ),
                  child: const Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        children: [
                          Icon(Icons.language, color: AppColors.textSecondary, size: 16),
                          SizedBox(width: 6),
                          Text('Aplikacja w przeglądarce Web:', style: TextStyle(color: Colors.white, fontWeight: FontWeight.bold, fontSize: 12)),
                        ],
                      ),
                      SizedBox(height: 6),
                      SelectableText(
                        AppConfig.defaultServerUrl,
                        style: TextStyle(color: AppColors.cyan, fontSize: 13, fontWeight: FontWeight.bold),
                      ),
                      SizedBox(height: 4),
                      Text(
                        'Każda zmiana na telefonie lub w przeglądarce natychmiast synchronizuje się ze wszystkimi urządzeniami.',
                        style: TextStyle(color: Colors.white60, fontSize: 11),
                      ),
                    ],
                  ),
                ),
                if (RoomSyncService.instance.isAdmin) ...[
                  const SizedBox(height: 16),
                  Container(
                    padding: const EdgeInsets.all(12),
                    decoration: BoxDecoration(
                      color: AppColors.warning.withValues(alpha: 0.12),
                      borderRadius: BorderRadius.circular(5),
                      border: Border.all(color: AppColors.warning.withValues(alpha: 0.5)),
                    ),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      children: [
                        const Row(
                          children: [
                            Icon(Icons.login, color: AppColors.warning, size: 16),
                            SizedBox(width: 6),
                            Text('Tryb logowania (tylko admin)',
                                style: TextStyle(color: Colors.white, fontWeight: FontWeight.bold, fontSize: 12)),
                          ],
                        ),
                        const SizedBox(height: 10),
                        Wrap(
                          spacing: 6,
                          children: [
                            ChoiceChip(
                              label: const Text('Klasyczny', style: TextStyle(fontSize: 11)),
                              selected: loginMode == 'classic',
                              onSelected: (_) => setDialogState(() => loginMode = 'classic'),
                            ),
                            ChoiceChip(
                              label: const Text('Zakładki', style: TextStyle(fontSize: 11)),
                              selected: loginMode == 'tabbed',
                              onSelected: (_) => setDialogState(() => loginMode = 'tabbed'),
                            ),
                          ],
                        ),
                        TextField(
                          controller: guidePasswordController,
                          obscureText: true,
                          style: const TextStyle(color: Colors.white, fontSize: 12),
                          decoration: const InputDecoration(
                            filled: true,
                            fillColor: Colors.black,
                            hintText: 'Nowe hasło oprowadzających (zostaw puste, aby nie zmieniać)',
                            hintStyle: TextStyle(color: Colors.white30),
                            border: OutlineInputBorder(borderSide: BorderSide.none),
                          ),
                        ),
                        const SizedBox(height: 8),
                        TextField(
                          controller: operatorPasswordController,
                          obscureText: true,
                          style: const TextStyle(color: Colors.white, fontSize: 12),
                          decoration: const InputDecoration(
                            filled: true,
                            fillColor: Colors.black,
                            hintText: 'Nowe hasło operatorów (zostaw puste, aby nie zmieniać)',
                            hintStyle: TextStyle(color: Colors.white30),
                            border: OutlineInputBorder(borderSide: BorderSide.none),
                          ),
                        ),
                        const SizedBox(height: 8),
                        ElevatedButton.icon(
                          icon: const Icon(Icons.save, size: 16),
                          label: const Text('Zapisz ustawienia logowania'),
                          style: ElevatedButton.styleFrom(
                            backgroundColor: AppColors.warning,
                            foregroundColor: Colors.black,
                          ),
                          onPressed: savingSettings
                              ? null
                              : () async {
                                  setDialogState(() {
                                    savingSettings = true;
                                    settingsMessage = '';
                                  });
                                  final ok = await RoomSyncService.instance.updateAdminSettings(
                                    loginMode: loginMode,
                                    guidePassword: guidePasswordController.text.trim(),
                                    operatorPassword: operatorPasswordController.text.trim(),
                                  );
                                  if (!dialogCtx.mounted) return;
                                  setDialogState(() {
                                    savingSettings = false;
                                    settingsMessage = ok ? 'Zapisano.' : RoomSyncService.instance.lastErrorMessage;
                                  });
                                },
                        ),
                        if (settingsMessage.isNotEmpty)
                          Padding(
                            padding: const EdgeInsets.only(top: 6),
                            child: Text(settingsMessage,
                                style: const TextStyle(color: AppColors.success, fontSize: 11)),
                          ),
                      ],
                    ),
                  ),
                ],
              ],
            ),
          ),
          actions: [
            TextButton(
              onPressed: () async {
                setDialogState(() {
                  badgeText = 'Sprawdzanie...';
                  badgeColor = AppColors.warning;
                });
                await RoomSyncService.instance.setServerUrl(serverController.text);
                await onSettingsChanged();
                setDialogState(() {});
              },
              child: const Text('Testuj & Zapisz', style: TextStyle(color: AppColors.primary)),
            ),
            ElevatedButton.icon(
              icon: const Icon(Icons.sync, size: 16),
              label: const Text('Wymuś synchronizację'),
              style: ElevatedButton.styleFrom(
                backgroundColor: AppColors.primary,
                foregroundColor: AppColors.onPrimary,
              ),
              onPressed: () async {
                await RoomSyncService.instance.setServerUrl(serverController.text);
                await onSettingsChanged();
                if (ctx.mounted) Navigator.of(ctx).pop();
              },
            ),
          ],
        );
      },
    ),
  );
}
