import 'dart:math' as math;

import 'package:flutter/material.dart';

class GlowingProgressBar extends StatefulWidget {
  const GlowingProgressBar({
    super.key,
    required this.value,
    this.height = 14,
    this.borderRadius = 999,
    this.trackColor = const Color(0x55C8D1C1),
    this.gradientColors = const <Color>[Color(0xFFFFB7A5), Color(0xFFFF8E77)],
    this.glowColor = const Color(0x66FF9C86),
    this.duration = const Duration(milliseconds: 520),
    this.shimmerDuration = const Duration(milliseconds: 1700),
  });

  final double value;
  final double height;
  final double borderRadius;
  final Color trackColor;
  final List<Color> gradientColors;
  final Color glowColor;
  final Duration duration;
  final Duration shimmerDuration;

  @override
  State<GlowingProgressBar> createState() => _GlowingProgressBarState();
}

class _GlowingProgressBarState extends State<GlowingProgressBar> with SingleTickerProviderStateMixin {
  late final AnimationController _shimmerController;

  @override
  void initState() {
    super.initState();
    _shimmerController = AnimationController(vsync: this, duration: widget.shimmerDuration)..repeat();
  }

  @override
  void didUpdateWidget(covariant GlowingProgressBar oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.shimmerDuration != widget.shimmerDuration) {
      _shimmerController
        ..duration = widget.shimmerDuration
        ..repeat();
    }
  }

  @override
  void dispose() {
    _shimmerController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final double safeValue = widget.value.clamp(0.0, 1.0);

    return SizedBox(
      height: widget.height,
      child: LayoutBuilder(
        builder: (BuildContext context, BoxConstraints constraints) {
          return Stack(
            children: <Widget>[
              Positioned.fill(
                child: DecoratedBox(
                  decoration: BoxDecoration(
                    color: widget.trackColor,
                    borderRadius: BorderRadius.circular(widget.borderRadius),
                  ),
                ),
              ),
              TweenAnimationBuilder<double>(
                tween: Tween<double>(begin: 0, end: safeValue),
                duration: widget.duration,
                curve: Curves.easeOutCubic,
                builder: (BuildContext context, double animatedValue, _) {
                  final double width = math.max(0, constraints.maxWidth * animatedValue);

                  return ClipRRect(
                    borderRadius: BorderRadius.circular(widget.borderRadius),
                    child: Align(
                      alignment: Alignment.centerLeft,
                      child: SizedBox(
                        width: width,
                        child: Stack(
                          children: <Widget>[
                            Positioned.fill(
                              child: DecoratedBox(
                                decoration: BoxDecoration(
                                  gradient: LinearGradient(
                                    begin: Alignment.centerLeft,
                                    end: Alignment.centerRight,
                                    colors: widget.gradientColors,
                                  ),
                                  boxShadow: <BoxShadow>[
                                    BoxShadow(
                                      color: widget.glowColor,
                                      blurRadius: 12,
                                      spreadRadius: 0.5,
                                      offset: const Offset(0, 0),
                                    ),
                                  ],
                                ),
                              ),
                            ),
                            Positioned.fill(
                              child: AnimatedBuilder(
                                animation: _shimmerController,
                                builder: (BuildContext context, _) {
                                  final double shimmerWidth = math.max(24, widget.height * 2.2);
                                  final double x = (-shimmerWidth) +
                                      (_shimmerController.value * (width + shimmerWidth * 2));

                                  return Stack(
                                    children: <Widget>[
                                      Transform.translate(
                                        offset: Offset(x, 0),
                                        child: Container(
                                          width: shimmerWidth,
                                          decoration: BoxDecoration(
                                            gradient: LinearGradient(
                                              begin: Alignment.centerLeft,
                                              end: Alignment.centerRight,
                                              colors: <Color>[
                                                Colors.white.withValues(alpha: 0),
                                                Colors.white.withValues(alpha: 0.45),
                                                Colors.white.withValues(alpha: 0),
                                              ],
                                            ),
                                          ),
                                        ),
                                      ),
                                    ],
                                  );
                                },
                              ),
                            ),
                          ],
                        ),
                      ),
                    ),
                  );
                },
              ),
            ],
          );
        },
      ),
    );
  }
}
