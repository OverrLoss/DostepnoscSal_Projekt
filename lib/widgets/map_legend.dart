import 'package:flutter/material.dart';

import '../theme/app_theme.dart';

/// Legenda kolorów sal na mapie.
class MapLegend extends StatelessWidget {
  const MapLegend({super.key});

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.fromLTRB(16, 2, 16, 0),
      child: Wrap(
        alignment: WrapAlignment.center,
        spacing: 10,
        runSpacing: 6,
        children: [
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
            decoration: BoxDecoration(
              color: AppColors.success.withValues(alpha: 0.14),
              borderRadius: BorderRadius.circular(AppColors.radiusPill),
            ),
            child: const Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                Icon(Icons.check_circle, size: 12, color: AppColors.success),
                SizedBox(width: 4),
                Text('Dostępna (Wolna)', style: TextStyle(color: AppColors.success, fontSize: 11)),
              ],
            ),
          ),
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
            decoration: BoxDecoration(
              color: AppColors.danger.withValues(alpha: 0.14),
              borderRadius: BorderRadius.circular(AppColors.radiusPill),
            ),
            child: const Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                Icon(Icons.cancel, size: 12, color: AppColors.danger),
                SizedBox(width: 4),
                Text('Niedostępna (Zajęta)', style: TextStyle(color: AppColors.danger, fontSize: 11)),
              ],
            ),
          ),
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
            decoration: BoxDecoration(
              color: AppColors.breakRoom.withValues(alpha: 0.14),
              borderRadius: BorderRadius.circular(AppColors.radiusPill),
            ),
            child: const Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                Icon(Icons.coffee_outlined, size: 12, color: AppColors.breakRoom),
                SizedBox(width: 4),
                Text('Przerwa', style: TextStyle(color: AppColors.breakRoom, fontSize: 11)),
              ],
            ),
          ),
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
            decoration: BoxDecoration(
              color: AppColors.locked.withValues(alpha: 0.14),
              borderRadius: BorderRadius.circular(AppColors.radiusPill),
            ),
            child: const Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                Icon(Icons.lock_outline, size: 12, color: AppColors.locked),
                SizedBox(width: 4),
                Text('Zablokowana', style: TextStyle(color: AppColors.locked, fontSize: 11)),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
