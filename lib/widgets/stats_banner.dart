import 'package:flutter/material.dart';

import '../theme/app_theme.dart';
import '../utils/plural_pl.dart';

/// Pasek statystyk wolnych/zajętych sal z paskiem obłożenia.
class StatsBanner extends StatelessWidget {
  const StatsBanner({
    super.key,
    required this.total,
    required this.free,
    required this.occupied,
  });

  final int total;
  final int free;
  final int occupied;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.fromLTRB(16, 10, 16, 4),
      child: Glass(
        padding: const EdgeInsets.fromLTRB(16, 12, 16, 14),
        child: Column(
          children: [
            Row(
              crossAxisAlignment: CrossAxisAlignment.baseline,
              textBaseline: TextBaseline.alphabetic,
              children: [
                Text(
                  '$free',
                  style: const TextStyle(
                    color: AppColors.success,
                    fontSize: 22,
                    fontWeight: FontWeight.w700,
                    height: 1,
                  ),
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(
                    '${pluralPl(free, 'wolna sala', 'wolne sale', 'wolnych sal')} z $total',
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(color: AppColors.textSecondary, fontSize: 14),
                  ),
                ),
                Flexible(
                  child: Text(
                    '$occupied ${pluralPl(occupied, 'zajęta', 'zajęte', 'zajętych')}',
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(
                      color: AppColors.danger,
                      fontSize: 13,
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 10),
            ClipRRect(
              borderRadius: BorderRadius.circular(AppColors.radiusPill),
              child: SizedBox(
                height: 6,
                child: Row(
                  children: [
                    if (free > 0) Expanded(flex: free, child: Container(color: AppColors.success)),
                    if (occupied > 0) Expanded(flex: occupied, child: Container(color: AppColors.danger)),
                    if (total == 0) Expanded(child: Container(color: AppColors.glassHi)),
                  ],
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

/// Układa widok z paskiem statystyk: nad treścią na wąskich ekranach,
/// po lewej stronie na szerokich.
class ViewWithSideStats extends StatelessWidget {
  const ViewWithSideStats({
    super.key,
    required this.view,
    required this.total,
    required this.free,
    required this.occupied,
  });

  final Widget view;
  final int total;
  final int free;
  final int occupied;

  @override
  Widget build(BuildContext context) {
    final banner = StatsBanner(total: total, free: free, occupied: occupied);
    return LayoutBuilder(
      builder: (context, constraints) {
        if (constraints.maxWidth < 700) {
          return Column(
            children: [
              banner,
              Expanded(child: view),
            ],
          );
        }
        return Row(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            SizedBox(
              width: 210,
              child: SingleChildScrollView(
                child: Padding(
                  padding: const EdgeInsets.only(top: 8),
                  child: banner,
                ),
              ),
            ),
            const SizedBox(width: 8),
            Expanded(child: view),
          ],
        );
      },
    );
  }
}
