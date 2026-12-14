import 'package:flutter/material.dart';

import '../models/room_model.dart';
import '../theme/app_theme.dart';
import '../utils/room_colors.dart';

/// Zawartość sali rysowana na planie (numer, nazwa, status, timer).
class RoomMapContent extends StatelessWidget {
  const RoomMapContent({
    super.key,
    required this.room,
    required this.width,
    required this.height,
    required this.label,
    required this.isBig,
    required this.isDragging,
    required this.isEditMode,
  });

  final Room room;
  final double width;
  final double height;
  final String label;
  final bool isBig;
  final bool isDragging;
  final bool isEditMode;

  @override
  Widget build(BuildContext context) {
    final isAvailable = room.isAvailable;
        final isAlert = room.isAlertDue || room.isBreak;
        final statusColor = roomStatusColor(room);
        final color = isDragging ? AppColors.primary : statusColor;
        final bgColor = isDragging
            ? AppColors.primary.withValues(alpha: 0.2)
            : statusColor.withValues(alpha: 0.18);

        final duration = room.durationFormatted;

        return AnimatedContainer(
          duration: isDragging ? Duration.zero : const Duration(milliseconds: 200),
          width: width,
          height: height,
          decoration: BoxDecoration(
            color: bgColor,
            borderRadius: BorderRadius.circular(isBig ? 4 : 3),
            border: Border.all(
              color: color,
              width: isDragging ? 2.0 : (isAlert ? 1.6 : 1.0),
            ),
            boxShadow: isDragging
                ? [BoxShadow(color: AppColors.primary.withValues(alpha: 0.35), blurRadius: 10)]
                : null,
          ),
          alignment: Alignment.center,
          child: Stack(
            alignment: Alignment.center,
            children: [
              Column(
                mainAxisAlignment: MainAxisAlignment.center,
                mainAxisSize: MainAxisSize.min,
                children: [
                  Row(
                    mainAxisAlignment: MainAxisAlignment.center,
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      if (isEditMode) ...[
                        Icon(
                          Icons.open_with,
                          size: isBig ? 14 : 11,
                          color: isDragging ? Colors.white : Colors.white70,
                        ),
                        const SizedBox(width: 4),
                      ] else ...[
                        Container(
                          width: 7,
                          height: 7,
                          decoration: BoxDecoration(
                            shape: BoxShape.circle,
                            color: color,
                          ),
                        ),
                        const SizedBox(width: 4),
                      ],
                      Flexible(
                        child: Text(
                          label,
                          overflow: TextOverflow.ellipsis,
                          style: TextStyle(
                            color: Colors.white,
                            fontSize: isBig ? 13 : 11,
                            fontWeight: FontWeight.w700,
                            letterSpacing: 0.2,
                          ),
                        ),
                      ),
                    ],
                  ),
                  if (!isAvailable && (duration.isNotEmpty || room.occupantName != null)) ...[
                    const SizedBox(height: 2),
                    Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        if (isAlert) ...[
                          const Icon(Icons.warning_amber_rounded, size: 10, color: AppColors.warning),
                          const SizedBox(width: 2),
                        ],
                        if (room.occupantName != null) ...[
                          Flexible(
                            child: Text(
                              room.occupantName!,
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                              style: const TextStyle(
                                color: Colors.white,
                                fontSize: 9,
                                fontWeight: FontWeight.w600,
                              ),
                            ),
                          ),
                          const SizedBox(width: 4),
                        ],
                        if (duration.isNotEmpty)
                        Text(
                          duration,
                          style: TextStyle(
                            color: isAlert ? AppColors.warning : Colors.white70,
                            fontSize: 9,
                            fontWeight: FontWeight.w600,
                            fontFamily: 'monospace',
                          ),
                        ),
                      ],
                    ),
                  ],
                ],
              ),
              if (isAlert)
                Positioned(
                  top: 2,
                  right: 3,
                  child: Container(
                    padding: const EdgeInsets.all(2),
                    decoration: const BoxDecoration(
                      shape: BoxShape.circle,
                      color: AppColors.danger,
                    ),
                    child: const Icon(Icons.priority_high, size: 8, color: Colors.white),
                  ),
                )
              else if (isDragging)
                Positioned(
                  top: 2,
                  right: 4,
                  child: Container(
                    width: 6,
                    height: 6,
                    decoration: const BoxDecoration(
                      shape: BoxShape.circle,
                      color: AppColors.primary,
                    ),
                  ),
                ),
            ],
          ),
        );
  }
}

/// Kafelek sali bez własnego poligonu na planie (lista dodatkowych sal).
class ExtraRoomChip extends StatelessWidget {
  const ExtraRoomChip({
    super.key,
    required this.room,
    required this.isEditMode,
    required this.onToggle,
    required this.onTap,
  });

  final Room room;
  final bool isEditMode;
  final VoidCallback onToggle;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final color = roomStatusColor(room);
    return InkWell(
      onTap: () {
        if (!isEditMode) onToggle();
      },
      onLongPress: () {
        if (!isEditMode) onTap();
      },
      borderRadius: BorderRadius.circular(3),
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
        decoration: BoxDecoration(
          color: color.withValues(alpha: 0.14),
          borderRadius: BorderRadius.circular(3),
          border: Border.all(color: color, width: 1),
        ),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Container(
              width: 8,
              height: 8,
              decoration: BoxDecoration(shape: BoxShape.circle, color: color),
            ),
            const SizedBox(width: 6),
            Text(
              room.number,
              style: const TextStyle(color: Colors.white, fontWeight: FontWeight.bold, fontSize: 13),
            ),
            const SizedBox(width: 6),
            Text(
              room.name,
              style: const TextStyle(color: Colors.white70, fontSize: 11),
            ),
            if (room.occupantName != null) ...[
              const SizedBox(width: 8),
              const Icon(Icons.person_rounded, size: 12, color: Colors.white70),
              const SizedBox(width: 2),
              Text(
                room.occupantName!,
                style: const TextStyle(color: Colors.white, fontSize: 11, fontWeight: FontWeight.w600),
              ),
            ],
          ],
        ),
      ),
    );
  }
}
