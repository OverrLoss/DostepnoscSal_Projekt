import 'package:flutter/foundation.dart';

/// Wyznacza bazowy adres API: respektuje skonfigurowany URL, a na Webie
/// odrzuca adresy lokalne/nieaktualne na rzecz bieżącego originu.
String resolveApiBaseUrl({
  required String configuredUrl,
  required String fallbackUrl,
  required bool isWeb,
  required String currentOrigin,
  required String currentScheme,
}) {
  var effectiveBase = configuredUrl.trim();
  if (isWeb) {
    if (effectiveBase.isEmpty ||
        effectiveBase == 'http://' ||
        effectiveBase == 'https://' ||
        effectiveBase.contains('192.168.') ||
        effectiveBase.contains('localhost') ||
        effectiveBase.contains('127.0.0.1') ||
        (currentScheme == 'https' && effectiveBase.startsWith('http://'))) {
      effectiveBase = (currentOrigin.isNotEmpty && currentOrigin != 'null') ? currentOrigin : fallbackUrl;
    }
  } else if (effectiveBase.isEmpty || effectiveBase == 'http://' || effectiveBase == 'https://') {
    effectiveBase = fallbackUrl;
  }
  if (effectiveBase.endsWith('/')) {
    effectiveBase = effectiveBase.substring(0, effectiveBase.length - 1);
  }
  return effectiveBase;
}

/// Buduje URI żądania API z opcjonalnymi parametrami zapytania.
Uri buildApiUri({
  required String baseUrl,
  required String path,
  Map<String, String>? queryParams,
  bool isWeb = kIsWeb,
  String? currentOrigin,
  String? currentScheme,
  String fallbackUrl = '',
}) {
  // Uri.base.origin rzuca wyjątkiem poza http(s) (np. w testach na file://),
  // więc sięgamy po niego tylko na Webie i tylko gdy nie podano wartości.
  var origin = currentOrigin ?? '';
  var scheme = currentScheme ?? '';
  if (isWeb) {
    origin = currentOrigin ?? Uri.base.origin;
    scheme = currentScheme ?? Uri.base.scheme;
  }
  final resolvedBase = resolveApiBaseUrl(
    configuredUrl: baseUrl,
    fallbackUrl: fallbackUrl,
    isWeb: isWeb,
    currentOrigin: origin,
    currentScheme: scheme,
  );
  final cleanPath = path.startsWith('/') ? path : '/$path';
  final parsed = Uri.parse('$resolvedBase$cleanPath');
  if (queryParams != null && queryParams.isNotEmpty) {
    return parsed.replace(queryParameters: queryParams);
  }
  return parsed;
}

/// Domyślne nagłówki API (JSON + opcjonalny token Bearer).
Map<String, String> buildApiHeaders({String? token, Map<String, String>? additional}) {
  final headers = <String, String>{
    'Content-Type': 'application/json',
    'Accept': 'application/json',
  };
  if (token != null && token.isNotEmpty) {
    headers['Authorization'] = 'Bearer $token';
  }
  if (additional != null) {
    headers.addAll(additional);
  }
  return headers;
}
