import 'package:flutter/material.dart';
import '../models/room_model.dart';
import '../services/room_database_helper.dart';
import '../services/room_sync_service.dart';
import '../theme/app_theme.dart';

Future<void> showUserManagementDialog(BuildContext context) async {
  final sync = RoomSyncService.instance;
  if (!sync.isAdmin) return;

  final dialogContext = context;
  List<Map<String, dynamic>> users = await sync.fetchUsers();
  List<Room> rooms = await RoomDatabaseHelper.instance.getRooms();

  await showDialog(
    // ignore: use_build_context_synchronously
    context: dialogContext,
    builder: (dialogCtx) => StatefulBuilder(
      builder: (ctx, setDialogState) {
        Future<void> reload() async {
          users = await sync.fetchUsers();
          rooms = await RoomDatabaseHelper.instance.getRooms();
          if (ctx.mounted) setDialogState(() {});
        }

        Future<void> editUser(Map<String, dynamic> user) async {
          final nameCtrl = TextEditingController(text: user['display_name']?.toString() ?? '');
          final passCtrl = TextEditingController();
          String role = user['role']?.toString() ?? 'operator';
          String? roomId = user['room_id']?.toString();
          bool active = user['is_active'] == 1 || user['is_active'] == true;

          await showDialog(
            context: ctx,
            builder: (editCtx) => StatefulBuilder(
              builder: (editCtx2, setEditState) => AlertDialog(
                backgroundColor: const Color(0xFF141414),
                title: Text('Edycja: ${user['username']}',
                    style: const TextStyle(color: Colors.white, fontSize: 16)),
                content: SizedBox(
                  width: 360,
                  child: SingleChildScrollView(
                    child: Column(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        TextField(
                          controller: nameCtrl,
                          style: const TextStyle(color: Colors.white),
                          decoration: const InputDecoration(
                            filled: true,
                            fillColor: Colors.black,
                            hintText: 'Nazwa wyświetlana',
                            hintStyle: TextStyle(color: Colors.white30),
                            border: OutlineInputBorder(borderSide: BorderSide.none),
                          ),
                        ),
                        const SizedBox(height: 8),
                        DropdownButton<String>(
                          value: role,
                          dropdownColor: const Color(0xFF2A2A2A),
                          isExpanded: true,
                          style: const TextStyle(color: Colors.white),
                          items: const [
                            DropdownMenuItem(value: 'admin', child: Text('admin')),
                            DropdownMenuItem(value: 'operator', child: Text('operator')),
                            DropdownMenuItem(value: 'guide', child: Text('guide')),
                          ],
                          onChanged: (v) => setEditState(() => role = v ?? role),
                        ),
                        const SizedBox(height: 8),
                        DropdownButton<String>(
                          value: roomId,
                          hint: const Text('Wybierz salę', style: TextStyle(color: Colors.white54)),
                          dropdownColor: const Color(0xFF2A2A2A),
                          isExpanded: true,
                          style: const TextStyle(color: Colors.white),
                          items: rooms.map((r) => DropdownMenuItem<String>(value: r.number, child: Text(r.number))).toList(),
                          onChanged: (v) => setEditState(() => roomId = v),
                        ),
                        const SizedBox(height: 8),
                        SwitchListTile(
                          title: const Text('Aktywne konto', style: TextStyle(color: Colors.white, fontSize: 13)),
                          value: active,
                          onChanged: (v) => setEditState(() => active = v),
                        ),
                        TextField(
                          controller: passCtrl,
                          obscureText: true,
                          style: const TextStyle(color: Colors.white),
                          decoration: const InputDecoration(
                            filled: true,
                            fillColor: Colors.black,
                            hintText: 'Nowe hasło (opcjonalne)',
                            hintStyle: TextStyle(color: Colors.white30),
                            border: OutlineInputBorder(borderSide: BorderSide.none),
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
                actions: [
                  TextButton(onPressed: () => Navigator.of(editCtx).pop(), child: const Text('Anuluj')),
                  ElevatedButton(
                    onPressed: () async {
                      final ok = await sync.updateRemoteUser(
                        user['id'].toString(),
                        displayName: nameCtrl.text.trim(),
                        role: role,
                        roomId: roomId,
                        isActive: active,
                        password: passCtrl.text.trim().isEmpty ? null : passCtrl.text.trim(),
                      );
                      if (editCtx.mounted) Navigator.of(editCtx).pop();
                      if (ok) await reload();
                    },
                    child: const Text('Zapisz'),
                  ),
                ],
              ),
            ),
          );
        }

        Future<void> createUser() async {
          final usernameCtrl = TextEditingController();
          final displayCtrl = TextEditingController();
          final passCtrl = TextEditingController();
          String role = 'guide';
          String? roomId;

          await showDialog(
            context: ctx,
            builder: (createCtx) => StatefulBuilder(
              builder: (createCtx2, setCreateState) => AlertDialog(
                backgroundColor: const Color(0xFF141414),
                title: const Text('Nowy użytkownik', style: TextStyle(color: Colors.white, fontSize: 16)),
                content: SizedBox(
                  width: 360,
                  child: SingleChildScrollView(
                    child: Column(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        TextField(
                          controller: usernameCtrl,
                          style: const TextStyle(color: Colors.white),
                          decoration: const InputDecoration(
                            filled: true,
                            fillColor: Colors.black,
                            hintText: 'Login',
                            hintStyle: TextStyle(color: Colors.white30),
                            border: OutlineInputBorder(borderSide: BorderSide.none),
                          ),
                        ),
                        const SizedBox(height: 8),
                        TextField(
                          controller: displayCtrl,
                          style: const TextStyle(color: Colors.white),
                          decoration: const InputDecoration(
                            filled: true,
                            fillColor: Colors.black,
                            hintText: 'Nazwa wyświetlana',
                            hintStyle: TextStyle(color: Colors.white30),
                            border: OutlineInputBorder(borderSide: BorderSide.none),
                          ),
                        ),
                        const SizedBox(height: 8),
                        TextField(
                          controller: passCtrl,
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
                        const SizedBox(height: 8),
                        DropdownButton<String>(
                          value: role,
                          dropdownColor: const Color(0xFF2A2A2A),
                          isExpanded: true,
                          style: const TextStyle(color: Colors.white),
                          items: const [
                            DropdownMenuItem(value: 'admin', child: Text('admin')),
                            DropdownMenuItem(value: 'operator', child: Text('operator')),
                            DropdownMenuItem(value: 'guide', child: Text('guide')),
                          ],
                          onChanged: (v) => setCreateState(() => role = v ?? role),
                        ),
                        const SizedBox(height: 8),
                        DropdownButton<String>(
                          value: roomId,
                          hint: const Text('Sala (operator)', style: TextStyle(color: Colors.white54)),
                          dropdownColor: const Color(0xFF2A2A2A),
                          isExpanded: true,
                          style: const TextStyle(color: Colors.white),
                          items: rooms.map((r) => DropdownMenuItem<String>(value: r.number, child: Text(r.number))).toList(),
                          onChanged: (v) => setCreateState(() => roomId = v),
                        ),
                      ],
                    ),
                  ),
                ),
                actions: [
                  TextButton(onPressed: () => Navigator.of(createCtx).pop(), child: const Text('Anuluj')),
                  ElevatedButton(
                    onPressed: () async {
                      final ok = await sync.createRemoteUser(
                        username: usernameCtrl.text.trim(),
                        password: passCtrl.text.trim(),
                        displayName: displayCtrl.text.trim(),
                        role: role,
                        roomId: role == 'operator' ? roomId : null,
                      );
                      if (createCtx.mounted) Navigator.of(createCtx).pop();
                      if (ok) await reload();
                      if (ctx.mounted) {
                        ScaffoldMessenger.of(ctx).showSnackBar(
                          SnackBar(
                            content: Text(ok ? 'Użytkownik utworzony.' : (sync.lastErrorMessage.isNotEmpty ? sync.lastErrorMessage : 'Błąd tworzenia.')),
                            backgroundColor: ok ? AppColors.success : AppColors.danger,
                          ),
                        );
                      }
                    },
                    child: const Text('Utwórz'),
                  ),
                ],
              ),
            ),
          );
        }

        return AlertDialog(
          backgroundColor: const Color(0xFF141414),
          title: const Text('Zarządzanie użytkownikami', style: TextStyle(color: Colors.white, fontSize: 17)),
          content: SizedBox(
            width: 420,
            height: 420,
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Align(
                  alignment: Alignment.centerRight,
                  child: ElevatedButton.icon(
                    icon: const Icon(Icons.person_add, size: 16),
                    label: const Text('Dodaj użytkownika'),
                    onPressed: createUser,
                  ),
                ),
                const SizedBox(height: 10),
                Expanded(
                  child: ListView.builder(
                    itemCount: users.length,
                    itemBuilder: (ctx2, index) {
                      final u = users[index];
                      return ListTile(
                        title: Text('${u['display_name']} (${u['username']})',
                            style: const TextStyle(color: Colors.white, fontSize: 13)),
                        subtitle: Text(
                          '${u['role']} · ${u['room_id'] ?? 'brak sali'} · ${u['is_active'] == 1 ? 'aktywny' : 'nieaktywny'}',
                          style: const TextStyle(color: Colors.white54, fontSize: 11),
                        ),
                        trailing: IconButton(
                          icon: const Icon(Icons.edit, color: AppColors.cyan, size: 18),
                          onPressed: () => editUser(u),
                        ),
                      );
                    },
                  ),
                ),
              ],
            ),
          ),
          actions: [
            TextButton(onPressed: () => Navigator.of(dialogCtx).pop(), child: const Text('Zamknij')),
          ],
        );
      },
    ),
  );
}
