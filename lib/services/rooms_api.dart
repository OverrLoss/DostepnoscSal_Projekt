import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;

import '../models/room_model.dart';
import 'room_sync_service.dart' show SyncConnectionState;

/// Klient API sal: odczyt, statusy, blokady, geometria mapy i kolejność.
class RoomsApi {
  RoomsApi({
    required this.buildUri,
    required this.headers,
    required this.setError,
    required this.setStatus,
    required this.touchSync,
    required this.isAdmin,
    required this.isLoggedIn,
  });

  final Uri Function(String path, [Map<String, String>? queryParams]) buildUri;
  final Map<String, String> Function([Map<String, String>? additional]) headers;
  final void Function(int statusCode, String message, [dynamic errorBody]) setError;
  final void Function(SyncConnectionState state) setStatus;
  final void Function() touchSync;
  final bool Function() isAdmin;
  final bool Function() isLoggedIn;

  Future<List<Room>?> fetchRemoteRooms({
    String? floor,
    String? searchQuery,
    bool? onlyAvailable,
    bool? onlyOccupied,
  }) async {
    try {
      final params = <String, String>{};
      if (floor != null && floor.isNotEmpty && floor != 'Wszystkie') {
        params['floor'] = floor;
      }

      final uri = buildUri('/api/v1/public/rooms', params.isNotEmpty ? params : null);
      final res = await http.get(uri, headers: headers()).timeout(const Duration(seconds: 5));

      if (res.statusCode == 200) {
        final decoded = json.decode(utf8.decode(res.bodyBytes));
        if (decoded is! List) {
          setStatus(SyncConnectionState.error);
          setError(res.statusCode, 'Nieprawidłowa odpowiedź serwera', null);
          return null;
        }

        var rooms = decoded.map((item) {
          final map = item is Map<String, dynamic>
              ? item
              : Map<String, dynamic>.from(item as Map);
          return Room.fromMap(map);
        }).toList();

        setStatus(SyncConnectionState.connected);
        touchSync();
        setError(200, '', null);

        if (onlyAvailable == true) {
          rooms = rooms.where((r) => r.isAvailable).toList();
        } else if (onlyOccupied == true) {
          rooms = rooms.where((r) => !r.isAvailable).toList();
        }

        if (searchQuery != null && searchQuery.trim().isNotEmpty) {
          final q = searchQuery.trim().toLowerCase();
          rooms = rooms.where((r) =>
              r.number.toLowerCase().contains(q) ||
              r.name.toLowerCase().contains(q) ||
              r.description.toLowerCase().contains(q) ||
              r.category.toLowerCase().contains(q)).toList();
        }

        return rooms;
      } else {
        setStatus(SyncConnectionState.error);
        setError(res.statusCode, 'Błąd serwera (${res.statusCode})', null);
        return null;
      }
    } catch (e) {
      debugPrint('[SyncService] fetchRemoteRooms error: $e');
      setStatus(SyncConnectionState.offline);
      setError(0, e.toString(), null);
      return null;
    }
  }

  Future<Room?> fetchRemoteRoom(String roomId) async {
    try {
      final uri = buildUri('/api/v1/public/rooms/$roomId');
      final res = await http.get(uri, headers: headers()).timeout(const Duration(seconds: 4));
      if (res.statusCode == 200) {
        final decoded = json.decode(utf8.decode(res.bodyBytes));
        if (decoded is Map) {
          final map = decoded is Map<String, dynamic>
              ? decoded
              : Map<String, dynamic>.from(decoded);
          final roomData = map['room'] is Map
              ? (map['room'] is Map<String, dynamic>
                  ? map['room'] as Map<String, dynamic>
                  : Map<String, dynamic>.from(map['room'] as Map))
              : map;
          return Room.fromMap(roomData);
        }
      }
    } catch (_) {}
    return null;
  }

  // --- ROOM STATUS MUTATION ---

  Future<Room?> changeRoomStatus(String roomId, String targetStatus, {String? occupantName, bool isBreak = false}) async {
    try {
      final uri = buildUri('/api/v1/rooms/$roomId/status');
      final res = await http
          .patch(
            uri,
            headers: headers(),
            body: json.encode({
              'status': targetStatus,
              'is_break': isBreak,
              if (targetStatus == 'occupied' && occupantName != null && occupantName.trim().isNotEmpty)
                'occupant_name': occupantName.trim(),
            }),
          )
          .timeout(const Duration(seconds: 5));

      if (res.statusCode == 200) {
        touchSync();
        return await fetchRemoteRoom(roomId);
      } else {
        final err = json.decode(utf8.decode(res.bodyBytes));
        setError(res.statusCode, err['error']?['message'] ?? 'Błąd zmiany statusu (${res.statusCode})', err);
        return null;
      }
    } catch (e) {
      setError(0, 'Błąd połączenia: $e', null);
      return null;
    }
  }

  /// Zmienia nazwę osoby przy zajętej sali (po zmianie własnej nazwy).
  Future<bool> changeRoomOccupant(String roomId, String? occupantName) async {
    try {
      final uri = buildUri('/api/v1/rooms/$roomId/occupant');
      final res = await http
          .patch(
            uri,
            headers: headers(),
            body: json.encode({'occupant_name': occupantName}),
          )
          .timeout(const Duration(seconds: 5));
      return res.statusCode == 200;
    } catch (_) {
      return false;
    }
  }

  Future<Room?> toggleRemoteAvailability(String roomNumber, bool currentAvailable, {String? occupantName}) async {
    final nextStatus = currentAvailable ? 'occupied' : 'free';
    return await changeRoomStatus(roomNumber, nextStatus, occupantName: occupantName);
  }

  /// Blokady opcji sali (tylko admin). Zwraca zaktualizowaną salę lub null.
  Future<Room?> setRoomLocks(String roomId, {
    bool? lockStatus,
    bool? lockInfo,
    bool? lockLayout,
  }) async {
    try {
      final uri = buildUri('/api/v1/admin/rooms/$roomId/locks');
      final body = <String, dynamic>{};
      if (lockStatus != null) body['lock_status'] = lockStatus;
      if (lockInfo != null) body['lock_info'] = lockInfo;
      if (lockLayout != null) body['lock_layout'] = lockLayout;
      final res = await http.patch(
        uri,
        headers: headers(),
        body: json.encode(body),
      ).timeout(const Duration(seconds: 5));
      if (res.statusCode == 200) {
        final data = json.decode(utf8.decode(res.bodyBytes)) as Map<String, dynamic>;
        return Room.fromMap({
          'number': roomId,
          'id': roomId,
          'lock_status': data['lock_status'],
          'lock_info': data['lock_info'],
          'lock_layout': data['lock_layout'],
        });
      }
      setError(res.statusCode, 'Błąd zmiany blokad (${res.statusCode})', null);
    } catch (e) {
      setError(0, 'Błąd połączenia: $e', null);
    }
    return null;
  }

  Future<Room?> setRoomAlertLimit(String roomId, int limitSeconds) async {
    try {
      final uri = buildUri('/api/v1/rooms/$roomId/alert-limit');
      final res = await http
          .post(
            uri,
            headers: headers(),
            body: json.encode({
              'alert_limit_seconds': limitSeconds,
              'limit_seconds': limitSeconds,
            }),
          )
          .timeout(const Duration(seconds: 5));
      if (res.statusCode == 200) {
        touchSync();
        return await fetchRemoteRoom(roomId);
      }
      setError(res.statusCode, 'Błąd zmiany limitu alertu (${res.statusCode})', null);
      return null;
    } catch (e) {
      setError(0, 'Błąd połączenia: $e', null);
      return null;
    }
  }

  // --- ADMIN ROOM ACTIONS ---

  Future<Room?> updateRoomPosition(String roomId, double posX, double posY) async {
    if (!isLoggedIn()) return null;
    try {
      final uri = buildUri('/api/v1/admin/rooms/$roomId/position');
      final res = await http
          .post(
            uri,
            headers: headers(),
            body: json.encode({'posX': posX, 'posY': posY}),
          )
          .timeout(const Duration(seconds: 5));

      if (res.statusCode == 200) {
        final data = json.decode(utf8.decode(res.bodyBytes));
        if (data['room'] != null) {
          return Room.fromMap(data['room'] as Map<String, dynamic>);
        }
      }
    } catch (e) {
      debugPrint('[SyncService] updateRoomPosition error: $e');
    }
    return null;
  }

  Future<Room?> updateRoomLayout(String roomId, double scale, double angle) async {
    if (!isLoggedIn()) return null;
    try {
      final uri = buildUri('/api/v1/admin/rooms/$roomId/layout');
      final res = await http
          .post(
            uri,
            headers: headers(),
            body: json.encode({'scale': scale, 'angle': angle}),
          )
          .timeout(const Duration(seconds: 5));

      if (res.statusCode == 200) {
        final data = json.decode(utf8.decode(res.bodyBytes));
        if (data['room'] != null) {
          return Room.fromMap(Map<String, dynamic>.from(data['room'] as Map));
        }
      }
    } catch (e) {
      debugPrint('[SyncService] updateRoomLayout error: $e');
    }
    return null;
  }

  Future<Room?> updateRoomPath(String roomId, String path) async {
    if (!isLoggedIn()) return null;
    try {
      final uri = buildUri('/api/v1/admin/rooms/$roomId/path');
      final res = await http
          .post(uri, headers: headers(), body: json.encode({'path': path}))
          .timeout(const Duration(seconds: 5));
      if (res.statusCode == 200) {
        final data = json.decode(utf8.decode(res.bodyBytes));
        if (data['room'] != null) {
          return Room.fromMap(Map<String, dynamic>.from(data['room'] as Map));
        }
      }
    } catch (e) {
      debugPrint('[SyncService] updateRoomPath error: $e');
    }
    return null;
  }

  Future<List<Room>?> resetPositions({String? floor}) async {
    if (!isLoggedIn()) return null;
    try {
      final uri = buildUri('/api/v1/admin/rooms/reset-positions');
      final res = await http
          .post(
            uri,
            headers: headers(),
            body: json.encode({'floor': floor}),
          )
          .timeout(const Duration(seconds: 5));

      if (res.statusCode == 200) {
        final data = json.decode(utf8.decode(res.bodyBytes));
        if (data['rooms'] != null) {
          final List<dynamic> list = data['rooms'];
          return list.map((item) => Room.fromMap(item as Map<String, dynamic>)).toList();
        }
      }
    } catch (_) {}
    return null;
  }

  Future<List<Room>?> resetDefaultRooms() async {
    if (!isAdmin()) return null;
    try {
      final uri = buildUri('/api/v1/admin/rooms/reset-defaults');
      final res = await http.post(uri, headers: headers()).timeout(const Duration(seconds: 5));
      if (res.statusCode == 200) {
        final data = json.decode(utf8.decode(res.bodyBytes));
        if (data['rooms'] != null) {
          final List<dynamic> list = data['rooms'];
          return list.map((item) => Room.fromMap(item as Map<String, dynamic>)).toList();
        }
      }
    } catch (_) {}
    return null;
  }

  Future<List<Room>?> updateRoomSortOrder(List<String> roomIds) async {
    if (!isLoggedIn()) return null;
    try {
      final uri = buildUri('/api/v1/admin/rooms/reorder');
      final res = await http
          .post(
            uri,
            headers: headers(),
            body: json.encode({'roomIds': roomIds}),
          )
          .timeout(const Duration(seconds: 5));

      if (res.statusCode == 200) {
        final data = json.decode(utf8.decode(res.bodyBytes));
        if (data['rooms'] != null) {
          final List<dynamic> list = data['rooms'];
          return list.map((item) => Room.fromMap(item as Map<String, dynamic>)).toList();
        }
      }
    } catch (_) {}
    return null;
  }

  Future<Room?> createRemoteRoom(Room room) async {
    if (!isAdmin()) return null;
    try {
      final uri = buildUri('/api/v1/admin/rooms');
      final res = await http
          .post(
            uri,
            headers: headers(),
            body: json.encode(room.toJson()),
          )
          .timeout(const Duration(seconds: 5));

      if (res.statusCode == 200 || res.statusCode == 201) {
        return room;
      }
    } catch (_) {}
    return null;
  }

  Future<bool> deleteRemoteRoom(String roomId) async {
    if (!isAdmin()) return false;
    try {
      final uri = buildUri('/api/v1/admin/rooms/$roomId');
      final res = await http.delete(uri, headers: headers()).timeout(const Duration(seconds: 5));
      return res.statusCode == 200;
    } catch (_) {
      return false;
    }
  }

  // --- HARDWARE CONTROLLERS (ESP8266) ---
}
