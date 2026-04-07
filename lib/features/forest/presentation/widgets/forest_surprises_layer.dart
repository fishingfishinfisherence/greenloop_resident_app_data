import 'package:flutter/material.dart';
import 'package:greenloop_resident_app/features/forest/domain/forest_models.dart';

class ForestSurprisesLayer extends StatelessWidget {
  const ForestSurprisesLayer({
    super.key,
    required this.items,
    required this.onClaim,
  });

  final List<SurpriseItem> items;
  final ValueChanged<SurpriseItem> onClaim;

  @override
  Widget build(BuildContext context) {
    return LayoutBuilder(
      builder: (BuildContext context, BoxConstraints constraints) {
        return Stack(
          children: items
              .map(
                (SurpriseItem item) => Positioned(
                  left: item.leftFactor * constraints.maxWidth,
                  top: item.topFactor * constraints.maxHeight,
                  child: GestureDetector(
                    onTap: () => onClaim(item),
                    child: _SurpriseBubble(item: item),
                  ),
                ),
              )
              .toList(),
        );
      },
    );
  }
}

class _SurpriseBubble extends StatefulWidget {
  const _SurpriseBubble({required this.item});

  final SurpriseItem item;

  @override
  State<_SurpriseBubble> createState() => _SurpriseBubbleState();
}

class _SurpriseBubbleState extends State<_SurpriseBubble> with SingleTickerProviderStateMixin {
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
    return ScaleTransition(
      scale: Tween<double>(begin: 0.92, end: 1.08).animate(CurvedAnimation(parent: _controller, curve: Curves.easeInOut)),
      child: Container(
        width: 36,
        height: 36,
        decoration: BoxDecoration(
          color: const Color(0xD8FFF8F2),
          borderRadius: BorderRadius.circular(12),
          border: Border.all(color: const Color(0x99D8E2D1)),
          boxShadow: const <BoxShadow>[BoxShadow(color: Color(0x55384A40), blurRadius: 10, offset: Offset(0, 3))],
        ),
        alignment: Alignment.center,
        child: _iconFor(widget.item.type),
      ),
    );
  }

  Widget _iconFor(SurpriseType type) {
    switch (type) {
      case SurpriseType.chest:
        return const Icon(Icons.inventory_2_outlined, size: 20, color: Color(0xFFFF9A83));
      case SurpriseType.rainbow:
        return const Icon(Icons.blur_on, size: 20, color: Color(0xFFFF9A83));
      case SurpriseType.animal:
        return const Icon(Icons.pets_outlined, size: 20, color: Color(0xFFFF9A83));
    }
  }
}
