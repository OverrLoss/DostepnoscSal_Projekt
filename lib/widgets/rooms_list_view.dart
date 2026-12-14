import 'package:flutter/material.dart';

import '../models/room_model.dart';
import '../theme/app_theme.dart';
import 'room_card.dart';

/// Lista sal: wyszukiwarka, filtry statusu, tryb zmiany kolejności i karty sal.
class RoomsListView extends StatelessWidget {
  const RoomsListView({
    super.key,
    required this.rooms,
    required this.isReorderMode,
    required this.statusFilter,
    required this.searchController,
    required this.onSearchChanged,
    required this.onClearSearch,
    required this.onStatusFilterSelected,
    required this.onToggleReorderMode,
    required this.onReorder,
    required this.onToggleAvailability,
    required this.onToggleBreak,
    required this.onLocksChanged,
    required this.onEdit,
    required this.onDelete,
    required this.onLimitChanged,
  });

  final List<Room> rooms;
  final bool isReorderMode;
  final String statusFilter;
  final TextEditingController searchController;
  final VoidCallback onSearchChanged;
  final VoidCallback onClearSearch;
  final void Function(String label) onStatusFilterSelected;
  final VoidCallback onToggleReorderMode;
  final Future<void> Function(int oldIndex, int newIndex) onReorder;
  final Future<void> Function(Room room) onToggleAvailability;
  final Future<void> Function(Room room) onToggleBreak;
  final Future<void> Function() onLocksChanged;
  final Future<void> Function(Room room) onEdit;
  final Future<void> Function(Room room) onDelete;
  final Future<void> Function(Room updatedRoom, int newLimitSeconds)? onLimitChanged;

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(16, 10, 16, 6),
          child: Container(
            decoration: BoxDecoration(
              color: AppColors.glass,
              borderRadius: BorderRadius.circular(AppColors.radiusControl),
              border: Border.all(color: AppColors.glassStroke),
            ),
            child: TextField(
              controller: searchController,
              style: const TextStyle(color: Colors.white),
              onChanged: (_) => onSearchChanged(),
              decoration: InputDecoration(
                hintText: 'Szukaj po numerze, nazwie lub temacie...',
                hintStyle: TextStyle(color: Colors.white.withValues(alpha: 0.4), fontSize: 13),
                prefixIcon: const Icon(Icons.search, color: AppColors.primary),
                suffixIcon: searchController.text.isNotEmpty
                    ? IconButton(
                        icon: const Icon(Icons.clear, color: Colors.white60),
                        onPressed: onClearSearch,
                      )
                    : null,
                border: InputBorder.none,
                contentPadding: const EdgeInsets.symmetric(vertical: 12),
              ),
            ),
          ),
        ),
        Padding(
          padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 4),
          child: Row(
            children: [
              _statusChip('Wszystkie'),
              const SizedBox(width: 8),
              _statusChip('Wolne'),
              const SizedBox(width: 8),
              _statusChip('Zajęte'),
              const Spacer(),
              InkWell(
                onTap: onToggleReorderMode,
                borderRadius: BorderRadius.circular(AppColors.radiusPill),
                child: Container(
                  padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
                  decoration: BoxDecoration(
                    color: isReorderMode ? AppColors.primary.withValues(alpha: 0.2) : AppColors.glass,
                    borderRadius: BorderRadius.circular(AppColors.radiusPill),
                    border: Border.all(
                      color: isReorderMode ? AppColors.primary : AppColors.glassStroke,
                    ),
                  ),
                  child: Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Icon(
                        isReorderMode ? Icons.check : Icons.swap_vert_rounded,
                        size: 16,
                        color: isReorderMode ? AppColors.primary : Colors.white70,
                      ),
                      const SizedBox(width: 4),
                      Text(
                        isReorderMode ? 'Zapisz' : 'Kolejność',
                        style: TextStyle(
                          color: isReorderMode ? AppColors.primary : Colors.white70,
                          fontSize: 11,
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            ],
          ),
        ),
        Expanded(
          child: rooms.isEmpty
              ? const Center(
                  child: Text(
                    'Brak sal spełniających kryteria',
                    style: TextStyle(color: Colors.white54),
                  ),
                )
              : isReorderMode
                  ? ReorderableListView.builder(
                      padding: const EdgeInsets.fromLTRB(16, 8, 16, 80),
                      itemCount: rooms.length,
                      // ignore: deprecated_member_use
                      onReorder: onReorder,
                      itemBuilder: (context, index) {
                        final room = rooms[index];
                        return Container(
                          key: ValueKey(room.id ?? index),
                          margin: const EdgeInsets.only(bottom: 10),
                          child: _roomCard(room, isReordering: true),
                        );
                      },
                    )
                  : ListView.builder(
                      padding: const EdgeInsets.fromLTRB(16, 8, 16, 80),
                      itemCount: rooms.length,
                      itemBuilder: (context, index) {
                        final room = rooms[index];
                        return _roomCard(room);
                      },
                    ),
        ),
      ],
    );
  }

  Widget _statusChip(String label) {
    final isSelected = statusFilter == label;
    Color activeColor = AppColors.primary;
    if (label == 'Wolne') activeColor = AppColors.success;
    if (label == 'Zajęte') activeColor = AppColors.danger;

    return ChoiceChip(
      label: Text(label),
      selected: isSelected,
      selectedColor: activeColor.withValues(alpha: 0.16),
      backgroundColor: AppColors.glass,
      labelStyle: TextStyle(
        color: isSelected ? activeColor : AppColors.textSecondary,
        fontWeight: isSelected ? FontWeight.bold : FontWeight.normal,
        fontSize: 11,
      ),
      showCheckmark: false,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(AppColors.radiusPill),
        side: BorderSide(color: isSelected ? activeColor : AppColors.glassStroke),
      ),
      onSelected: (_) => onStatusFilterSelected(label),
    );
  }

  Widget _roomCard(Room room, {bool isReordering = false}) {
    return RoomCard(
      room: room,
      isReordering: isReordering,
      onToggleAvailability: onToggleAvailability,
      onToggleBreak: onToggleBreak,
      onLocksChanged: onLocksChanged,
      onEdit: () => onEdit(room),
      onDelete: () => onDelete(room),
      onLimitChanged: onLimitChanged,
    );
  }
}
