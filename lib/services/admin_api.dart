import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;

/// Klient API administracyjnego: użytkownicy i ustawienia systemowe.
class AdminApi {
  AdminApi({
    required this.buildUri,
    required this.headers,
    required this.isAdmin,
    required this.setError,
  });

  final Uri Function(String path, [Map<String, String>? queryParams]) buildUri;
  final Map<String, String> Function([Map<String, String>? additional]) headers;
  final bool Function() isAdmin;
  final void Function(String message) setError;

  Future<List<Map<String, dynamic>>> fetchUsers() async {
    if (!isAdmin()) return [];
    try {
      final res = await http.get(buildUri('/api/v1/admin/users'), headers: headers()).timeout(const Duration(seconds: 5));
      if (res.statusCode == 200) {
        final list = json.decode(utf8.decode(res.bodyBytes)) as List<dynamic>;
        return list.map((e) => Map<String, dynamic>.from(e as Map)).toList();
      }
    } catch (e) {
      debugPrint('[SyncService] fetchUsers error: $e');
    }
    return [];
  }

  Future<bool> createRemoteUser({
    required String username,
    required String password,
    required String displayName,
    required String role,
    String? roomId,
  }) async {
    if (!isAdmin()) return false;
    try {
      final res = await http
          .post(
            buildUri('/api/v1/admin/users'),
            headers: headers(),
            body: json.encode({
              'username': username.trim(),
              'password': password,
              'display_name': displayName.trim(),
              'role': role,
              'room_id': roomId,
            }),
          )
          .timeout(const Duration(seconds: 6));
      return res.statusCode == 200;
    } catch (e) {
      setError('Nie udało się utworzyć użytkownika: $e');
      return false;
    }
  }

  Future<bool> updateRemoteUser(
    String userId, {
    String? displayName,
    String? role,
    String? roomId,
    bool? isActive,
    String? password,
  }) async {
    if (!isAdmin()) return false;
    final body = <String, dynamic>{
      // ignore: use_null_aware_elements
      if (displayName != null) 'display_name': displayName,
      // ignore: use_null_aware_elements
      if (role != null) 'role': role,
      // ignore: use_null_aware_elements
      if (roomId != null) 'room_id': roomId,
      // ignore: use_null_aware_elements
      if (isActive != null) 'is_active': isActive,
      // ignore: use_null_aware_elements
      if (password != null && password.isNotEmpty) 'password': password,
    };
    try {
      final res = await http
          .patch(buildUri('/api/v1/admin/users/$userId'), headers: headers(), body: json.encode(body))
          .timeout(const Duration(seconds: 6));
      return res.statusCode == 200;
    } catch (e) {
      setError('Nie udało się zapisać użytkownika: $e');
      return false;
    }
  }

  Future<bool> resetRemoteUserPassword(String userId, String password) async {
    if (!isAdmin()) return false;
    try {
      final res = await http
          .post(
            buildUri('/api/v1/admin/users/$userId/password-reset'),
            headers: headers(),
            body: json.encode({'new_password': password}),
          )
          .timeout(const Duration(seconds: 6));
      return res.statusCode == 200;
    } catch (e) {
      setError('Nie udało się zresetować hasła: $e');
      return false;
    }
  }

  Future<Map<String, dynamic>?> getAdminSettings() async {
    try {
      final res =
          await http.get(buildUri('/api/v1/admin/settings'), headers: headers()).timeout(const Duration(seconds: 5));
      if (res.statusCode == 200) {
        final data = json.decode(utf8.decode(res.bodyBytes));
        return data is Map<String, dynamic> ? data : Map<String, dynamic>.from(data as Map);
      }
    } catch (e) {
      debugPrint('[SyncService] admin settings error: $e');
    }
    return null;
  }

  Future<bool> updateAdminSettings({
    String? loginMode,
    String? guidePassword,
    String? operatorPassword,
    bool? guideAssignmentsEnabled,
  }) async {
    final body = <String, dynamic>{
      // ignore: use_null_aware_elements
      if (loginMode != null) 'login_mode': loginMode,
      // ignore: use_null_aware_elements
      'guide_password': (guidePassword != null && guidePassword.isNotEmpty) ? guidePassword : null,
      // ignore: use_null_aware_elements
      'operator_password': (operatorPassword != null && operatorPassword.isNotEmpty) ? operatorPassword : null,
      // ignore: use_null_aware_elements
      if (guideAssignmentsEnabled != null) 'guide_assignments_enabled': guideAssignmentsEnabled,
    };
    try {
      final res = await http
          .patch(buildUri('/api/v1/admin/settings'), headers: headers(), body: json.encode(body))
          .timeout(const Duration(seconds: 6));
      if (res.statusCode == 200) return true;
      final err = json.decode(utf8.decode(res.bodyBytes));
      setError(err['error']?['message'] ?? 'Błąd zapisu ustawień (${res.statusCode})');
      return false;
    } catch (e) {
      setError('Nie można zapisać ustawień: $e');
      return false;
    }
  }
}
