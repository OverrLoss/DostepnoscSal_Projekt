import 'dart:async';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import '../services/room_sync_service.dart';
import '../theme/app_theme.dart';

class GuideScreen extends StatefulWidget {
  const GuideScreen({super.key, required this.onLogout});

  final VoidCallback onLogout;

  @override
  State<GuideScreen> createState() => _GuideScreenState();
}

class _GuideScreenState extends State<GuideScreen> with WidgetsBindingObserver {
  Map<String, dynamic>? _assignment;
  List<Map<String, dynamic>> _events = [];
  final TextEditingController _groupSizeController = TextEditingController(text: '1');
  Timer? _clockTimer;
  Timer? _refreshTimer;
  StreamSubscription? _roomUpdatesSub;
  DateTime _tick = DateTime.now();
  bool _loading = true;
  bool _busy = false;
  String? _error;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _refresh();
    _clockTimer = Timer.periodic(const Duration(seconds: 1), (_) {
      if (mounted) setState(() => _tick = DateTime.now());
    });
    _refreshTimer = Timer.periodic(const Duration(seconds: 10), (_) {
      if (mounted) _refresh();
    });
    _roomUpdatesSub = RoomSyncService.instance.roomUpdatedStream.listen((_) {
      if (mounted) _refresh();
    });
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _clockTimer?.cancel();
    _refreshTimer?.cancel();
    _roomUpdatesSub?.cancel();
    _groupSizeController.dispose();
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed && mounted) _refresh();
  }

  Future<void> _refresh() async {
    final data = await RoomSyncService.instance.fetchMyAssignment();
    final events = await RoomSyncService.instance.fetchPublicEvents();
    if (!mounted) return;
    setState(() {
      _assignment = data?['assignment'] as Map<String, dynamic>?;
      _events = events;
      _loading = false;
    });
  }

  int get _groupSize {
    final v = int.tryParse(_groupSizeController.text.trim());
    if (v == null || v < 1) return 1;
    return v;
  }

  String? get _groupSizeError {
    final text = _groupSizeController.text.trim();
    if (text.isEmpty) return null;
    final v = int.tryParse(text);
    if (v == null || v < 1) return 'Podaj liczbę osób większą od 0';
    return null;
  }

  int _elapsedSeconds(String startedAt) {
    final started = DateTime.tryParse(startedAt);
    if (started == null) return 0;
    return _tick.difference(started).inSeconds.clamp(0, 1 << 30);
  }

  String _formatDuration(int seconds) {
    final h = seconds ~/ 3600;
    final m = (seconds % 3600) ~/ 60;
    final s = seconds % 60;
    if (h > 0) return '${h}h ${m.toString().padLeft(2, '0')}:${s.toString().padLeft(2, '0')}';
    return '${m.toString().padLeft(2, '0')}:${s.toString().padLeft(2, '0')}';
  }

  Future<void> _act(Future<Map<String, dynamic>?> Function() action) async {
    setState(() {
      _busy = true;
      _error = null;
    });
    final data = await action();
    if (!mounted) return;
    setState(() {
      _busy = false;
      _assignment = data?['assignment'] as Map<String, dynamic>?;
      if (data == null) _error = RoomSyncService.instance.lastErrorMessage;
    });
  }

  Future<void> _logout({bool newGuide = false}) async {
    final sync = RoomSyncService.instance;
    await sync.logout();
    if (newGuide) await sync.clearGuideIdentity();
    if (!mounted) return;
    widget.onLogout();
  }

  @override
  Widget build(BuildContext context) {
    final sync = RoomSyncService.instance;
    final room = _assignment?['room'] as Map<String, dynamic>?;
    final session = _assignment?['session'] as Map<String, dynamic>?;

    return Scaffold(
      backgroundColor: Colors.transparent,
      body: SafeArea(
        child: Padding(
          padding: const EdgeInsets.all(20),
          child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Row(
              children: [
                const Icon(Icons.tour, color: AppColors.primary, size: 26),
                const SizedBox(width: 10),
                Expanded(
                  child: Text(
                    sync.userDisplayName,
                    style: const TextStyle(color: Colors.white, fontSize: 20, fontWeight: FontWeight.bold),
                  ),
                ),
                IconButton(
                  tooltip: 'Wyloguj',
                  icon: const Icon(Icons.logout, color: Colors.white70),
                  onPressed: () => _logout(),
                ),
              ],
            ),
            const SizedBox(height: 12),
            if (_events.isNotEmpty)
              Container(
                margin: const EdgeInsets.only(bottom: 10),
                padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                decoration: BoxDecoration(
                  color: AppColors.warning.withValues(alpha: 0.12),
                  borderRadius: BorderRadius.circular(6),
                  border: Border.all(color: AppColors.warning.withValues(alpha: 0.5)),
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: _events.take(2).map((e) {
                    final start = DateTime.tryParse(e['starts_at']?.toString() ?? '')?.toLocal();
                    final time = start == null ? '' : '${start.hour.toString().padLeft(2, '0')}:${start.minute.toString().padLeft(2, '0')}';
                    return Text(
                      '$time · ${e['title']} → ${e['room_name']}',
                      style: const TextStyle(color: AppColors.warning, fontSize: 12),
                    );
                  }).toList(),
                ),
              ),
            TextField(
              controller: _groupSizeController,
              keyboardType: TextInputType.number,
              inputFormatters: [FilteringTextInputFormatter.digitsOnly],
              style: const TextStyle(color: Colors.white, fontSize: 14),
              decoration: InputDecoration(
                filled: true,
                fillColor: const Color(0xFF141414),
                hintText: 'Liczba osób w grupie (bez Ciebie)',
                hintStyle: const TextStyle(color: Colors.white30),
                prefixIcon: const Icon(Icons.groups, color: Colors.white54),
                errorText: _groupSizeError,
                border: const OutlineInputBorder(borderSide: BorderSide.none),
              ),
            ),
            const SizedBox(height: 12),
            Expanded(
              child: Center(
                child: _loading
                    ? const CircularProgressIndicator(color: AppColors.primary)
                    : room == null
                        ? Column(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              const Icon(Icons.meeting_room_outlined, color: Colors.white38, size: 56),
                              const SizedBox(height: 16),
                              const Text(
                                'Brak przypisanej sali',
                                style: TextStyle(color: Colors.white70, fontSize: 16),
                              ),
                              const SizedBox(height: 8),
                              SizedBox(
                                width: 240,
                                child: ElevatedButton.icon(
                                  style: ElevatedButton.styleFrom(
                                    backgroundColor: AppColors.primary,
                                    foregroundColor: Colors.black,
                                  ),
                                  icon: const Icon(Icons.search),
                                  label: const Text('Znajdź wolną salę'),
                                  onPressed: (_busy || _groupSizeError != null) ? null : () => _act(() => sync.assignGuideRoom(groupSize: _groupSize)),
                                ),
                              ),
                            ],
                          )
                        : Container(
                            padding: const EdgeInsets.all(24),
                            decoration: BoxDecoration(
                              color: const Color(0xFF141414),
                              borderRadius: BorderRadius.circular(12),
                              border: Border.all(color: AppColors.primary.withValues(alpha: 0.6)),
                            ),
                            child: Column(
                              mainAxisSize: MainAxisSize.min,
                              children: [
                                const Text('TWOJA SALA', style: TextStyle(color: Colors.white54, fontSize: 12, letterSpacing: 1.2)),
                                const SizedBox(height: 8),
                                Text(
                                  room['name']?.toString() ?? room['id']?.toString() ?? '—',
                                  textAlign: TextAlign.center,
                                  style: const TextStyle(color: Colors.white, fontSize: 32, fontWeight: FontWeight.bold),
                                ),
                                const SizedBox(height: 6),
                                Text(
                                  '${room['floor'] ?? ''} · ${room['location'] ?? ''}',
                                  style: const TextStyle(color: Colors.white54, fontSize: 13),
                                ),
                                if (session != null && session['started_at'] != null)
                                  Padding(
                                    padding: const EdgeInsets.only(top: 12),
                                    child: Text(
                                      'Czas: ${_formatDuration(_elapsedSeconds(session['started_at'] as String))}'
                                      ' · grupa: ${session['group_size'] ?? _groupSize} osób',
                                      style: const TextStyle(color: AppColors.warning, fontSize: 13),
                                    ),
                                  ),
                                const SizedBox(height: 24),
                                SizedBox(
                                  width: double.infinity,
                                  child: ElevatedButton.icon(
                                    style: ElevatedButton.styleFrom(
                                      backgroundColor: AppColors.success,
                                      foregroundColor: Colors.black,
                                    ),
                                    icon: const Icon(Icons.arrow_forward),
                                    label: const Text('Następna sala'),
                                    onPressed: (_busy || _groupSizeError != null) ? null : () => _act(() => sync.nextGuideRoom(groupSize: _groupSize)),
                                  ),
                                ),
                                const SizedBox(height: 10),
                                SizedBox(
                                  width: double.infinity,
                                  child: OutlinedButton.icon(
                                    style: OutlinedButton.styleFrom(
                                      foregroundColor: AppColors.danger,
                                      side: const BorderSide(color: AppColors.danger),
                                    ),
                                    icon: const Icon(Icons.stop_circle_outlined),
                                    label: const Text('Zakończ'),
                                    onPressed: _busy ? null : () => _act(sync.releaseGuideRoom),
                                  ),
                                ),
                              ],
                            ),
                          ),
              ),
            ),
            if (_error != null)
              Padding(
                padding: const EdgeInsets.only(bottom: 10),
                child: Text(_error!, style: const TextStyle(color: AppColors.danger, fontSize: 12)),
              ),
            OutlinedButton.icon(
              icon: const Icon(Icons.person_add_alt_1, size: 16),
              label: const Text('Nowy oprowadzający (nowy numer)'),
              style: OutlinedButton.styleFrom(foregroundColor: Colors.white70),
              onPressed: _busy ? null : () => _logout(newGuide: true),
            ),
          ],
        ),
      ),
    ),
  );
  }
}
