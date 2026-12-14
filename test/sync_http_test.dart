import 'package:flutter_test/flutter_test.dart';
import 'package:pw180088/services/sync_http.dart';

void main() {
  group('resolveApiBaseUrl', () {
    test('zwraca skonfigurowany adres bez końcowego ukośnika', () {
      expect(
        resolveApiBaseUrl(
          configuredUrl: 'https://sale.example.org/',
          fallbackUrl: 'https://fallback',
          isWeb: false,
          currentOrigin: '',
          currentScheme: 'https',
        ),
        'https://sale.example.org',
      );
    });

    test('pusty adres zastępuje fallbackiem (mobile)', () {
      expect(
        resolveApiBaseUrl(
          configuredUrl: '  ',
          fallbackUrl: 'https://fallback',
          isWeb: false,
          currentOrigin: '',
          currentScheme: 'https',
        ),
        'https://fallback',
      );
    });

    test('na Webie adres LAN jest zastępowany bieżącym originem', () {
      expect(
        resolveApiBaseUrl(
          configuredUrl: 'http://192.168.1.10:8081',
          fallbackUrl: 'https://fallback',
          isWeb: true,
          currentOrigin: 'https://sale.example.org',
          currentScheme: 'https',
        ),
        'https://sale.example.org',
      );
    });

    test('na Webie adres http jest zastępowany originem https', () {
      expect(
        resolveApiBaseUrl(
          configuredUrl: 'http://sale.example.org',
          fallbackUrl: 'https://fallback',
          isWeb: true,
          currentOrigin: 'https://sale.example.org',
          currentScheme: 'https',
        ),
        'https://sale.example.org',
      );
    });
  });

  group('buildApiUri', () {
    test('dodaje wiodący ukośnik i parametry zapytania', () {
      final uri = buildApiUri(
        baseUrl: 'https://sale.example.org',
        path: 'api/v1/rooms',
        queryParams: {'floor': 'Piętro'},
        isWeb: false,
        fallbackUrl: 'https://fallback',
      );
      expect(uri.toString(), 'https://sale.example.org/api/v1/rooms?floor=Pi%C4%99tro');
    });

    test('nie dubluje ukośnika i przekazuje ścieżkę bez parametrów', () {
      final uri = buildApiUri(
        baseUrl: 'https://sale.example.org',
        path: '/api/v1/health',
        isWeb: false,
        fallbackUrl: 'https://fallback',
      );
      expect(uri.path, '/api/v1/health');
    });
  });

  group('buildApiHeaders', () {
    test('zawiera JSON i token gdy zalogowany', () {
      final headers = buildApiHeaders(token: 'abc');
      expect(headers['Content-Type'], 'application/json');
      expect(headers['Accept'], 'application/json');
      expect(headers['Authorization'], 'Bearer abc');
    });

    test('bez tokenu nie dodaje Authorization i scala dodatkowe nagłówki', () {
      final headers = buildApiHeaders(additional: {'X-Test': '1'});
      expect(headers.containsKey('Authorization'), isFalse);
      expect(headers['X-Test'], '1');
    });
  });
}
