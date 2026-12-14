import 'package:flutter/material.dart';

import '../models/room_model.dart';
import '../theme/app_theme.dart';
import '../utils/room_colors.dart';
import 'room_detail_sheet.dart';

/// Etykieta statusu sali dla czytników ekranu.
String roomSemanticStatus(Room room) {
  if (room.lockStatus) return 'zablokowana';
  if (room.isBreak) return 'przerwa';
  if (room.isAlertDue) return 'zajęta, przekroczony czas';
  return room.isAvailable ? 'wolna' : 'zajęta';
}

/// Karta sali na liście (i w trybie zmiany kolejności).
class RoomCard extends StatelessWidget {
  const RoomCard({
    super.key,
    required this.room,
    required this.onToggleAvailability,
    required this.onToggleBreak,
    required this.onLocksChanged,
    required this.onEdit,
    required this.onDelete,
    required this.onLimitChanged,
    this.isReordering = false,
  });

  final Room room;
  final bool isReordering;
  final Future<void> Function(Room room) onToggleAvailability;
  final Future<void> Function(Room room) onToggleBreak;
  final Future<void> Function() onLocksChanged;
  final VoidCallback onEdit;
  final VoidCallback onDelete;
  final Future<void> Function(Room updatedRoom, int newLimitSeconds)? onLimitChanged;

  @override
  Widget build(BuildContext context) {
    final isAvailable = room.isAvailable;
    final statusColor = roomStatusColor(room);

    return Semantics(
      button: true,
      label: 'Sala ${room.number}, ${room.name}, ${roomSemanticStatus(room)}',
      child: Container(
      margin: const EdgeInsets.only(bottom: 10),
      decoration: AppColors.glassDecoration(
        borderColor: isReordering ? AppColors.primary : null,
      ),
      child: InkWell(
        onTap: isReordering ? null : () => onToggleAvailability(room),
        onLongPress: isReordering
            ? null
            : () {
                showRoomDetailSheet(
                  context: context,
                  room: room,
                  onToggleAvailability: onToggleAvailability,
                                onToggleBreak: onToggleBreak,
                                onLocksChanged: onLocksChanged,
                  onEdit: onEdit,
                  onDelete: onDelete,
                  onLimitChanged: onLimitChanged,
                );
              },
        borderRadius: BorderRadius.circular(AppColors.radiusCard),
        child: Padding(
          padding: const EdgeInsets.fromLTRB(14, 12, 12, 12),
          child: Row(
            children: [
              // Pasek statusu (zielony = wolna, czerwony = zajęta)
              Container(
                width: 8,
                height: 8,
                decoration: BoxDecoration(
                  color: statusColor,
                  shape: BoxShape.circle,
                  boxShadow: [
                    BoxShadow(color: statusColor.withValues(alpha: 0.6), blurRadius: 8),
                  ],
                ),
              ),
              const SizedBox(width: 10),

              // Numer sali jak na tabliczce
              SizedBox(
                width: 50,
                child: Text(
                  room.number,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(
                    color: AppColors.textPrimary,
                    fontSize: 15,
                    fontWeight: FontWeight.w700,
                  ),
                ),
              ),

              const SizedBox(width: 8),

              // Room Info
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        Expanded(
                          child: Text(
                            room.name,
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: const TextStyle(
                              color: AppColors.textPrimary,
                              fontSize: 14,
                              fontWeight: FontWeight.w600,
                            ),
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 4),
                    Wrap(
                      crossAxisAlignment: WrapCrossAlignment.center,
                      runSpacing: 2,
                      children: [
                        if (room.occupantName != null) ...[
                          Row(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              const Icon(Icons.person_rounded, size: 13, color: AppColors.textPrimary),
                              const SizedBox(width: 3),
                              ConstrainedBox(
                                constraints: const BoxConstraints(maxWidth: 140),
                                child: Text(
                                  room.occupantName!,
                                  maxLines: 1,
                                  overflow: TextOverflow.ellipsis,
                                  style: const TextStyle(
                                    color: AppColors.textPrimary,
                                    fontSize: 12,
                                    fontWeight: FontWeight.w600,
                                  ),
                                ),
                              ),
                            ],
                          ),
                          const SizedBox(width: 10),
                        ],
                        Text(
                          room.floor,
                          style: const TextStyle(color: AppColors.textSecondary, fontSize: 12),
                        ),
                        const SizedBox(width: 10),
                        Text(
                          room.category,
                          style: const TextStyle(color: AppColors.textSecondary, fontSize: 12),
                        ),
                        if (room.defaultAlertLimitSeconds != null && room.defaultAlertLimitSeconds! > 0) ...[
                          const SizedBox(width: 10),
                          InkWell(
                            onTap: () {
                              showRoomDetailSheet(
                                context: context,
                                room: room,
                                onToggleAvailability: onToggleAvailability,
                                onToggleBreak: onToggleBreak,
                                onLocksChanged: onLocksChanged,
                                onEdit: onEdit,
                                onDelete: onDelete,
                                onLimitChanged: onLimitChanged,
                              );
                            },
                            borderRadius: BorderRadius.circular(6),
                            child: Padding(
                              padding: const EdgeInsets.symmetric(horizontal: 4, vertical: 1),
                              child: Row(
                                mainAxisSize: MainAxisSize.min,
                                children: [
                                  const Icon(Icons.timer_outlined, size: 12, color: AppColors.warning),
                                  const SizedBox(width: 3),
                                  Text(
                                    '${room.defaultAlertLimitSeconds! ~/ 60}m',
                                    style: const TextStyle(
                                      color: AppColors.warning,
                                      fontSize: 11,
                                      fontWeight: FontWeight.w600,
                                    ),
                                  ),
                                ],
                              ),
                            ),
                          ),
                        ],
                        if (!room.isAvailable && room.durationFormatted.isNotEmpty) ...[
                          const SizedBox(width: 10),
                          Row(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              Icon(
                                room.isAlertDue ? Icons.warning_amber_rounded : Icons.access_time_rounded,
                                size: 12,
                                color: room.isAlertDue ? AppColors.warning : AppColors.danger,
                              ),
                              const SizedBox(width: 3),
                              Text(
                                room.durationFormatted,
                                style: TextStyle(
                                  color: room.isAlertDue ? AppColors.warning : AppColors.danger,
                                  fontSize: 11,
                                  fontWeight: FontWeight.bold,
                                  fontFamily: 'monospace',
                                ),
                              ),
                            ],
                          ),
                        ],
                      ],
                    ),
                    if (room.description.isNotEmpty) ...[
                      const SizedBox(height: 4),
                      Text(
                        room.description,
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: const TextStyle(color: Colors.white60, fontSize: 11),
                      ),
                    ],
                  ],
                ),
              ),

              const SizedBox(width: 10),

              // 1-TAP AVAILABILITY TOGGLE BUTTON or DRAG HANDLE
              if (isReordering)
                Container(
                  padding: const EdgeInsets.all(8),
                  decoration: BoxDecoration(
                    color: AppColors.primary.withValues(alpha: 0.15),
                    borderRadius: BorderRadius.circular(6),
                  ),
                  child: const Icon(
                    Icons.drag_indicator_rounded,
                    color: AppColors.primary,
                    size: 24,
                  ),
                )
              else
                InkWell(
                  onTap: () => onToggleAvailability(room),
                  borderRadius: BorderRadius.circular(AppColors.radiusPill),
                  child: AnimatedContainer(
                    duration: const Duration(milliseconds: 200),
                    width: 64,
                    padding: const EdgeInsets.symmetric(vertical: 6),
                    alignment: Alignment.center,
                    decoration: BoxDecoration(
                      color: statusColor.withValues(alpha: 0.18),
                      borderRadius: BorderRadius.circular(AppColors.radiusPill),
                      border: Border.all(color: statusColor.withValues(alpha: 0.45)),
                    ),
                    child: Text(
                      room.isBreak ? 'Przerwa' : (isAvailable ? 'Wolna' : 'Zajęta'),
                      style: TextStyle(
                        color: statusColor,
                        fontWeight: FontWeight.w600,
                        fontSize: 12,
                      ),
                    ),
                  ),
                ),
            ],
          ),
        ),
      ),
      ),
    );
  }
}
