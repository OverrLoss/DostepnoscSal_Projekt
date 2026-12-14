import 'package:flutter/material.dart';

import '../models/room_model.dart';
import '../services/room_sync_service.dart';
import '../theme/app_theme.dart';
import 'tabbed_auth_dialog.dart';

/// Logowanie klasyczne (login/hasło lub szybkie profile) z przełączaniem na zakładki.
Future<void> showAuthDialog(
  BuildContext context, {
  String? preselectedRoom,
  required List<Room> rooms,
  required Future<void> Function() onAuthChanged,
}) async {
  final sync = RoomSyncService.instance;
  final dialogContext = context;
  final config = await sync.fetchLoginConfig();
  if (!context.mounted) return;
  if (config?['login_mode'] == 'tabbed') {
    await showTabbedAuthDialog(context, config: config!, rooms: rooms, preselectedRoom: preselectedRoom, onLoggedIn: onAuthChanged);
    return;
  }
  final usernameController = TextEditingController();
  final passwordController = TextEditingController();
  bool isLoading = false;
  String errorMsg = '';

  await showDialog(
    // ignore: use_build_context_synchronously
    context: dialogContext,
    builder: (dialogCtx) => StatefulBuilder(
      builder: (ctx, setDialogState) {
        final isLoggedIn = sync.isLoggedIn;
        final role = sync.userRole;
        final assignedRoom = sync.operatorRoomId;

        Future<void> quickLogin(String login, String pass) async {
          usernameController.text = login;
          passwordController.text = pass;
          setDialogState(() {
            isLoading = true;
            errorMsg = '';
          });
          final ok = await sync.login(login, pass);
          if (!ctx.mounted) return;
          setDialogState(() => isLoading = false);
          if (ok) {
            Navigator.of(ctx).pop();
            await onAuthChanged();
            if (context.mounted) {
              ScaffoldMessenger.of(context).showSnackBar(
                SnackBar(
                  content: Text('Zalogowano jako ${sync.userDisplayName} (${sync.userRole})'),
                  backgroundColor: AppColors.success,
                ),
              );
            }
          } else {
            setDialogState(() {
              errorMsg = sync.lastErrorMessage.isNotEmpty
                  ? sync.lastErrorMessage
                  : 'Niepoprawny login lub hasło.';
            });
          }
        }

        return AlertDialog(
          backgroundColor: const Color(0xFF141414),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
          title: Row(
            children: [
              Icon(
                isLoggedIn ? Icons.verified_user : Icons.lock_person,
                color: isLoggedIn ? AppColors.success : AppColors.primary,
              ),
              const SizedBox(width: 10),
              Text(
                isLoggedIn ? 'Konto operatora / admina' : 'Logowanie do systemu sal',
                style: const TextStyle(color: Colors.white, fontSize: 16, fontWeight: FontWeight.bold),
              ),
            ],
          ),
          content: SingleChildScrollView(
            child: SizedBox(
              width: 360,
              child: isLoggedIn
                  ? Column(
                      mainAxisSize: MainAxisSize.min,
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Container(
                          padding: const EdgeInsets.all(14),
                          decoration: BoxDecoration(
                            color: const Color(0xFF000000),
                            borderRadius: BorderRadius.circular(6),
                            border: Border.all(color: Colors.white12),
                          ),
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Row(
                                children: [
                                  const Text('Zalogowany:', style: TextStyle(color: Colors.white54, fontSize: 12)),
                                  const SizedBox(width: 8),
                                  Text(
                                    sync.userDisplayName,
                                    style: const TextStyle(color: Colors.white, fontWeight: FontWeight.bold, fontSize: 14),
                                  ),
                                ],
                              ),
                              const SizedBox(height: 6),
                              Row(
                                children: [
                                  const Text('Rola:', style: TextStyle(color: Colors.white54, fontSize: 12)),
                                  const SizedBox(width: 8),
                                  Container(
                                    padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
                                    decoration: BoxDecoration(
                                      color: role == 'admin' ? AppColors.cyan.withValues(alpha: 0.2) : AppColors.warning.withValues(alpha: 0.2),
                                      borderRadius: BorderRadius.circular(6),
                                    ),
                                    child: Text(
                                      role.toUpperCase(),
                                      style: TextStyle(
                                        color: role == 'admin' ? AppColors.cyan : AppColors.primary,
                                        fontSize: 11,
                                        fontWeight: FontWeight.bold,
                                      ),
                                    ),
                                  ),
                                ],
                              ),
                              const SizedBox(height: 6),
                              Row(
                                children: [
                                  const Text('Uprawnienie:', style: TextStyle(color: Colors.white54, fontSize: 12)),
                                  const SizedBox(width: 8),
                                  Expanded(
                                    child: Text(
                                      role == 'admin'
                                          ? 'Wszystkie sale i urządzenia'
                                          : 'Tylko sala $assignedRoom',
                                      style: const TextStyle(color: Colors.white70, fontSize: 12),
                                    ),
                                  ),
                                ],
                              ),
                            ],
                          ),
                        ),
                        const SizedBox(height: 16),
                        SizedBox(
                          width: double.infinity,
                          child: ElevatedButton.icon(
                            style: ElevatedButton.styleFrom(
                              backgroundColor: AppColors.danger.withValues(alpha: 0.2),
                              foregroundColor: AppColors.danger,
                              side: const BorderSide(color: AppColors.danger),
                              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(5)),
                            ),
                            icon: const Icon(Icons.logout, size: 18),
                            label: const Text('Wyloguj się'),
                            onPressed: () async {
                              await sync.logout();
                              if (ctx.mounted) Navigator.of(ctx).pop();
                              await onAuthChanged();
                              if (context.mounted) {
                                ScaffoldMessenger.of(context).showSnackBar(
                                  const SnackBar(
                                    content: Text('Wylogowano pomyślnie.'),
                                    backgroundColor: Color(0xFF141414),
                                  ),
                                );
                              }
                            },
                          ),
                        ),
                      ],
                    )
                  : Column(
                      mainAxisSize: MainAxisSize.min,
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Text(
                          'Zaloguj się, aby zarządzać statusem sal i czasem sesji:',
                          style: TextStyle(color: Colors.white70, fontSize: 13),
                        ),
                        const SizedBox(height: 14),
                        TextField(
                          controller: usernameController,
                          style: const TextStyle(color: Colors.white, fontSize: 14),
                          decoration: InputDecoration(
                            filled: true,
                            fillColor: const Color(0xFF000000),
                            hintText: 'Login (np. operator_104 lub admin)',
                            hintStyle: const TextStyle(color: Colors.white30),
                            prefixIcon: const Icon(Icons.person, color: Colors.white54, size: 20),
                            border: OutlineInputBorder(borderRadius: BorderRadius.circular(5), borderSide: BorderSide.none),
                            contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                          ),
                        ),
                        const SizedBox(height: 10),
                        TextField(
                          controller: passwordController,
                          obscureText: true,
                          style: const TextStyle(color: Colors.white, fontSize: 14),
                          decoration: InputDecoration(
                            filled: true,
                            fillColor: const Color(0xFF000000),
                            hintText: 'Hasło',
                            hintStyle: const TextStyle(color: Colors.white30),
                            prefixIcon: const Icon(Icons.lock, color: Colors.white54, size: 20),
                            border: OutlineInputBorder(borderRadius: BorderRadius.circular(5), borderSide: BorderSide.none),
                            contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                          ),
                        ),
                        if (errorMsg.isNotEmpty) ...[
                          const SizedBox(height: 10),
                          Text(
                            errorMsg,
                            style: const TextStyle(color: AppColors.danger, fontSize: 12),
                          ),
                        ],
                        const SizedBox(height: 16),
                        const Text(
                          'Szybkie profile testowe (1 kliknięcie):',
                          style: TextStyle(color: Colors.white54, fontSize: 11, fontWeight: FontWeight.bold),
                        ),
                        const SizedBox(height: 8),
                        Wrap(
                          spacing: 6,
                          runSpacing: 6,
                          children: [
                            ActionChip(
                              avatar: const Icon(Icons.admin_panel_settings, size: 14, color: AppColors.cyan),
                              backgroundColor: const Color(0xFF000000),
                              side: const BorderSide(color: AppColors.cyan, width: 0.8),
                              label: const Text('Admin', style: TextStyle(color: AppColors.cyan, fontSize: 11)),
                              onPressed: isLoading ? null : () => quickLogin('admin', 'admin123'),
                            ),
                            ActionChip(
                              avatar: const Icon(Icons.badge, size: 14, color: AppColors.primary),
                              backgroundColor: const Color(0xFF000000),
                              side: const BorderSide(color: AppColors.primary, width: 0.8),
                              label: const Text('Aula 103_104', style: TextStyle(color: AppColors.primary, fontSize: 11)),
                              onPressed: isLoading ? null : () => quickLogin('operator_104', 'operator123'),
                            ),
                            ActionChip(
                              avatar: const Icon(Icons.badge, size: 14, color: AppColors.primary),
                              backgroundColor: const Color(0xFF000000),
                              side: const BorderSide(color: AppColors.primary, width: 0.8),
                              label: const Text('Aula 111', style: TextStyle(color: AppColors.primary, fontSize: 11)),
                              onPressed: isLoading ? null : () => quickLogin('operator_aula111', 'operator123'),
                            ),
                            ActionChip(
                              avatar: const Icon(Icons.badge, size: 14, color: AppColors.primary),
                              backgroundColor: const Color(0xFF000000),
                              side: const BorderSide(color: AppColors.primary, width: 0.8),
                              label: const Text('Garaż', style: TextStyle(color: AppColors.primary, fontSize: 11)),
                              onPressed: isLoading ? null : () => quickLogin('operator_garaz', 'operator123'),
                            ),
                          ],
                        ),
                        const SizedBox(height: 18),
                        SizedBox(
                          width: double.infinity,
                          child: ElevatedButton(
                            style: ElevatedButton.styleFrom(
                              backgroundColor: AppColors.primary,
                              foregroundColor: AppColors.onPrimary,
                              padding: const EdgeInsets.symmetric(vertical: 12),
                              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(5)),
                            ),
                            onPressed: isLoading
                                ? null
                                : () async {
                                    setDialogState(() {
                                      isLoading = true;
                                      errorMsg = '';
                                    });
                                    final ok = await sync.login(
                                      usernameController.text.trim(),
                                      passwordController.text.trim(),
                                    );
                                    if (!ctx.mounted) return;
                                    setDialogState(() => isLoading = false);
                                    if (ok) {
                                      Navigator.of(ctx).pop();
                                      await onAuthChanged();
                                      if (context.mounted) {
                                        ScaffoldMessenger.of(context).showSnackBar(
                                          SnackBar(
                                            content: Text('Zalogowano pomyślnie jako ${sync.userDisplayName} (${sync.userRole})'),
                                            backgroundColor: Colors.green,
                                          ),
                                        );
                                      }
                                    } else {
                                      setDialogState(() {
                                        errorMsg = sync.lastErrorMessage.isNotEmpty
                                            ? sync.lastErrorMessage
                                            : 'Niepoprawny login lub hasło.';
                                      });
                                    }
                                  },
                            child: isLoading
                                ? const SizedBox(
                                    width: 18,
                                    height: 18,
                                    child: CircularProgressIndicator(strokeWidth: 2, color: AppColors.onPrimary),
                                  )
                                : const Text('Zaloguj się', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 14)),
                          ),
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
        );
      },
    ),
  );
}
