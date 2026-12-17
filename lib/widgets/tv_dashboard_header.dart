import 'package:flutter/material.dart';

import '../theme/app_theme.dart';

/// Górny pasek tablicy TV: szeroki układ jednorzędowy, w pionie dwuwierszowy.
class TvDashboardHeader extends StatelessWidget {
  const TvDashboardHeader({
    super.key,
    required this.freeCount,
    required this.occupiedCount,
    required this.deviceCode,
    required this.time,
    required this.date,
    required this.onClose,
  });

  final int freeCount;
  final int occupiedCount;
  final String deviceCode;
  final String time;
  final String date;
  final VoidCallback onClose;

  Widget _title() => Row(
        children: [
          Container(
            padding: const EdgeInsets.all(8),
            decoration: BoxDecoration(
              color: AppColors.primary.withValues(alpha: 0.2),
              borderRadius: BorderRadius.circular(6),
              border: Border.all(color: AppColors.primary.withValues(alpha: 0.5)),
            ),
            child: const Icon(Icons.school, color: AppColors.primary, size: 28),
          ),
          const SizedBox(width: 14),
          const Expanded(
            child: FittedBox(
              fit: BoxFit.scaleDown,
              alignment: Alignment.centerLeft,
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'POLITECHNIKA RZESZOWSKA',
                    maxLines: 1,
                    style: TextStyle(
                      color: Colors.white,
                      fontSize: 16,
                      fontWeight: FontWeight.bold,
                      letterSpacing: 1.2,
                    ),
                  ),
                  Text(
                    'Tablica informacyjna, dostępność sal',
                    maxLines: 1,
                    style: TextStyle(
                      color: AppColors.primary,
                      fontSize: 12,
                      fontWeight: FontWeight.w600,
                      letterSpacing: 0.8,
                    ),
                  ),
                ],
              ),
            ),
          ),
        ],
      );

  Widget _stats() => FittedBox(
        fit: BoxFit.scaleDown,
        child: Container(
          padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
          decoration: BoxDecoration(
            color: const Color(0xFF141414),
            borderRadius: BorderRadius.circular(6),
            border: Border.all(color: Colors.white12),
          ),
          child: Row(
            children: [
              Container(
                width: 10,
                height: 10,
                decoration: const BoxDecoration(shape: BoxShape.circle, color: AppColors.success),
              ),
              const SizedBox(width: 8),
              Text(
                'WOLNE: $freeCount',
                style: const TextStyle(color: AppColors.success, fontWeight: FontWeight.bold, fontSize: 14),
              ),
              const SizedBox(width: 16),
              Container(
                width: 10,
                height: 10,
                decoration: const BoxDecoration(shape: BoxShape.circle, color: AppColors.danger),
              ),
              const SizedBox(width: 8),
              Text(
                'ZAJĘTE: $occupiedCount',
                style: const TextStyle(color: AppColors.danger, fontWeight: FontWeight.bold, fontSize: 14),
              ),
              const SizedBox(width: 14),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                decoration: BoxDecoration(
                  color: AppColors.cyan.withValues(alpha: 0.15),
                  borderRadius: BorderRadius.circular(4),
                ),
                child: const Row(
                  children: [
                    Icon(Icons.wifi, color: AppColors.cyan, size: 12),
                    SizedBox(width: 4),
                    Text('LIVE', style: TextStyle(color: AppColors.cyan, fontSize: 11, fontWeight: FontWeight.bold)),
                  ],
                ),
              ),
            ],
          ),
        ),
      );

  Widget _clock({required bool showClose}) => Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Column(
            crossAxisAlignment: CrossAxisAlignment.end,
            children: [
              Text(
                time,
                style: const TextStyle(
                  color: Colors.white,
                  fontSize: 20,
                  fontWeight: FontWeight.bold,
                  letterSpacing: 1.5,
                  fontFamily: 'monospace',
                ),
              ),
              Text(date, style: const TextStyle(color: Colors.white54, fontSize: 11)),
            ],
          ),
          if (deviceCode.isNotEmpty) ...[
            const SizedBox(width: 12),
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
              decoration: BoxDecoration(
                color: AppColors.primary.withValues(alpha: 0.15),
                borderRadius: BorderRadius.circular(4),
                border: Border.all(color: AppColors.primary.withValues(alpha: 0.5)),
              ),
              child: Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  const Icon(Icons.badge_outlined, color: AppColors.primary, size: 13),
                  const SizedBox(width: 5),
                  Text(
                    'KOD: $deviceCode',
                    style: const TextStyle(
                      color: AppColors.primary,
                      fontSize: 12,
                      fontWeight: FontWeight.bold,
                      fontFamily: 'monospace',
                      letterSpacing: 1.0,
                    ),
                  ),
                ],
              ),
            ),
          ],
          if (showClose) ...[
            const SizedBox(width: 8),
            IconButton(
              tooltip: 'Zamknij widok TV',
              icon: const Icon(Icons.close, color: Colors.white70),
              onPressed: onClose,
            ),
          ],
        ],
      );

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 12),
      decoration: const BoxDecoration(
        color: Color(0xFF000000),
        border: Border(bottom: BorderSide(color: Colors.white12, width: 1)),
      ),
      child: LayoutBuilder(
        builder: (context, constraints) {
          if (constraints.maxWidth < 850) {
            return Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Row(
                  children: [
                    Expanded(child: _title()),
                    IconButton(
                      tooltip: 'Zamknij widok TV',
                      icon: const Icon(Icons.close, color: Colors.white70),
                      onPressed: onClose,
                    ),
                  ],
                ),
                const SizedBox(height: 8),
                FittedBox(
                  fit: BoxFit.scaleDown,
                  child: Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      _stats(),
                      const SizedBox(width: 12),
                      _clock(showClose: false),
                    ],
                  ),
                ),
              ],
            );
          }
          return Row(
            children: [
              Expanded(child: _title()),
              const SizedBox(width: 16),
              Flexible(child: _stats()),
              const SizedBox(width: 16),
              Expanded(
                child: Align(
                  alignment: Alignment.centerRight,
                  child: FittedBox(
                    fit: BoxFit.scaleDown,
                    alignment: Alignment.centerRight,
                    child: _clock(showClose: true),
                  ),
                ),
              ),
            ],
          );
        },
      ),
    );
  }
}
