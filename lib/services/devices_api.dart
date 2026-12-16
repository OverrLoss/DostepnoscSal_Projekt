import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;

import '../models/room_model.dart';

/// Klient API urządzeń (ESP) i zgodnościowych operacji sal.
class DevicesApi {
  DevicesApi({
    required this.buildUri,
    required this.headers,
    required this.setError,
    required this.isAdmin,
    required this.pairCodePattern,
  });

  final Uri Function(String path, [Map<String, String>? queryParams]) buildUri;
  final Map<String, String> Function([Map<String, String>? additional]) headers;
  final void Function(String message) setError;
  final bool Function() isAdmin;
  final RegExp pairCodePattern;

  Future<List<Map<String, dynamic>>> getDevices() async {
    if (!isAdmin()) return [];
    try {
      final uri = buildUri('/api/v1/admin/devices');
      final res = await http.get(uri, headers: headers()).timeout(const Duration(seconds: 4));
      if (res.statusCode == 200) {
        final list = json.decode(utf8.decode(res.bodyBytes)) as List<dynamic>;
        return list.map((e) => Map<String, dynamic>.from(e as Map)).toList();
      }
    } catch (e) {
      debugPrint('[SyncService] getDevices error: $e');
    }
    return [];
  }

  Future<Map<String, dynamic>?> registerDevice(String name, String roomId, {String deviceType = 'controller'}) async {
    if (!isAdmin()) return null;
    try {
      final uri = buildUri('/api/v1/admin/devices');
      final res = await http
          .post(
            uri,
            headers: headers(),
            body: json.encode({'name': name, 'room_id': roomId, 'device_type': deviceType}),
          )
          .timeout(const Duration(seconds: 5));

      if (res.statusCode == 201 || res.statusCode == 200) {
        return json.decode(utf8.decode(res.bodyBytes)) as Map<String, dynamic>;
      }
    } catch (_) {}
    return null;
  }

  Future<Map<String, dynamic>?> updateDevice(
    String deviceId, {
    String? name,
    String? roomId,
    bool? isActive,
    String? deviceType,
  }) async {
    if (!isAdmin()) return null;
    try {
      final uri = buildUri('/api/v1/admin/devices/$deviceId');
      final body = <String, dynamic>{};
      if (name != null) body['name'] = name;
      if (roomId != null) body['room_id'] = roomId;
      if (isActive != null) body['is_active'] = isActive;
      if (deviceType != null) body['device_type'] = deviceType;

      final res = await http
          .patch(
            uri,
            headers: headers(),
            body: json.encode(body),
          )
          .timeout(const Duration(seconds: 5));

      if (res.statusCode == 200) {
        return json.decode(utf8.decode(res.bodyBytes)) as Map<String, dynamic>;
      }
    } catch (_) {}
    return null;
  }

  Future<bool> deleteDevice(String deviceId) async {
    if (!isAdmin()) return false;
    try {
      final uri = buildUri('/api/v1/admin/devices/$deviceId');
      final res = await http.delete(uri, headers: headers()).timeout(const Duration(seconds: 5));
      return res.statusCode == 200;
    } catch (_) {}
    return false;
  }

  /// Identyfikuje urządzenie po krótkim kodzie (tylko administrator).
  Future<Map<String, dynamic>?> resolveDevice(String code) async {
    if (!isAdmin()) return null;
    final normalized = code.trim().toUpperCase();
    if (!pairCodePattern.hasMatch(normalized)) {
      setError('Kod musi mieć 6 znaków (cyfry 2-9 i litery bez I/O).');
      return null;
    }
    try {
      final uri = buildUri('/api/v1/admin/devices/resolve');
      final res = await http
          .post(uri, headers: headers(), body: json.encode({'code': normalized}))
          .timeout(const Duration(seconds: 5));
      if (res.statusCode == 200) {
        return json.decode(utf8.decode(res.bodyBytes)) as Map<String, dynamic>;
      }
      final err = json.decode(utf8.decode(res.bodyBytes));
      setError(err['error']?['message'] ?? 'Nie znaleziono urządzenia (${res.statusCode})');
    } catch (e) {
      setError('Błąd połączenia: $e');
    }
    return null;
  }

  Future<Map<String, dynamic>?> getDevice(String deviceId) async {
    if (!isAdmin()) return null;
    try {
      final uri = buildUri('/api/v1/admin/devices/$deviceId');
      final res = await http.get(uri, headers: headers()).timeout(const Duration(seconds: 5));
      if (res.statusCode == 200) {
        return json.decode(utf8.decode(res.bodyBytes)) as Map<String, dynamic>;
      }
    } catch (_) {}
    return null;
  }

  Future<List<Map<String, dynamic>>> getDeviceAudit(String deviceId) async {
    if (!isAdmin()) return [];
    try {
      final uri = buildUri('/api/v1/admin/devices/$deviceId/audit');
      final res = await http.get(uri, headers: headers()).timeout(const Duration(seconds: 5));
      if (res.statusCode == 200) {
        final list = json.decode(utf8.decode(res.bodyBytes)) as List<dynamic>;
        return list.map((e) => Map<String, dynamic>.from(e as Map)).toList();
      }
    } catch (_) {}
    return [];
  }

  /// Zwraca nowy token urządzenia — tylko raz, do wpisania w firmware.
  Future<String?> rotateDeviceToken(String deviceId) async {
    if (!isAdmin()) return null;
    try {
      final uri = buildUri('/api/v1/admin/devices/$deviceId/rotate-token');
      final res = await http.post(uri, headers: headers()).timeout(const Duration(seconds: 5));
      if (res.statusCode == 200) {
        final data = json.decode(utf8.decode(res.bodyBytes)) as Map<String, dynamic>;
        return data['token']?.toString();
      }
    } catch (_) {}
    return null;
  }

  /// Zwraca nowy krótki kod urządzenia — tylko raz.
  Future<String?> rotateDevicePairCode(String deviceId) async {
    if (!isAdmin()) return null;
    try {
      final uri = buildUri('/api/v1/admin/devices/$deviceId/rotate-pair-code');
      final res = await http.post(uri, headers: headers()).timeout(const Duration(seconds: 5));
      if (res.statusCode == 200) {
        final data = json.decode(utf8.decode(res.bodyBytes)) as Map<String, dynamic>;
        return data['pair_code']?.toString();
      }
    } catch (_) {}
    return null;
  }

  // Compatibility helpers
  Future<List<Map<String, dynamic>>> getPairingDevices() async {
    final devices = await getDevices();
    // Automatycznie zarejestrowane TV/kioski nie są sterownikami czekającymi
    // na przypisanie sali — nie mogą pojawiać się jako „ESP w trybie parowania".
    return devices.where((d) {
      final type = d['device_type']?.toString() ?? 'controller';
      final roomId = d['room_id']?.toString() ?? '';
      return type == 'controller' && roomId.isEmpty;
    }).toList();
  }

  Future<bool> assignDeviceToRoom(String deviceId, {int? roomId, String? roomNumber}) async {
    final targetRoom = roomNumber ?? roomId?.toString() ?? '';
    // If device exists, update its room assignment
    final updated = await updateDevice(deviceId, roomId: targetRoom);
    if (updated != null) return true;
    final dev = await registerDevice(deviceId, targetRoom);
    return dev != null;
  }

  Future<bool> resetRemoteRooms() async {
    return true;
  }

  Future<Room?> updateRemoteRoom(Room room) async {
    if (!isAdmin()) return room;
    try {
      final uri = buildUri('/api/v1/admin/rooms/${room.id?.toString() ?? room.number}');
      final res = await http
          .patch(
            uri,
            headers: headers(),
            body: json.encode({
              'name': room.name,
              'floor': room.floor,
              'category': room.category,
              'description': room.description,
              'capacity': room.capacity,
              'svg_id': room.svgId ?? '',
            }),
          )
          .timeout(const Duration(seconds: 5));
      if (res.statusCode == 200) return room;
    } catch (_) {}
    return null;
  }
}
