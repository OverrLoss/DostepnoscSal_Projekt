/// Odmiana rzeczownika po liczbie w języku polskim.
/// Przykład: pluralPl(3, 'wolna sala', 'wolne sale', 'wolnych sal').
String pluralPl(int n, String one, String few, String many) {
  if (n == 1) return one;
  final m10 = n % 10;
  final m100 = n % 100;
  if (m10 >= 2 && m10 <= 4 && (m100 < 12 || m100 > 14)) return few;
  return many;
}
