import 'dart:async';
import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:web_socket_channel/web_socket_channel.dart';

/// Opóźnienie kolejnej próby połączenia: 3, 6, 12 … maksymalnie 60 s.
int nextWsReconnectDelaySeconds(int failures) {
  final shift = failures > 5 ? 5 : failures;
  var seconds = 3 * (1 << shift);
  if (seconds > 60) seconds = 60;
  return seconds;
}

/// Klient WebSocket serwera sal: odbiór zdarzeń i automatyczne ponawianie.
/// Nie zna modeli — przekazuje dane przez callbacki, dzięki czemu da się go testować.
class RealtimeWebSocket {
  RealtimeWebSocket({
    required String Function() baseUrl,
    required void Function(Map<String, dynamic> data) onRoomUpdated,
    required void Function(DateTime time) onClockTick,
    required void Function(Map<String, dynamic> data) onDeviceUpdated,
    required void Function(Map<String, dynamic> data) onAppRefresh,
  })  : _baseUrl = baseUrl,
        _onRoomUpdated = onRoomUpdated,
        _onClockTick = onClockTick,
        _onDeviceUpdated = onDeviceUpdated,
        _onAppRefresh = onAppRefresh;

  final String Function() _baseUrl;
  final void Function(Map<String, dynamic> data) _onRoomUpdated;
  final void Function(DateTime time) _onClockTick;
  final void Function(Map<String, dynamic> data) _onDeviceUpdated;
  final void Function(Map<String, dynamic> data) _onAppRefresh;

  WebSocketChannel? _channel;
  StreamSubscription? _subscription;
  Timer? _reconnectTimer;
  int _failures = 0;
  bool _enabled = false;

  bool get isRunning => _enabled;

  void start() {
    _enabled = true;
    _connect();
  }

  void stop() {
    _enabled = false;
    _reconnectTimer?.cancel();
    _reconnectTimer = null;
    _subscription?.cancel();
    _subscription = null;
    _channel?.sink.close();
    _channel = null;
  }

  void _connect() {
    if (!_enabled) return;
    try {
      final base = _baseUrl();
      final wsBase = base.replaceFirst('https://', 'wss://').replaceFirst('http://', 'ws://');
      var wsUri = Uri.parse('$wsBase/api/v1/ws');
      // Dart nie zna domyślnych portów dla ws/wss (zwraca 0) — ustawiamy je jawnie.
      if (!wsUri.hasPort) {
        wsUri = wsUri.replace(port: wsUri.scheme == 'wss' ? 443 : 80);
      }
      debugPrint('[WS] Connecting to $wsUri');

      _subscription?.cancel();
      _channel = WebSocketChannel.connect(wsUri);
      _subscription = _channel!.stream.listen(
        (raw) {
          _failures = 0;
          try {
            final msg = json.decode(raw as String) as Map<String, dynamic>;
            final type = msg['type']?.toString() ?? '';
            final data = msg['data'];
            if (data is! Map<String, dynamic>) return;
            switch (type) {
              case 'room.updated':
                _onRoomUpdated(data);
              case 'clock.tick':
                final serverTime = DateTime.tryParse(data['time']?.toString() ?? '');
                if (serverTime != null) _onClockTick(serverTime.toLocal());
              case 'device.updated':
                _onDeviceUpdated(data);
              case 'app.force_refresh':
                _onAppRefresh(data);
              case 'ping':
                _channel?.sink.add(json.encode({'type': 'pong'}));
            }
          } catch (_) {}
        },
        onDone: () {
          debugPrint('[WS] Connection closed — reconnecting');
          _scheduleReconnect();
        },
        onError: (e) {
          debugPrint('[WS] Error: $e — reconnecting');
          _scheduleReconnect();
        },
        cancelOnError: true,
      );
    } catch (e) {
      debugPrint('[WS] Connect failed: $e — reconnecting');
      _scheduleReconnect();
    }
  }

  void _scheduleReconnect() {
    if (!_enabled) return;
    _channel = null;
    _reconnectTimer?.cancel();
    final seconds = nextWsReconnectDelaySeconds(_failures);
    _failures++;
    _reconnectTimer = Timer(Duration(seconds: seconds), _connect);
  }
}
