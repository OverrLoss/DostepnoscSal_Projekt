import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';

import '../services/app_update_service.dart';
import '../services/room_sync_service.dart';
import '../theme/app_theme.dart';
import 'diagnostics_dialog.dart';
import 'esp_devices_dialog.dart';
import 'user_management_dialog.dart';

/// Górny pasek ekranu: tytuł, rola użytkownika i menu akcji administracyjnych.
class RoomAppBar extends StatelessWidget implements PreferredSizeWidget {
  const RoomAppBar({
    super.key,
    required this.onShowAuth,
    required this.onShowDeviceCode,
    required this.onEditNick,
    required this.onShowSyncSettings,
    required this.onShowGuideEvents,
    required this.onDownloadApk,
    required this.onDownloadIos,
    required this.onResetDefaultRooms,
    required this.onSetAllFloorAvailability,
    required this.onOpenTv,
    required this.onOpenAdminDevices,
    required this.onForceRefresh,
  });

  final VoidCallback onShowAuth;
  final VoidCallback onShowDeviceCode;
  final VoidCallback onEditNick;
  final VoidCallback onShowSyncSettings;
  final VoidCallback onShowGuideEvents;
  final VoidCallback onDownloadApk;
  final VoidCallback onDownloadIos;
  final VoidCallback onResetDefaultRooms;
  final void Function(bool isAvailable) onSetAllFloorAvailability;
  final VoidCallback onOpenTv;
  final VoidCallback onOpenAdminDevices;
  final VoidCallback onForceRefresh;

  @override
  Size get preferredSize => const Size.fromHeight(kToolbarHeight);

  @override
  Widget build(BuildContext context) {
    return AppBar(
      backgroundColor: Colors.transparent,
      elevation: 0,
      title: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Text(
            'Dostępność sal',
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: TextStyle(
              fontWeight: FontWeight.w700,
              letterSpacing: -0.2,
              color: AppColors.textPrimary,
              fontSize: 18,
            ),
          ),
          const Text(
            'Politechnika Rzeszowska, wersja 1.3.36',
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: TextStyle(color: AppColors.textSecondary, fontSize: 11),
          ),
        ],
      ),
      actions: [
        // Auth Role Indicator & Login Button
        ValueListenableBuilder<Map<String, dynamic>?>(
          valueListenable: RoomSyncService.instance.authNotifier,
          builder: (context, user, _) {
            final isLoggedIn = RoomSyncService.instance.isLoggedIn;
            final isAdmin = RoomSyncService.instance.isAdmin;
            final isOperator = RoomSyncService.instance.isOperator;
            final opRoom = RoomSyncService.instance.operatorRoomId;

            Color chipColor = const Color(0xFF000000);
            Color textColor = Colors.white70;
            IconData icon = Icons.person_outline;
            String label = 'Gość';

            if (isAdmin) {
              chipColor = AppColors.cyan.withValues(alpha: 0.2);
              textColor = AppColors.cyan;
              icon = Icons.admin_panel_settings;
              label = 'Admin';
            } else if (isOperator) {
              chipColor = AppColors.warning.withValues(alpha: 0.2);
              textColor = AppColors.warning;
              icon = Icons.badge_outlined;
              label = 'Op. $opRoom';
            } else if (isLoggedIn) {
              chipColor = Colors.blue.withValues(alpha: 0.2);
              textColor = AppColors.primary;
              icon = Icons.account_circle_outlined;
              label = 'Konto';
            }

            return Padding(
              padding: const EdgeInsets.symmetric(vertical: 10, horizontal: 4),
              child: InkWell(
                borderRadius: BorderRadius.circular(8),
                onTap: onShowAuth,
                child: Container(
                  padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                  decoration: BoxDecoration(
                    color: chipColor,
                    borderRadius: BorderRadius.circular(8),
                    border: Border.all(color: textColor.withValues(alpha: 0.5)),
                  ),
                  child: Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Icon(icon, size: 14, color: textColor),
                      const SizedBox(width: 4),
                      Text(
                        label,
                        style: TextStyle(
                          color: textColor,
                          fontSize: 11,
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            );
          },
        ),
        ValueListenableBuilder<SyncConnectionState>(
          valueListenable: RoomSyncService.instance.connectionNotifier,
          builder: (context, state, _) {
            Color dotColor;
            String tooltip;
            switch (state) {
              case SyncConnectionState.connected:
                dotColor = AppColors.success;
                tooltip = 'Synchronizacja aktywna (Online)';
                break;
              case SyncConnectionState.connecting:
                dotColor = AppColors.warning;
                tooltip = 'Łączenie z serwerem...';
                break;
              case SyncConnectionState.offline:
              case SyncConnectionState.error:
                dotColor = AppColors.danger;
                tooltip = 'Tryb lokalny (Offline)';
                break;
            }
            return IconButton(
              tooltip: tooltip,
              icon: Stack(
                clipBehavior: Clip.none,
                children: [
                  const Icon(Icons.cloud_sync, color: Colors.white70),
                  Positioned(
                    right: -2,
                    top: -2,
                    child: Container(
                      width: 9,
                      height: 9,
                      decoration: BoxDecoration(
                        color: dotColor,
                        shape: BoxShape.circle,
                        boxShadow: [
                          BoxShadow(
                            color: dotColor.withValues(alpha: 0.6),
                            blurRadius: 4,
                            spreadRadius: 1,
                          ),
                        ],
                      ),
                    ),
                  ),
                ],
              ),
              onPressed: onShowSyncSettings,
            );
          },
        ),
        PopupMenuButton<String>(
          icon: const Icon(Icons.more_vert, color: Colors.white70),
          color: const Color(0xFF2A2A2A),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(6)),
          onSelected: (val) {
            if (val == 'my_nick') {
              onEditNick();
            } else if (val == 'sync_settings') {
              onShowSyncSettings();
            } else if (val == 'device_code') {
              onShowDeviceCode();
            } else if (val == 'tv_dashboard') {
              onOpenTv();
            } else if (val == 'device_dashboard') {
              onOpenAdminDevices();
            } else if (val == 'esp_devices') {
              EspDevicesDialog.show(context);
            } else if (val == 'check_updates') {
              AppUpdateService.instance.checkForUpdate(context, showUpToDate: true);
            } else if (val == 'download') {
              onDownloadApk();
            } else if (val == 'download_ios') {
              onDownloadIos();
            } else if (val == 'diagnostics') {
              DiagnosticsDialog.show(context);
            } else if (val == 'guide_events') {
              onShowGuideEvents();
            } else if (val == 'users_admin') {
              showUserManagementDialog(context);
            } else if (val == 'force_refresh') {
              onForceRefresh();
            } else if (val == 'free_all') {
              onSetAllFloorAvailability(true);
            } else if (val == 'occupy_all') {
              onSetAllFloorAvailability(false);
            } else if (val == 'reset') {
              onResetDefaultRooms();
            }
          },
          itemBuilder: (ctx) => [
            const PopupMenuItem(
              value: 'my_nick',
              child: Row(
                children: [
                  Icon(Icons.person_outline, color: AppColors.textSecondary, size: 18),
                  SizedBox(width: 10),
                  Text('Ustaw nazwę', style: TextStyle(color: Colors.white)),
                ],
              ),
            ),
            const PopupMenuItem(
              value: 'sync_settings',
              child: Row(
                children: [
                  Icon(Icons.cloud_sync, color: AppColors.textSecondary, size: 18),
                  SizedBox(width: 10),
                  Text('Synchronizacja i ustawienia', style: TextStyle(color: Colors.white)),
                ],
              ),
            ),
            const PopupMenuItem(
              value: 'device_code',
              child: Row(
                children: [
                  Icon(Icons.badge_outlined, color: AppColors.cyan, size: 18),
                  SizedBox(width: 10),
                  Text('Kod tego urządzenia', style: TextStyle(color: Colors.white)),
                ],
              ),
            ),
            const PopupMenuDivider(),
            const PopupMenuItem(
              value: 'tv_dashboard',
              child: Row(
                children: [
                  Icon(Icons.tv_rounded, color: AppColors.cyan, size: 18),
                  SizedBox(width: 10),
                  Text('Tryb TV / Kiosk (Wszystkie piętra)', style: TextStyle(color: Colors.white, fontWeight: FontWeight.bold)),
                ],
              ),
            ),
            const PopupMenuItem(
              value: 'esp_devices',
              child: Row(
                children: [
                  Icon(Icons.memory, color: AppColors.cyan, size: 18),
                  SizedBox(width: 10),
                  Text('Sterowniki ESP (ESP8266 & ESP32)', style: TextStyle(color: Colors.white, fontWeight: FontWeight.bold)),
                ],
              ),
            ),
            const PopupMenuItem(
              value: 'check_updates',
              child: Row(
                children: [
                  Icon(Icons.system_update_rounded, color: AppColors.warning, size: 18),
                  SizedBox(width: 10),
                  Text('Sprawdź aktualizacje', style: TextStyle(color: Colors.white)),
                ],
              ),
            ),
            if (kIsWeb)
              const PopupMenuItem(
                value: 'download',
                child: Row(
                  children: [
                    Icon(Icons.android, color: AppColors.success, size: 18),
                    SizedBox(width: 10),
                    Text('Pobierz aplikację na Androida (.apk)', style: TextStyle(color: Colors.white)),
                  ],
                ),
              ),
            if (kIsWeb)
              const PopupMenuItem(
                value: 'download_ios',
                child: Row(
                  children: [
                    Icon(Icons.apple, color: AppColors.success, size: 18),
                    SizedBox(width: 10),
                    Text('Pobierz aplikację na iOS', style: TextStyle(color: Colors.white)),
                  ],
                ),
              ),
            const PopupMenuItem(
              value: 'diagnostics',
              child: Row(
                children: [
                  Icon(Icons.analytics_outlined, color: AppColors.textSecondary, size: 18),
                  SizedBox(width: 10),
                  Text('Diagnostyka serwisowa', style: TextStyle(color: Colors.white)),
                ],
              ),
            ),
            if (RoomSyncService.instance.isAdmin) ...[
              const PopupMenuDivider(),
              const PopupMenuItem(
                value: 'device_dashboard',
                child: Row(
                  children: [
                    Icon(Icons.admin_panel_settings, color: AppColors.primary, size: 18),
                    SizedBox(width: 10),
                    Text('Terminal administratora (po kodzie urządzenia)', style: TextStyle(color: Colors.white)),
                  ],
                ),
              ),
              const PopupMenuItem(
                value: 'guide_events',
                child: Row(
                  children: [
                    Icon(Icons.event_note, color: AppColors.warning, size: 18),
                    SizedBox(width: 10),
                    Text('Wydarzenia dla oprowadzających', style: TextStyle(color: Colors.white)),
                  ],
                ),
              ),
              const PopupMenuItem(
                value: 'users_admin',
                child: Row(
                  children: [
                    Icon(Icons.group, color: AppColors.cyan, size: 18),
                    SizedBox(width: 10),
                    Text('Użytkownicy i role', style: TextStyle(color: Colors.white)),
                  ],
                ),
              ),
              const PopupMenuItem(
                value: 'force_refresh',
                child: Row(
                  children: [
                    Icon(Icons.system_update_alt, color: AppColors.warning, size: 18),
                    SizedBox(width: 10),
                    Text('Wymuś odświeżenie aplikacji', style: TextStyle(color: Colors.white)),
                  ],
                ),
              ),
              const PopupMenuItem(
                value: 'free_all',
              child: Row(
                children: [
                  Icon(Icons.check_circle_outline, color: AppColors.success, size: 18),
                  SizedBox(width: 10),
                  Text('Zwolnij wszystkie na tym piętrze', style: TextStyle(color: Colors.white)),
                ],
              ),
              ),
              const PopupMenuItem(
                value: 'occupy_all',
                child: Row(
                  children: [
                    Icon(Icons.cancel_outlined, color: AppColors.danger, size: 18),
                    SizedBox(width: 10),
                    Text('Zajmij wszystkie na tym piętrze', style: TextStyle(color: Colors.white)),
                  ],
                ),
              ),
            const PopupMenuDivider(),
            const PopupMenuItem(
              value: 'reset',
              child: Row(
                children: [
                  Icon(Icons.restore, color: AppColors.warning, size: 18),
                  SizedBox(width: 10),
                  Text('Przywróć domyślne sale PRz', style: TextStyle(color: Colors.white)),
                ],
              ),
            ),
            ],
          ],
        ),
      ],
    );
  }
}
