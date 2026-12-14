import 'package:flutter/material.dart';

import 'floor0_plan.dart';
import 'floor1_plan.dart';

class BuildingOutlinePainter extends CustomPainter {
  final String floor;

  BuildingOutlinePainter({required this.floor});

  @override
  void paint(Canvas canvas, Size size) {
    // Siatka punktów jak na rysunku technicznym
    final dotPaint = Paint()..color = Colors.white.withValues(alpha: 0.06);
    for (double x = 10; x < size.width; x += 20) {
      for (double y = 10; y < size.height; y += 20) {
        canvas.drawRect(Rect.fromLTWH(x, y, 1, 1), dotPaint);
      }
    }

    final wallPaint = Paint()
      ..color = Colors.white.withValues(alpha: 0.32)
      ..style = PaintingStyle.stroke
      ..strokeWidth = 1.5
      ..strokeJoin = StrokeJoin.miter;

    if (floor == 'Piętro') {
      final roomPaint = Paint()
        ..color = Colors.white.withValues(alpha: 0.22)
        ..style = PaintingStyle.stroke
        ..strokeWidth = 0.8;
      for (final d in floor1Rooms.values) {
        canvas.drawPath(floor1Path(d), roomPaint);
      }
      canvas.drawPath(floor1Path(floor1Outline), wallPaint);
    } else if (floor == 'Parter') {
      final roomPaint = Paint()
        ..color = Colors.white.withValues(alpha: 0.22)
        ..style = PaintingStyle.stroke
        ..strokeWidth = 0.8;
      for (final d in floor0Rooms.values) {
        canvas.drawPath(floor1Path(d), roomPaint);
      }
      canvas.drawPath(floor1Path(floor0Outline), wallPaint);
    } else {
      // Underground garage grid outline
      canvas.drawRect(Rect.fromLTWH(30, 110, 300, 300), wallPaint);

      final gridPaint = Paint()
        ..color = Colors.white10
        ..style = PaintingStyle.stroke
        ..strokeWidth = 1.0;

      for (double y = 140; y < 400; y += 40) {
        canvas.drawLine(Offset(30, y), Offset(330, y), gridPaint);
      }
    }
  }

  @override
  bool shouldRepaint(covariant BuildingOutlinePainter oldDelegate) {
    return oldDelegate.floor != floor;
  }
}

class PathStrokePainter extends CustomPainter {
  final Path path;

  PathStrokePainter(this.path);

  @override
  void paint(Canvas canvas, Size size) {
    canvas.drawPath(
      path,
      Paint()
        ..color = const Color(0xFFFF3B30)
        ..style = PaintingStyle.stroke
        ..strokeWidth = 2.5,
    );
  }

  @override
  bool shouldRepaint(covariant PathStrokePainter old) => old.path != path;
}

class PathClipper extends CustomClipper<Path> {
  final Path path;
  PathClipper(this.path);

  @override
  Path getClip(Size size) => path;

  @override
  bool shouldReclip(covariant PathClipper old) => false;
}
