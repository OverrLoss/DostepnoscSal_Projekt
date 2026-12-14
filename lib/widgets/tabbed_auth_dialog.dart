import 'package:flutter/material.dart';

import '../models/room_model.dart';
import '../services/room_sync_service.dart';
import '../theme/app_theme.dart';

/// Logowanie w zakładkach (oprowadzający / operator / admin).
Future<void> showTabbedAuthDialog(
  BuildContext context, {
  required Map<String, dynamic> config,
  required List<Room> rooms,
  String? preselectedRoom,
  required Future<void> Function() onLoggedIn,
}) async {
  final sync = RoomSyncService.instance;
  final guidePassword = TextEditingController();
  final operatorPassword = TextEditingController();
  final adminLogin = TextEditingController();
  final adminPassword = TextEditingController();
  String tab = 'guide';
  String? selectedRoom = preselectedRoom;
  bool busy = false;
  String error = '';

  Future<void> finish() async {
    if (mounted) {
      setState(() {});
      await onLoggedIn();
    }
  }

  await showDialog(
    context: context,
    builder: (dialogCtx) => StatefulBuilder(
      builder: (ctx, setDialogState) {
        Future<void> doLogin(Future<bool> Function() action) async {
          setDialogState(() {
            busy = true;
            error = '';
          });
          final ok = await action();
          if (!ctx.mounted) return;
          setDialogState(() => busy = false);
          if (ok) {
            Navigator.of(ctx).pop();
            await finish();
          } else {
            setDialogState(() {
              error = sync.lastErrorMessage.isNotEmpty
                  ? sync.lastErrorMessage
                  : 'Niepoprawne dane logowania.';
            });
          }
        }

        return AlertDialog(
          backgroundColor: const Color(0xFF141414),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
          title: const Row(
            children: [
              Icon(Icons.login, color: AppColors.primary),
              SizedBox(width: 10),
              Text('Logowanie', style: TextStyle(color: Colors.white, fontSize: 17, fontWeight: FontWeight.bold)),
            ],
          ),
          content: SizedBox(
            width: 360,
            child: SingleChildScrollView(
              child: Column(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Row(
                    children: [
                      ChoiceChip(
                        label: const Text('Oprowadzający', style: TextStyle(fontSize: 11)),
                        selected: tab == 'guide',
                        onSelected: (_) => setDialogState(() => tab = 'guide'),
                      ),
                      const SizedBox(width: 6),
                      ChoiceChip(
                        label: const Text('Operator', style: TextStyle(fontSize: 11)),
                        selected: tab == 'operator',
                        onSelected: (_) => setDialogState(() => tab = 'operator'),
                      ),
                      const SizedBox(width: 6),
                      ChoiceChip(
                        label: const Text('Admin', style: TextStyle(fontSize: 11)),
                        selected: tab == 'admin',
                        onSelected: (_) => setDialogState(() => tab = 'admin'),
                      ),
                    ],
                  ),
                  const SizedBox(height: 16),
                  if (tab == 'guide') ...[
                    const Text('Podaj hasło oprowadzającego — otrzymasz numer i wolną salę.',
                        style: TextStyle(color: Colors.white70, fontSize: 12)),
                    const SizedBox(height: 10),
                    TextField(
                      controller: guidePassword,
                      obscureText: true,
                      style: const TextStyle(color: Colors.white),
                      decoration: const InputDecoration(
                        filled: true,
                        fillColor: Colors.black,
                        hintText: 'Hasło oprowadzającego',
                        hintStyle: TextStyle(color: Colors.white30),
                        prefixIcon: Icon(Icons.lock, color: Colors.white54),
                        border: OutlineInputBorder(borderSide: BorderSide.none),
                      ),
                    ),
                    const SizedBox(height: 14),
                    ElevatedButton(
                      style: ElevatedButton.styleFrom(backgroundColor: AppColors.primary, foregroundColor: Colors.black),
                      onPressed: busy ? null : () => doLogin(() => sync.roleLogin('guide', guidePassword.text.trim())),
                      child: const Text('Zaloguj się jako oprowadzający'),
                    ),
                  ] else if (tab == 'operator') ...[
                    const Text('Wybierz salę i podaj wspólne hasło operatorów.',
                        style: TextStyle(color: Colors.white70, fontSize: 12)),
                    const SizedBox(height: 10),
                    DropdownButton<String>(
                      value: selectedRoom,
                      hint: const Text('Wybierz salę', style: TextStyle(color: Colors.white54)),
                      dropdownColor: const Color(0xFF2A2A2A),
                      isExpanded: true,
                      style: const TextStyle(color: Colors.white),
                      items: rooms.map((r) => DropdownMenuItem<String>(value: r.number, child: Text(r.number))).toList(),
                      onChanged: (v) => setDialogState(() => selectedRoom = v),
                    ),
                    const SizedBox(height: 10),
                    TextField(
                      controller: operatorPassword,
                      obscureText: true,
                      style: const TextStyle(color: Colors.white),
                      decoration: const InputDecoration(
                        filled: true,
                        fillColor: Colors.black,
                        hintText: 'Hasło operatorów',
                        hintStyle: TextStyle(color: Colors.white30),
                        prefixIcon: Icon(Icons.lock, color: Colors.white54),
                        border: OutlineInputBorder(borderSide: BorderSide.none),
                      ),
                    ),
                    const SizedBox(height: 14),
                    ElevatedButton(
                      style: ElevatedButton.styleFrom(backgroundColor: AppColors.primary, foregroundColor: Colors.black),
                      onPressed: selectedRoom == null || busy
                          ? null
                          : () => doLogin(() => sync.roleLogin('operator', operatorPassword.text.trim(), roomId: selectedRoom)),
                      child: const Text('Zaloguj się jako operator'),
                    ),
                  ] else ...[
                    const Text('Podaj login i hasło administratora.',
                        style: TextStyle(color: Colors.white70, fontSize: 12)),
                    const SizedBox(height: 10),
                    TextField(
                      controller: adminLogin,
                      style: const TextStyle(color: Colors.white),
                      decoration: const InputDecoration(
                        filled: true,
                        fillColor: Colors.black,
                        hintText: 'Login',
                        hintStyle: TextStyle(color: Colors.white30),
                        border: OutlineInputBorder(borderSide: BorderSide.none),
                      ),
                    ),
                    const SizedBox(height: 10),
                    TextField(
                      controller: adminPassword,
                      obscureText: true,
                      style: const TextStyle(color: Colors.white),
                      decoration: const InputDecoration(
                        filled: true,
                        fillColor: Colors.black,
                        hintText: 'Hasło',
                        hintStyle: TextStyle(color: Colors.white30),
                        border: OutlineInputBorder(borderSide: BorderSide.none),
                      ),
                    ),
                    const SizedBox(height: 14),
                    ElevatedButton(
                      style: ElevatedButton.styleFrom(backgroundColor: AppColors.cyan, foregroundColor: Colors.black),
                      onPressed: busy ? null : () => doLogin(() => sync.login(adminLogin.text.trim(), adminPassword.text.trim())),
                      child: const Text('Zaloguj się jako admin'),
                    ),
                  ],
                  if (error.isNotEmpty) ...[
                    const SizedBox(height: 10),
                    Text(error, style: const TextStyle(color: AppColors.danger, fontSize: 12)),
                  ],
                ],
              ),
            ),
          ),
        );
      },
    ),
  );
}
