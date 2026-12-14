import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;

/// Klient API oprowadzających i wydarzeń; zależności wstrzykiwane z serwisu.
class GuideApi {
  GuideApi({
    required Uri Function(String path, [Map<String, String>? queryParams]) buildUri,
    required Map<String, String> Function([Map<String, String>? additional]) headers,
    required bool Function() isAdmin,
    required void Function(String message) setError,
  })  : _buildUri = buildUri,
        _headers = headers,
        _isAdmin = isAdmin,
        _setError = setError;

  final Uri Function(String path, [Map<String, String>? queryParams]) _buildUri;
  final Map<String, String> Function([Map<String, String>? additional]) _headers;
  final bool Function() _isAdmin;
  final void Function(String message) _setError;

  Future<Map<String, dynamic>?> _request(
    String path, {
    String method = 'GET',
    Map<String, dynamic>? body,
  }) async {
    try {
      final uri = _buildUri(path);
      final res = method == 'POST'
          ? await http.post(uri, headers: _headers(), body: json.encode(body ?? {})).timeout(const Duration(seconds: 6))
          : await http.get(uri, headers: _headers()).timeout(const Duration(seconds: 6));
      final data = json.decode(utf8.decode(res.bodyBytes));
      final map = data is Map<String, dynamic> ? data : Map<String, dynamic>.from(data as Map);
      if (res.statusCode == 200) return map;
      _setError(map['error']?['message'] ?? 'Błąd przydziału sali (${res.statusCode})');
      return null;
    } catch (e) {
      _setError('Nie można połączyć z serwerem przydziału: $e');
      return null;
    }
  }

  Future<Map<String, dynamic>?> fetchMyAssignment() => _request('/api/v1/guide/me');

  Future<Map<String, dynamic>?> assignGuideRoom({int groupSize = 1}) =>
      _request('/api/v1/guide/assign', method: 'POST', body: {'group_size': groupSize});

  Future<Map<String, dynamic>?> nextGuideRoom({int groupSize = 1}) =>
      _request('/api/v1/guide/next', method: 'POST', body: {'group_size': groupSize});

  Future<Map<String, dynamic>?> releaseGuideRoom() => _request('/api/v1/guide/release', method: 'POST');

  Future<List<Map<String, dynamic>>> fetchPublicEvents() async {
    try {
      final res = await http.get(_buildUri('/api/v1/public/events')).timeout(const Duration(seconds: 5));
      if (res.statusCode == 200) {
        final list = json.decode(utf8.decode(res.bodyBytes)) as List<dynamic>;
        return list.map((e) => Map<String, dynamic>.from(e as Map)).toList();
      }
    } catch (e) {
      debugPrint('[SyncService] public events error: $e');
    }
    return [];
  }

  Future<List<Map<String, dynamic>>> fetchAdminEvents() async {
    if (!_isAdmin()) return [];
    try {
      final res = await http
          .get(_buildUri('/api/v1/admin/events'), headers: _headers())
          .timeout(const Duration(seconds: 5));
      if (res.statusCode == 200) {
        final list = json.decode(utf8.decode(res.bodyBytes)) as List<dynamic>;
        return list.map((e) => Map<String, dynamic>.from(e as Map)).toList();
      }
    } catch (e) {
      debugPrint('[SyncService] admin events error: $e');
    }
    return [];
  }

  Future<bool> createGuideEvent({
    required String roomId,
    required String title,
    required DateTime startsAt,
    int durationMinutes = 15,
  }) async {
    try {
      final res = await http
          .post(
            _buildUri('/api/v1/admin/events'),
            headers: _headers(),
            body: json.encode({
              'room_id': roomId,
              'title': title,
              'starts_at': startsAt.toUtc().toIso8601String(),
              'duration_minutes': durationMinutes,
            }),
          )
          .timeout(const Duration(seconds: 6));
      return res.statusCode == 200;
    } catch (_) {
      return false;
    }
  }

  Future<bool> deleteGuideEvent(String id) async {
    try {
      final res = await http
          .delete(_buildUri('/api/v1/admin/events/$id'), headers: _headers())
          .timeout(const Duration(seconds: 5));
      return res.statusCode == 200;
    } catch (_) {
      return false;
    }
  }
}
