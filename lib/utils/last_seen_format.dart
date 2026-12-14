/// Skraca znacznik czasu ISO (UTC) do czytelnej postaci "RRRR-MM-DD GG:MM:SS".
String formatLastSeen(String lastSeen) {
  final normalized = lastSeen.replaceFirst('T', ' ');
  return normalized.length >= 19 ? normalized.substring(0, 19) : normalized;
}
