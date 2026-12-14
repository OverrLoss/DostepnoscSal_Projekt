import 'dart:ui';

final RegExp _numRe = RegExp(r'-?\d+(?:\.\d+)?');

/// Wierzchołki pogrupowane według podścieżek (M...Z), żeby edycja nie scalała dziur.
List<List<Offset>> svgSubpaths(String d) {
  return d.split('M').where((s) => s.trim().isNotEmpty).map((sub) {
    final nums = _numRe.allMatches(sub).map((m) => double.parse(m.group(0)!)).toList();
    final pts = <Offset>[];
    for (var i = 0; i + 1 < nums.length; i += 2) {
      pts.add(Offset(nums[i], nums[i + 1]));
    }
    return pts;
  }).toList();
}

/// Składa podścieżki z powrotem w ścieżkę SVG (M...L...Z na każdą podścieżkę).
String subpathsToPath(List<List<Offset>> subs) {
  final b = StringBuffer();
  for (final pts in subs) {
    if (pts.isEmpty) continue;
    b.write('M');
    for (final p in pts) {
      b.write('${p.dx.toStringAsFixed(1)} ${p.dy.toStringAsFixed(1)}L');
    }
    b.write('Z');
  }
  return b.toString().replaceAll('LZ', 'Z');
}
