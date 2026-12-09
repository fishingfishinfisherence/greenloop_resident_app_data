import 'dart:async';
import 'dart:math' as math;
import 'dart:ui';

import 'package:flutter/material.dart';
import 'package:greenloop_resident_app/features/forest/domain/forest_engine.dart';
import 'package:greenloop_resident_app/features/forest/domain/forest_models.dart';
import 'package:greenloop_resident_app/features/forest/presentation/widgets/forest_grid.dart';
import 'package:greenloop_resident_app/features/forest/presentation/widgets/forest_season_layer.dart';
import 'package:greenloop_resident_app/features/forest/presentation/widgets/forest_surprises_layer.dart';
import 'package:greenloop_resident_app/shared/services/resident_wallet.dart';
import 'package:greenloop_resident_app/shared/animation/firework_burst_overlay.dart';
import 'package:greenloop_resident_app/shared/widgets/glowing_progress_bar.dart';

class ForestPage extends StatefulWidget {
  const ForestPage({super.key, this.onOpenDrawer});

  final VoidCallback? onOpenDrawer;

  @override
  State<ForestPage> createState() => _ForestPageState();
}

class _ForestPageState extends State<ForestPage> with SingleTickerProviderStateMixin {
  late final AnimationController _ambientController;
  final math.Random _rng = math.Random();

  final List<ForestSlot> _slots = ForestEngine.seedSlots();
  final List<SurpriseItem> _surprises = <SurpriseItem>[];
  final Set<String> _claimedSurpriseIds = <String>{};

  final List<_FruitItem> _catalog = const <_FruitItem>[
    _FruitItem(name: 'Apple', emoji: '🍎'),
    _FruitItem(name: 'Pear', emoji: '🍐'),
    _FruitItem(name: 'Orange', emoji: '🍊'),
    _FruitItem(name: 'Banana', emoji: '🍌'),
    _FruitItem(name: 'Peach', emoji: '🍑'),
    _FruitItem(name: 'Cherry', emoji: '🍒'),
    _FruitItem(name: 'Kiwi', emoji: '🥝'),
    _FruitItem(name: 'Grape', emoji: '🍇'),
  ];

  int _selectedSlot = 3;
  ForestFilter _filter = ForestFilter.all;

  final int _nextStageNeed = 150;
  ResidentWallet get _wallet => WalletScope.of(context);
  DateTime _claimDay = DateUtils.dateOnly(DateTime.now());
  int _claimedToday = 0;
  int _surpriseSeq = 0;
  bool _lowPowerMode = false;
  bool _isNight = false;
  int _burstTrigger = 0;
  Timer? _surpriseTimer;

  static const int _dailySurpriseLimit = 3;

  ForestSlot get _activeSlot => _slots.firstWhere((ForestSlot s) => s.index == _selectedSlot);
  ForestTree? get _activeTree => _activeSlot.tree;
  double get _progress => _activeTree?.progress ?? 0;
  int get _currentPoints => ForestEngine.pointsForProgress(_progress, nextNeed: _nextStageNeed);
  ForestStage get _stage => ForestEngine.stageOf(_progress);
  int get _growingCount => _slots.where((ForestSlot s) => s.tree != null && !ForestEngine.isMature(s.tree!)).length;
  int get _matureCount => _slots.where((ForestSlot s) => s.tree != null && ForestEngine.isMature(s.tree!)).length;
  ForestSeason get _season => ForestEngine.seasonOfMonth(DateTime.now().month);

  List<_FruitItem> get _myFruits {
    final int count = math.max(1, _matureCount);
    return List<_FruitItem>.generate(count, (int i) => _catalog[i % _catalog.length]);
  }

  @override
  void initState() {
    super.initState();
    _ambientController = AnimationController(vsync: this, duration: const Duration(seconds: 5))..repeat();
    _startSurpriseTicker();
    _spawnSurprise();
  }

  @override
  void dispose() {
    _surpriseTimer?.cancel();
    _ambientController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final List<Color> bg = _isNight
        ? const <Color>[Color(0xFF3E5147), Color(0xFF4A5D52), Color(0xFF586A5D)]
        : const <Color>[Color(0xFF5E725E), Color(0xFF6A7D68), Color(0xFF748472)];

    return AnimatedBuilder(
      animation: _ambientController,
      builder: (BuildContext context, _) {
        return SingleChildScrollView(
          child: Column(
            children: <Widget>[
              Container(
                width: double.infinity,
                decoration: BoxDecoration(
                  gradient: LinearGradient(begin: Alignment.topCenter, end: Alignment.bottomCenter, colors: bg),
                ),
                child: _heroSection(),
              ),
              Container(
                width: double.infinity,
                padding: const EdgeInsets.fromLTRB(14, 16, 14, 16),
                decoration: const BoxDecoration(color: Color(0xFFFBEFF4)),
                child: Column(
                  children: <Widget>[
                    _harvestBanner(),
                    const SizedBox(height: 12),
                    Row(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: <Widget>[
                        Expanded(child: _fruitCatalogCard()),
                        const SizedBox(width: 10),
                        Expanded(child: _myFruitCard()),
                      ],
                    ),
                    const SizedBox(height: 12),
                    _communityForestCard(),
                  ],
                ),
              ),
            ],
          ),
        );
      },
    );
  }

  Widget _heroSection() {
    return Stack(
      clipBehavior: Clip.none,
      children: <Widget>[
        const Positioned.fill(child: _StripeOverlay()),
        Positioned.fill(
          child: ForestSeasonLayer(
            season: _season,
            lowPower: _lowPowerMode,
            animationValue: _ambientController.value,
          ),
        ),
        if (!_lowPowerMode) Positioned.fill(child: IgnorePointer(child: _FireflyLayer(t: _ambientController.value))),
        Positioned.fill(child: FireworkBurstOverlay(trigger: _burstTrigger)),
        SafeArea(
          bottom: false,
          child: Padding(
            padding: const EdgeInsets.fromLTRB(16, 6, 16, 14),
            child: Column(
              children: <Widget>[
                _topBar(),
                const SizedBox(height: 8),
                _treeCenter(),
                const SizedBox(height: 12),
                _progressPanel(),
                const SizedBox(height: 10),
                _filterBar(),
                const SizedBox(height: 10),
                SizedBox(
                  height: 284,
                  child: Stack(
                    children: <Widget>[
                      ForestGrid(
                        slots: _slots,
                        selectedSlot: _selectedSlot,
                        filter: _filter,
                        onSlotTap: _onSlotTap,
                      ),
                      ForestSurprisesLayer(items: _surprises, onClaim: _claimSurprise),
                    ],
                  ),
                ),
                const SizedBox(height: 12),
                _actionArea(),
              ],
            ),
          ),
        ),
      ],
    );
  }

  Widget _topBar() {
    return Row(
      children: <Widget>[
        _roundIconButton(
          icon: Icons.menu,
          onTap: () {
            if (widget.onOpenDrawer != null) {
              widget.onOpenDrawer!();
            } else {
              _toast('侧边菜单不可用');
            }
          },
        ),
        const Spacer(),
        const Text(
          '我的森林',
          style: TextStyle(color: Color(0xFFF2F4E9), fontWeight: FontWeight.w700, fontSize: 18),
        ),
        const Spacer(),
        _roundIconButton(
          icon: _isNight ? Icons.dark_mode_outlined : Icons.wb_sunny_outlined,
          onTap: () => setState(() => _isNight = !_isNight),
        ),
      ],
    );
  }

  Widget _roundIconButton({required IconData icon, required VoidCallback onTap}) {
    return InkWell(
      borderRadius: BorderRadius.circular(18),
      onTap: onTap,
      child: Container(
        width: 42,
        height: 42,
        decoration: BoxDecoration(
          borderRadius: BorderRadius.circular(18),
          color: const Color(0x227A8B78),
          border: Border.all(color: const Color(0x55DEE8D6), width: 0.9),
        ),
        child: Icon(icon, color: const Color(0xFFFFB6A8), size: 20),
      ),
    );
  }

  Widget _treeCenter() {
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 12),
      child: SizedBox(
        height: 286,
        child: Center(
          child: TreeProgressWidget(
            progress: _progress,
            label: '${(_progress * 100).round()}%',
          ),
        ),
      ),
    );
  }

  Widget _progressPanel() {
    return ClipRRect(
      borderRadius: BorderRadius.circular(24),
      child: BackdropFilter(
        filter: ImageFilter.blur(sigmaX: 12, sigmaY: 12),
        child: Container(
          width: double.infinity,
          padding: const EdgeInsets.fromLTRB(14, 12, 14, 12),
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(24),
            color: Colors.white.withValues(alpha: 0.10),
            border: Border.all(color: Colors.white.withValues(alpha: 0.35), width: 0.8),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: <Widget>[
              Row(
                children: <Widget>[
                  Text(
                    ForestEngine.stageLabel(_stage),
                    style: const TextStyle(color: Color(0xFFF1F3E9), fontWeight: FontWeight.w700, fontSize: 21),
                  ),
                  const SizedBox(width: 6),
                  const Icon(Icons.change_history, size: 12, color: Color(0xFFFFAB95)),
                  const Spacer(),
                  Text(
                    '$_currentPoints / $_nextStageNeed',
                    style: const TextStyle(color: Color(0xFFE2E8DC), fontWeight: FontWeight.w700, fontSize: 18),
                  ),
                ],
              ),
              const SizedBox(height: 8),
              GlowingProgressBar(
                value: _progress,
                height: 12,
                trackColor: const Color(0x55C8D1C1),
                gradientColors: const <Color>[Color(0xFFFFB8A4), Color(0xFFFF8D76)],
                glowColor: const Color(0x66FF9A84),
              ),
              const SizedBox(height: 8),
              Text(
                '当前积分：$_currentPoints  •  下一阶段所需：$_nextStageNeed',
                style: const TextStyle(color: Color(0xFFDDE5D6), fontWeight: FontWeight.w600, fontSize: 13),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _filterBar() {
    Widget chip({required String label, required ForestFilter value}) {
      final bool selected = _filter == value;
      return ChoiceChip(
        label: Text(label),
        selected: selected,
        onSelected: (_) => setState(() => _filter = value),
        selectedColor: const Color(0xFFCAD8CA),
        backgroundColor: const Color(0xFFF7F6F9),
        side: BorderSide(color: selected ? const Color(0xFFBFD0BF) : const Color(0xFFE4E4E8)),
        labelStyle: TextStyle(
          color: selected ? const Color(0xFF3F5548) : const Color(0xFFB8B8BE),
          fontWeight: FontWeight.w700,
          fontSize: 15,
        ),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
      );
    }

    return Container(
      width: double.infinity,
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(16),
        color: const Color(0x1FFFFFFF),
        border: Border.all(color: const Color(0x66D8E2D1)),
      ),
      child: Column(
        children: <Widget>[
          Wrap(
            spacing: 8,
            runSpacing: 4,
            children: <Widget>[
              chip(label: 'All', value: ForestFilter.all),
              chip(label: 'Growing', value: ForestFilter.growing),
              chip(label: 'Mature', value: ForestFilter.mature),
            ],
          ),
          const SizedBox(height: 8),
          Row(
            children: <Widget>[
              Text(
                'G$_growingCount • M$_matureCount • S$_claimedToday/$_dailySurpriseLimit',
                style: const TextStyle(color: Color(0xFFEAF0E2), fontWeight: FontWeight.w700, fontSize: 13),
              ),
              const Spacer(),
              const Text('LP', style: TextStyle(color: Color(0xFFEAF0E2), fontWeight: FontWeight.w700, fontSize: 12)),
              Switch(
                value: _lowPowerMode,
                onChanged: _setLowPowerMode,
                activeThumbColor: const Color(0xFFFFBCA6),
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _actionArea() {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.fromLTRB(10, 10, 10, 12),
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(20),
        color: Colors.white.withValues(alpha: 0.08),
        border: Border.all(color: Colors.white.withValues(alpha: 0.20), width: 0.8),
      ),
      child: Column(
        children: <Widget>[
          _actionButton(
            icon: _stage == ForestStage.mature ? Icons.eco : Icons.water_drop,
            title: _stage == ForestStage.mature
                ? (_wallet.hasHarvested(_activeTree!.id) ? '已收获' : '收获 1 枚代币')
                : '浇水（8 滴）',
            filled: true,
            onTap: _activeTree == null || _wallet.hasHarvested(_activeTree!.id) ? null : _tendTree,
          ),
          const SizedBox(height: 8),
          _actionButton(
            icon: Icons.bar_chart,
            title: '查看森林',
            filled: false,
            onTap: _showForestDetailSheet,
          ),
        ],
      ),
    );
  }

  Widget _actionButton({
    required IconData icon,
    required String title,
    required bool filled,
    required VoidCallback? onTap,
  }) {
    return SizedBox(
      width: double.infinity,
      child: Material(
        color: Colors.transparent,
        borderRadius: BorderRadius.circular(18),
        child: InkWell(
          borderRadius: BorderRadius.circular(18),
          onTap: onTap,
          child: Ink(
            height: 50,
            decoration: BoxDecoration(
              borderRadius: BorderRadius.circular(18),
              gradient: filled ? const LinearGradient(colors: <Color>[Color(0x447E9481), Color(0x338FA58F)]) : null,
              border: Border.all(color: const Color(0x66DBE4D3), width: 1.2),
            ),
            child: Center(
              child: Row(
                mainAxisSize: MainAxisSize.min,
                children: <Widget>[
                  Icon(icon, size: 18, color: const Color(0xFFF0F2E7)),
                  const SizedBox(width: 10),
                  Text(
                    title,
                    style: const TextStyle(color: Color(0xFFF0F2E7), fontSize: 18, fontWeight: FontWeight.w700),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }

  Widget _harvestBanner() {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(20),
        gradient: const LinearGradient(
          begin: Alignment.centerLeft,
          end: Alignment.centerRight,
          colors: <Color>[Color(0xFFFFE4CE), Color(0xFFE7F5DC)],
        ),
      ),
      child: const Row(
        children: <Widget>[
          Icon(Icons.eco_outlined, color: Color(0xFF607C61), size: 18),
          SizedBox(width: 8),
          Text('Harvest Food', style: TextStyle(color: Color(0xFF5A6458), fontWeight: FontWeight.w800, fontSize: 16)),
        ],
      ),
    );
  }

  Widget _fruitCatalogCard() {
    return _floatingCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: <Widget>[
          const Text('果实图鉴', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 15, color: Color(0xFF4E4E54))),
          const SizedBox(height: 8),
          GridView.builder(
            itemCount: _catalog.length,
            shrinkWrap: true,
            physics: const NeverScrollableScrollPhysics(),
            gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
              crossAxisCount: 3,
              mainAxisSpacing: 8,
              crossAxisSpacing: 8,
              childAspectRatio: 0.75,
            ),
            itemBuilder: (BuildContext context, int i) {
              final _FruitItem item = _catalog[i];
              return Container(
                padding: const EdgeInsets.symmetric(vertical: 6, horizontal: 6),
                decoration: BoxDecoration(
                  color: Colors.white,
                  borderRadius: BorderRadius.circular(12),
                  boxShadow: <BoxShadow>[
                    BoxShadow(
                      color: Colors.black.withValues(alpha: 0.03),
                      blurRadius: 10,
                      spreadRadius: 1,
                      offset: const Offset(0, 2),
                    ),
                  ],
                ),
                child: Column(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: <Widget>[
                    Text(item.emoji, style: const TextStyle(fontSize: 18)),
                    const SizedBox(height: 4),
                    Text(
                      item.name,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      textAlign: TextAlign.center,
                      style: const TextStyle(fontSize: 10, height: 1.1, color: Color(0xFF70707A)),
                    ),
                  ],
                ),
              );
            },
          ),
        ],
      ),
    );
  }

  Widget _myFruitCard() {
    return _floatingCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: <Widget>[
          const Text('我的水果', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 15, color: Color(0xFF4E4E54))),
          const SizedBox(height: 8),
          ..._myFruits.map(
            (_FruitItem item) => Container(
              margin: const EdgeInsets.only(bottom: 8),
              padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
              decoration: BoxDecoration(
                color: Colors.white,
                borderRadius: BorderRadius.circular(12),
                boxShadow: <BoxShadow>[
                  BoxShadow(
                    color: Colors.black.withValues(alpha: 0.03),
                    blurRadius: 10,
                    spreadRadius: 1,
                    offset: const Offset(0, 2),
                  ),
                ],
              ),
              child: Row(
                children: <Widget>[
                  Text(item.emoji, style: const TextStyle(fontSize: 18)),
                  const SizedBox(width: 8),
                  Expanded(child: Text(item.name, style: const TextStyle(color: Color(0xFF606067)))),
                ],
              ),
            ),
          ),
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
            decoration: BoxDecoration(
              color: const Color(0xFFF4F5F8),
              borderRadius: BorderRadius.circular(12),
            ),
            child: Text('Harvest Token: ${_wallet.tokens}', style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 12)),
          ),
        ],
      ),
    );
  }

  Widget _communityForestCard() {
    return _floatingCard(
      child: ClipRRect(
        borderRadius: BorderRadius.circular(16),
        child: Container(
          height: 260,
          decoration: const BoxDecoration(
            gradient: LinearGradient(
              begin: Alignment.topCenter,
              end: Alignment.bottomCenter,
              colors: <Color>[Color(0xFFD5CAE7), Color(0xFFE9D3E6), Color(0xFFB7D7D2), Color(0xFF64AFA1)],
            ),
          ),
          child: Stack(
            children: <Widget>[
              Positioned(
                right: -20,
                top: -12,
                child: Container(
                  width: 164,
                  height: 164,
                  decoration: const BoxDecoration(color: Color(0x35F3E8FF), shape: BoxShape.circle),
                ),
              ),
              Positioned(
                right: 14,
                top: 12,
                child: Container(
                  width: 98,
                  height: 98,
                  decoration: const BoxDecoration(color: Color(0x33F8EAD5), shape: BoxShape.circle),
                ),
              ),
              Positioned(
                right: 42,
                top: 38,
                child: Container(
                  width: 40,
                  height: 40,
                  decoration: const BoxDecoration(color: Color(0xDDF5F3EA), shape: BoxShape.circle),
                ),
              ),
              Positioned(
                left: 10,
                right: 10,
                top: 10,
                child: Container(
                  padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
                  decoration: BoxDecoration(
                    color: Colors.white.withValues(alpha: 0.85),
                    borderRadius: BorderRadius.circular(12),
                  ),
                  child: const Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: <Widget>[
                      Text('梦境社区林 Dream Grove', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 14, color: Color(0xFF4F4362))),
                      SizedBox(height: 2),
                      Text('悬停查看姓名 · 近景带柔光铭牌', style: TextStyle(fontSize: 11, color: Color(0xFF6F6880))),
                    ],
                  ),
                ),
              ),
              Positioned(
                left: -10,
                right: -10,
                top: 86,
                child: Container(
                  height: 36,
                  decoration: const BoxDecoration(
                    color: Color(0x33D8C5E5),
                    borderRadius: BorderRadius.all(Radius.elliptical(340, 50)),
                  ),
                ),
              ),
              Positioned(
                left: -28,
                right: -28,
                top: 108,
                child: Container(
                  height: 44,
                  decoration: const BoxDecoration(
                    color: Color(0x29CFC4DE),
                    borderRadius: BorderRadius.all(Radius.elliptical(420, 54)),
                  ),
                ),
              ),
              Positioned(
                left: 0,
                right: 0,
                top: 124,
                child: Container(
                  height: 2,
                  decoration: BoxDecoration(
                    color: const Color(0x88E8EFF1),
                    borderRadius: BorderRadius.circular(999),
                  ),
                ),
              ),
              Positioned(
                left: -10,
                right: -10,
                top: 132,
                child: Container(
                  height: 72,
                  decoration: const BoxDecoration(
                    color: Color(0x33A5C8C1),
                    borderRadius: BorderRadius.all(Radius.elliptical(420, 54)),
                  ),
                ),
              ),
              Positioned(
                left: 0,
                right: 0,
                bottom: 18,
                child: SizedBox(
                  height: 62,
                  child: Row(
                    mainAxisAlignment: MainAxisAlignment.spaceEvenly,
                    children: List<Widget>.generate(20, (int i) {
                      return Container(
                        width: 10,
                        height: 12 + (i % 4) * 3,
                        decoration: BoxDecoration(
                          color: const Color(0x336D9B90),
                          borderRadius: BorderRadius.circular(999),
                        ),
                      );
                    }),
                  ),
                ),
              ),
              Positioned(
                left: 22,
                right: 22,
                bottom: 108,
                child: Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: <Widget>[
                    _dreamTree(18, 11, const Color(0x6686A3A1), const Color(0x66788D8D)),
                    _dreamTree(16, 10, const Color(0x6696B2AF), const Color(0x66788D8D)),
                    _dreamTree(20, 12, const Color(0x667B9B97), const Color(0x66788D8D)),
                    _dreamTree(17, 10, const Color(0x6699C5BD), const Color(0x66788D8D)),
                    _dreamTree(16, 10, const Color(0x66A6CEC8), const Color(0x66788D8D)),
                    _dreamTree(18, 11, const Color(0x667F9F9C), const Color(0x66788D8D)),
                    _dreamTree(17, 10, const Color(0x6688A8A5), const Color(0x66788D8D)),
                    _dreamTree(21, 13, const Color(0x6682A39F), const Color(0x66788D8D)),
                    _dreamTree(16, 10, const Color(0x6694B6B2), const Color(0x66788D8D)),
                  ],
                ),
              ),
              Positioned(
                left: 0,
                right: 0,
                bottom: 60,
                child: Container(height: 2, color: const Color(0x88D7E9E7)),
              ),
              Positioned(
                left: 0,
                right: 0,
                bottom: 0,
                child: Container(
                  height: 58,
                  decoration: const BoxDecoration(
                    gradient: LinearGradient(
                      begin: Alignment.topCenter,
                      end: Alignment.bottomCenter,
                      colors: <Color>[Color(0x5589C9C2), Color(0xAA4F9F97)],
                    ),
                  ),
                ),
              ),
              Positioned(
                left: 6,
                right: 6,
                bottom: 6,
                child: SizedBox(
                  height: 18,
                  child: Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: List<Widget>.generate(14, (int i) => _dreamReed()),
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _dreamTree(double crownSize, double trunkHeight, Color crownColor, Color trunkColor) {
    return Column(
      mainAxisSize: MainAxisSize.min,
      children: <Widget>[
        Row(
          mainAxisSize: MainAxisSize.min,
          children: <Widget>[
            Container(width: crownSize * 0.74, height: crownSize * 0.74, decoration: BoxDecoration(color: crownColor, shape: BoxShape.circle)),
            Transform.translate(
              offset: const Offset(-4, 0),
              child: Container(width: crownSize, height: crownSize, decoration: BoxDecoration(color: crownColor, shape: BoxShape.circle)),
            ),
          ],
        ),
        Container(
          width: 3.2,
          height: trunkHeight,
          decoration: BoxDecoration(color: trunkColor, borderRadius: BorderRadius.circular(999)),
        ),
      ],
    );
  }

  Widget _dreamReed() {
    return SizedBox(
      width: 16,
      child: Stack(
        clipBehavior: Clip.none,
        children: <Widget>[
          Positioned(
            left: 4,
            bottom: 0,
            child: Transform.rotate(
              angle: -0.25,
              child: Container(width: 2, height: 16, decoration: BoxDecoration(color: const Color(0x33607D79), borderRadius: BorderRadius.circular(999))),
            ),
          ),
          Positioned(
            right: 4,
            bottom: 0,
            child: Transform.rotate(
              angle: 0.28,
              child: Container(width: 2, height: 14, decoration: BoxDecoration(color: const Color(0x33607D79), borderRadius: BorderRadius.circular(999))),
            ),
          ),
        ],
      ),
    );
  }

  Widget _floatingCard({required Widget child}) {
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
        boxShadow: <BoxShadow>[
          BoxShadow(
            color: Colors.black.withValues(alpha: 0.04),
            blurRadius: 20,
            spreadRadius: 2,
            offset: const Offset(0, 4),
          ),
        ],
      ),
      child: child,
    );
  }

  void _onSlotTap(int slotIndex) {
    setState(() {
      _selectedSlot = slotIndex;
    });
    if (_activeTree == null) {
      _plantTreeAt(slotIndex);
    }
  }

  void _plantTreeAt(int slotIndex) {
    final ForestSlot slot = _slots.firstWhere((ForestSlot s) => s.index == slotIndex);
    if (!slot.isEmpty) {
      return;
    }
    _replaceSlot(
      slotIndex,
      slot.copyWith(
        tree: ForestTree(
          id: 'tree_${slotIndex.toString().padLeft(2, '0')}',
          name: 'New Tree ${slotIndex + 1}',
          progress: 0.06,
        ),
      ),
    );
    _toast('已在槽位 ${slotIndex + 1} 种下新树');
  }

  void _tendTree() {
    final tree = _activeTree;
    if (tree == null) return;
    if (ForestEngine.isMature(tree)) {
      if (!_wallet.harvest(tree.id)) return;
      _toast('收获成功，已存入 1 枚代币');
    } else {
      if (!_wallet.water()) {
        _toast('水滴不足');
        return;
      }
      _replaceSlot(_selectedSlot, ForestEngine.applyGrowth(_activeSlot, gain: 0.12));
      _toast('已浇水');
    }
    setState(() => _burstTrigger++);
  }

  void _showForestDetailSheet() {
    showModalBottomSheet<void>(
      context: context,
      showDragHandle: true,
      backgroundColor: const Color(0xFFF8EEF4),
      builder: (BuildContext context) {
        return Padding(
          padding: const EdgeInsets.fromLTRB(16, 8, 16, 18),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: <Widget>[
              const Text('森林详情', style: TextStyle(fontWeight: FontWeight.w700, fontSize: 18)),
              const SizedBox(height: 8),
              Text('当前槽位: #${_selectedSlot + 1}'),
              Text('树状态: ${_activeTree == null ? 'Empty' : ForestEngine.stageLabel(_stage)}'),
              Text('当前积分: $_currentPoints / $_nextStageNeed'),
              Text('水滴余额: ${_wallet.drops}'),
              Text('Harvest tokens: ${_wallet.tokens}'),
            ],
          ),
        );
      },
    );
  }

  void _setLowPowerMode(bool value) {
    setState(() {
      _lowPowerMode = value;
      if (_lowPowerMode) {
        _ambientController.stop();
        _ambientController.value = 0;
        _surpriseTimer?.cancel();
      } else {
        _ambientController.repeat();
        _startSurpriseTicker();
      }
    });
  }

  void _startSurpriseTicker() {
    _surpriseTimer?.cancel();
    if (_lowPowerMode) {
      return;
    }
    _surpriseTimer = Timer.periodic(const Duration(seconds: 7), (_) {
      if (!mounted) {
        return;
      }
      _spawnSurprise();
    });
  }

  void _resetQuotaIfNewDay() {
    final today = DateUtils.dateOnly(DateTime.now());
    if (today == _claimDay) return;
    setState(() {
      _claimDay = today;
      _claimedToday = 0;
      _claimedSurpriseIds.clear();
    });
  }

  void _spawnSurprise() {
    _resetQuotaIfNewDay();
    if (_claimedToday >= _dailySurpriseLimit || _surprises.length >= 3) {
      return;
    }
    final List<SurpriseType> pool = <SurpriseType>[SurpriseType.chest, SurpriseType.animal, SurpriseType.rainbow];
    final SurpriseType type = pool[_rng.nextInt(pool.length)];
    final SurpriseItem item = SurpriseItem(
      id: 's_${DateTime.now().millisecondsSinceEpoch}_${_surpriseSeq++}',
      type: type,
      rewardPoints: ForestEngine.rewardForSurprise(type),
      leftFactor: 0.06 + _rng.nextDouble() * 0.86,
      topFactor: 0.08 + _rng.nextDouble() * 0.72,
    );
    setState(() {
      _surprises.add(item);
    });
  }

  void _claimSurprise(SurpriseItem item) {
    _resetQuotaIfNewDay();
    if (!_surprises.contains(item) || _claimedSurpriseIds.contains(item.id)) {
      return;
    }
    if (_claimedToday >= _dailySurpriseLimit) {
      _toast('今日惊喜已达上限');
      return;
    }

    _claimedSurpriseIds.add(item.id);
    _wallet.creditSurprise(item.rewardPoints);
    setState(() {
      _surprises.removeWhere((SurpriseItem x) => x.id == item.id);
      _claimedToday += 1;
      if (_activeTree != null) {
        _replaceSlot(_selectedSlot, ForestEngine.applyGrowth(_activeSlot, gain: item.rewardPoints / 220.0));
      }
    });
    _toast('惊喜领取成功 +${item.rewardPoints}');
  }

  void _replaceSlot(int slotIndex, ForestSlot next) {
    final int i = _slots.indexWhere((ForestSlot s) => s.index == slotIndex);
    if (i >= 0) {
      _slots[i] = next;
    }
  }

  void _toast(String text) {
    if (!mounted) {
      return;
    }
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(text)));
  }
}

class TreeProgressWidget extends StatelessWidget {
  const TreeProgressWidget({
    super.key,
    required this.progress,
    required this.label,
  });

  final double progress;
  final String label;

  @override
  Widget build(BuildContext context) {
    final double clampedProgress = progress.clamp(0.0, 1.0);
    const double ringSize = 220;
    const double stroke = 8;

    return SizedBox(
      width: ringSize,
      height: ringSize,
      child: Stack(
        alignment: Alignment.center,
        children: <Widget>[
          SizedBox(
            width: ringSize,
            height: ringSize,
            child: DecoratedBox(
              decoration: BoxDecoration(
                shape: BoxShape.circle,
                border: Border.all(color: const Color(0x2EE0EAD8), width: stroke),
              ),
            ),
          ),
          SizedBox(
            width: ringSize,
            height: ringSize,
            child: TweenAnimationBuilder<double>(
              duration: const Duration(milliseconds: 550),
              tween: Tween<double>(begin: 0, end: clampedProgress),
              builder: (BuildContext context, double animatedValue, _) {
                return CustomPaint(
                  painter: _TreeProgressArcPainter(
                    progress: animatedValue,
                    color: const Color(0xFFFF9D87),
                    strokeWidth: stroke,
                  ),
                );
              },
            ),
          ),
          SizedBox(
            width: 132,
            height: 130,
            child: Stack(
              clipBehavior: Clip.none,
              alignment: Alignment.topCenter,
              children: <Widget>[
                SizedBox(
                  width: 120,
                  height: 100,
                  child: Stack(
                    alignment: Alignment.center,
                    children: <Widget>[
                      _leafAt(const Alignment(-0.55, 0.08), 52, const Color(0x668DA68B)),
                      _leafAt(const Alignment(0.56, 0.10), 50, const Color(0x6687A085)),
                      _leafAt(const Alignment(-0.04, -0.38), 58, const Color(0x779EB49D)),
                      _leafAt(const Alignment(-0.24, 0.32), 56, const Color(0x668AA388)),
                      _leafAt(const Alignment(0.26, 0.32), 56, const Color(0x6688A486)),
                      _leafAt(const Alignment(-0.10, -0.62), 34, const Color(0x66CFDCC8)),
                    ],
                  ),
                ),
                Positioned(
                  top: 72,
                  child: ClipPath(
                    clipper: _TrunkClipper(),
                    child: Container(
                      width: 34,
                      height: 46,
                      decoration: const BoxDecoration(
                        gradient: LinearGradient(
                          begin: Alignment.topCenter,
                          end: Alignment.bottomCenter,
                          colors: <Color>[Color(0xFF6C5245), Color(0xFF5C4337)],
                        ),
                      ),
                    ),
                  ),
                ),
              ],
            ),
          ),
          Positioned(
            bottom: 20,
            child: Text(
              label,
              style: const TextStyle(color: Color(0xFFEDEAE3), fontWeight: FontWeight.w700, fontSize: 22),
            ),
          ),
        ],
      ),
    );
  }

  Widget _leafAt(Alignment alignment, double size, Color color) {
    return Align(
      alignment: alignment,
      child: Container(
        width: size,
        height: size,
        decoration: BoxDecoration(
          color: color,
          shape: BoxShape.circle,
        ),
      ),
    );
  }
}

class _TreeProgressArcPainter extends CustomPainter {
  _TreeProgressArcPainter({
    required this.progress,
    required this.color,
    required this.strokeWidth,
  });

  final double progress;
  final Color color;
  final double strokeWidth;

  @override
  void paint(Canvas canvas, Size size) {
    final Paint paint = Paint()
      ..color = color
      ..style = PaintingStyle.stroke
      ..strokeWidth = strokeWidth
      ..strokeCap = StrokeCap.round;

    final Rect arcRect = Rect.fromLTWH(strokeWidth / 2, strokeWidth / 2, size.width - strokeWidth, size.height - strokeWidth);
    canvas.drawArc(arcRect, -math.pi / 2, (math.pi * 2) * progress, false, paint);
  }

  @override
  bool shouldRepaint(covariant _TreeProgressArcPainter oldDelegate) {
    return oldDelegate.progress != progress || oldDelegate.color != color || oldDelegate.strokeWidth != strokeWidth;
  }
}

class _StripeOverlay extends StatelessWidget {
  const _StripeOverlay();

  @override
  Widget build(BuildContext context) {
    return CustomPaint(painter: _StripePainter());
  }
}

class _StripePainter extends CustomPainter {
  @override
  void paint(Canvas canvas, Size size) {
    final Paint p = Paint()
      ..color = const Color(0x15DCE5D8)
      ..strokeWidth = 1;

    const double gap = 16;
    for (double x = -size.height; x < size.width; x += gap) {
      canvas.drawLine(Offset(x, 0), Offset(x + size.height, size.height), p);
    }
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}

class _FireflyLayer extends StatelessWidget {
  const _FireflyLayer({required this.t});

  final double t;

  @override
  Widget build(BuildContext context) {
    final math.Random r = math.Random(7);
    final List<Widget> dots = <Widget>[];

    for (int i = 0; i < 18; i++) {
      final double left = 20 + r.nextDouble() * 360;
      final double top = 90 + r.nextDouble() * 220;
      final double size = 3 + r.nextDouble() * 4;
      final double pulse = (math.sin((t * math.pi * 2) + i * 0.5) + 1) / 2;
      dots.add(
        Positioned(
          left: left,
          top: top,
          child: Opacity(
            opacity: 0.35 + pulse * 0.55,
            child: Container(
              width: size,
              height: size,
              decoration: BoxDecoration(
                color: const Color(0xFFBDE88E).withValues(alpha: 0.9),
                shape: BoxShape.circle,
                boxShadow: const <BoxShadow>[BoxShadow(color: Color(0x88BDE88E), blurRadius: 6, spreadRadius: 1)],
              ),
            ),
          ),
        ),
      );
    }
    return Stack(children: dots);
  }
}

class _TrunkClipper extends CustomClipper<Path> {
  @override
  Path getClip(Size size) {
    return Path()
      ..moveTo(size.width * 0.34, 0)
      ..lineTo(size.width * 0.66, 0)
      ..lineTo(size.width * 0.84, size.height)
      ..lineTo(size.width * 0.16, size.height)
      ..close();
  }

  @override
  bool shouldReclip(covariant CustomClipper<Path> oldClipper) => false;
}

class _FruitItem {
  const _FruitItem({required this.name, required this.emoji});

  final String name;
  final String emoji;
}
