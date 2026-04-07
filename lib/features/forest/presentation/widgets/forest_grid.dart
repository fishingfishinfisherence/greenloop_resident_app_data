import 'package:flutter/material.dart';
import 'package:greenloop_resident_app/features/forest/domain/forest_engine.dart';
import 'package:greenloop_resident_app/features/forest/domain/forest_models.dart';

class ForestGrid extends StatelessWidget {
  const ForestGrid({
    super.key,
    required this.slots,
    required this.selectedSlot,
    required this.filter,
    required this.onSlotTap,
  });

  final List<ForestSlot> slots;
  final int selectedSlot;
  final ForestFilter filter;
  final ValueChanged<int> onSlotTap;

  @override
  Widget build(BuildContext context) {
    return GridView.builder(
      itemCount: slots.length,
      shrinkWrap: true,
      physics: const NeverScrollableScrollPhysics(),
      gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
        crossAxisCount: 4,
        mainAxisSpacing: 10,
        crossAxisSpacing: 10,
        childAspectRatio: 0.92,
      ),
      itemBuilder: (BuildContext context, int index) {
        final ForestSlot slot = slots[index];
        final bool isSelected = slot.index == selectedSlot;
        final bool matches = ForestEngine.matchesFilter(slot, filter);

        return _SlotTile(
          slot: slot,
          isSelected: isSelected,
          matchesFilter: matches,
          onTap: () => onSlotTap(slot.index),
        );
      },
    );
  }
}

class _SlotTile extends StatelessWidget {
  const _SlotTile({
    required this.slot,
    required this.isSelected,
    required this.matchesFilter,
    required this.onTap,
  });

  final ForestSlot slot;
  final bool isSelected;
  final bool matchesFilter;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final bool isEmpty = slot.isEmpty;

    if (!matchesFilter) {
      return Container(
        decoration: BoxDecoration(
          borderRadius: BorderRadius.circular(14),
          border: Border.all(color: const Color(0x55D8E2D1)),
          color: const Color(0x1FFFFFFF),
        ),
        child: const Center(
          child: Text('Filtered', style: TextStyle(color: Color(0x99E7EEDD), fontSize: 12, fontWeight: FontWeight.w600)),
        ),
      );
    }

    if (isEmpty) {
      return InkWell(
        borderRadius: BorderRadius.circular(14),
        onTap: onTap,
        child: Ink(
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(14),
            border: Border.all(color: const Color(0x66D8E2D1)),
            color: const Color(0x22FFFFFF),
          ),
          child: const Center(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: <Widget>[
                Icon(Icons.add, color: Color(0xFFE8EEDE)),
                SizedBox(height: 4),
                Text('Empty', style: TextStyle(color: Color(0xDDE8EEDE), fontSize: 12, fontWeight: FontWeight.w600)),
              ],
            ),
          ),
        ),
      );
    }

    final ForestTree tree = slot.tree!;
    final ForestStage stage = ForestEngine.stageOf(tree.progress);
    final bool mature = stage == ForestStage.mature;

    return InkWell(
      borderRadius: BorderRadius.circular(14),
      onTap: onTap,
      child: Ink(
        padding: const EdgeInsets.all(8),
        decoration: BoxDecoration(
          borderRadius: BorderRadius.circular(14),
          border: Border.all(
            color: isSelected ? const Color(0xFFFFC4AE) : const Color(0x66D8E2D1),
            width: isSelected ? 1.5 : 1,
          ),
          color: isSelected ? const Color(0x44A2B79B) : const Color(0x2AFFFFFF),
        ),
        child: Stack(
          children: <Widget>[
            if (mature)
              const Positioned(
                right: 0,
                top: 0,
                child: _BlinkSpark(),
              ),
            Column(
              mainAxisAlignment: MainAxisAlignment.center,
              children: <Widget>[
                const Icon(Icons.park, color: Color(0xFFEFF2E7), size: 22),
                const SizedBox(height: 4),
                Text(
                  ForestEngine.stageLabel(stage),
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(color: Color(0xFFEFF2E7), fontSize: 11, fontWeight: FontWeight.w700),
                ),
                const SizedBox(height: 6),
                ClipRRect(
                  borderRadius: BorderRadius.circular(999),
                  child: LinearProgressIndicator(
                    minHeight: 6,
                    value: tree.progress,
                    backgroundColor: const Color(0x33D8E2D1),
                    color: mature ? const Color(0xFFFFC3AF) : const Color(0xFFFF9D88),
                  ),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}

class _BlinkSpark extends StatefulWidget {
  const _BlinkSpark();

  @override
  State<_BlinkSpark> createState() => _BlinkSparkState();
}

class _BlinkSparkState extends State<_BlinkSpark> with SingleTickerProviderStateMixin {
  late final AnimationController _controller;

  @override
  void initState() {
    super.initState();
    _controller = AnimationController(vsync: this, duration: const Duration(milliseconds: 900))..repeat(reverse: true);
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return FadeTransition(
      opacity: Tween<double>(begin: 0.4, end: 1).animate(_controller),
      child: const Icon(Icons.auto_awesome, color: Color(0xFFFFC8B5), size: 14),
    );
  }
}
