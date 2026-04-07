import 'dart:math' as math;

import 'package:flutter/material.dart';
import 'package:greenloop_resident_app/features/forest/domain/forest_models.dart';

class ForestSeasonLayer extends StatelessWidget {
  const ForestSeasonLayer({
    super.key,
    required this.season,
    required this.lowPower,
    required this.animationValue,
  });

  final ForestSeason season;
  final bool lowPower;
  final double animationValue;

  @override
  Widget build(BuildContext context) {
    if (lowPower) {
      return const SizedBox.shrink();
    }

    final List<Widget> items = <Widget>[];
    final math.Random random = math.Random(13);

    if (season == ForestSeason.autumn) {
      for (int i = 0; i < 10; i++) {
        final double left = random.nextDouble() * 360;
        final double baseTop = random.nextDouble() * 260;
        final double drift = math.sin((animationValue * math.pi * 2) + i) * 6;
        items.add(
          Positioned(
            left: left + drift,
            top: baseTop,
            child: const Text('🍁', style: TextStyle(fontSize: 13)),
          ),
        );
      }
    } else if (season == ForestSeason.winter) {
      for (int i = 0; i < 14; i++) {
        final double left = random.nextDouble() * 360;
        final double baseTop = random.nextDouble() * 260;
        final double pulse = math.sin((animationValue * math.pi * 2) + i) * 3;
        items.add(
          Positioned(
            left: left,
            top: baseTop + pulse,
            child: Opacity(
              opacity: 0.5 + (i % 5) * 0.09,
              child: const Text('❄', style: TextStyle(fontSize: 12, color: Color(0xFFF2F4FB))),
            ),
          ),
        );
      }
    } else {
      for (int i = 0; i < 9; i++) {
        final double left = random.nextDouble() * 360;
        final double baseTop = random.nextDouble() * 250;
        final double pulse = (math.sin((animationValue * math.pi * 2) + i) + 1) / 2;
        items.add(
          Positioned(
            left: left,
            top: baseTop,
            child: Opacity(
              opacity: 0.35 + pulse * 0.45,
              child: Container(
                width: 5,
                height: 5,
                decoration: const BoxDecoration(
                  color: Color(0xFFCAEFA5),
                  shape: BoxShape.circle,
                ),
              ),
            ),
          ),
        );
      }
    }

    return IgnorePointer(child: Stack(children: items));
  }
}
