import 'dart:math' as math;

import 'package:flutter/material.dart';

class FireworkBurstOverlay extends StatefulWidget {
  const FireworkBurstOverlay({
    super.key,
    required this.trigger,
    this.center = const Alignment(0, -0.15),
  });

  final int trigger;
  final Alignment center;

  @override
  State<FireworkBurstOverlay> createState() => _FireworkBurstOverlayState();
}

class _FireworkBurstOverlayState extends State<FireworkBurstOverlay> with SingleTickerProviderStateMixin {
  late final AnimationController _controller;

  @override
  void initState() {
    super.initState();
    _controller = AnimationController(vsync: this, duration: const Duration(milliseconds: 1100));
  }

  @override
  void didUpdateWidget(covariant FireworkBurstOverlay oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (widget.trigger != oldWidget.trigger) {
      _controller.forward(from: 0);
    }
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return IgnorePointer(
      child: AnimatedBuilder(
        animation: _controller,
        builder: (BuildContext context, _) {
          return CustomPaint(
            painter: _BurstPainter(progress: _controller.value, center: widget.center),
            child: const SizedBox.expand(),
          );
        },
      ),
    );
  }
}

class _BurstPainter extends CustomPainter {
  _BurstPainter({required this.progress, required this.center});

  final double progress;
  final Alignment center;

  @override
  void paint(Canvas canvas, Size size) {
    if (progress <= 0) {
      return;
    }

    final math.Random random = math.Random(17);
    final Offset c = Offset(
      size.width * ((center.x + 1) / 2),
      size.height * ((center.y + 1) / 2),
    );

    final List<Color> palette = <Color>[
      const Color(0xFFFFB4A2),
      const Color(0xFFFFD6E0),
      const Color(0xFFCBEFA5),
      const Color(0xFFE9CFF5),
      const Color(0xFFFFE6B8),
    ];

    const int count = 32;
    for (int i = 0; i < count; i++) {
      final double angle = (i / count) * math.pi * 2;
      final double spread = 52 + (i % 5) * 14;
      final double jitter = (random.nextDouble() - 0.5) * 8;
      final double radius = spread * Curves.easeOut.transform(progress);
      final Offset p = c + Offset(math.cos(angle) * (radius + jitter), math.sin(angle) * (radius + jitter));

      final double alpha = (1 - Curves.easeIn.transform(progress)).clamp(0.0, 1.0);
      final Paint paint = Paint()
        ..color = palette[i % palette.length].withValues(alpha: alpha)
        ..style = PaintingStyle.fill;

      final double dotSize = (5 - 3 * progress).clamp(1.5, 5.0);
      canvas.drawCircle(p, dotSize, paint);
    }

    final Paint glow = Paint()
      ..color = const Color(0x55FFE9D7).withValues(alpha: (1 - progress) * 0.8)
      ..maskFilter = const MaskFilter.blur(BlurStyle.normal, 18);
    canvas.drawCircle(c, 26 + 18 * progress, glow);
  }

  @override
  bool shouldRepaint(covariant _BurstPainter oldDelegate) {
    return oldDelegate.progress != progress || oldDelegate.center != center;
  }
}
