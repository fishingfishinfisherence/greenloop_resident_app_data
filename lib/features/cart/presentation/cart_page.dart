import 'package:flutter/material.dart';
import 'package:greenloop_resident_app/shared/widgets/ui_primitives.dart';

class CartPage extends StatefulWidget {
  const CartPage({super.key});

  @override
  State<CartPage> createState() => _CartPageState();
}

class _CartPageState extends State<CartPage> {
  String _mapMode = '3D';
  String _focusCart = 'Cart A';
  bool _following = false;

  @override
  Widget build(BuildContext context) {
    return AppPage(
      title: 'Recycle Cart Live Map',
      children: <Widget>[
        AppCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: <Widget>[
              Text('香港区域地图（$_mapMode） • 当前焦点：$_focusCart'),
              const SizedBox(height: 10),
              Container(
                height: 280,
                decoration: BoxDecoration(
                  borderRadius: BorderRadius.circular(12),
                  gradient: const LinearGradient(
                    colors: <Color>[Color(0xFFE6ECFF), Color(0xFFEAF6FF), Color(0xFFF6FBFF)],
                    begin: Alignment.topLeft,
                    end: Alignment.bottomRight,
                  ),
                  border: Border.all(color: const Color(0xFFCFD9EC)),
                ),
                child: Center(
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    children: <Widget>[
                      const Icon(Icons.map_outlined, size: 64, color: Color(0xFF44618F)),
                      const SizedBox(height: 8),
                      Text(_following ? '正在跟踪 $_focusCart' : '地图主画布区域'),
                    ],
                  ),
                ),
              ),
              const SizedBox(height: 10),
              Row(
                children: <Widget>[
                  Expanded(
                    child: OutlinedButton(
                      onPressed: _followCart,
                      child: Text(_following ? '停止跟车' : '跟车'),
                    ),
                  ),
                  const SizedBox(width: 8),
                  Expanded(
                    child: OutlinedButton(
                      onPressed: _overview,
                      child: const Text('全览'),
                    ),
                  ),
                  const SizedBox(width: 8),
                  Expanded(
                    child: OutlinedButton(
                      onPressed: _toggleMapMode,
                      child: Text(_mapMode == '3D' ? '切 2D' : '切 3D'),
                    ),
                  ),
                ],
              ),
            ],
          ),
        ),
        const SectionTitle('车辆进度'),
        const AppCard(
          child: Column(
            children: <Widget>[
              _CartProgress(name: 'Cart A', percent: 0.42),
              SizedBox(height: 10),
              _CartProgress(name: 'Cart B', percent: 0.68),
              SizedBox(height: 10),
              _CartProgress(name: 'Cart C', percent: 0.21),
            ],
          ),
        ),
      ],
    );
  }

  void _followCart() {
    setState(() {
      _following = !_following;
      _focusCart = _following ? 'Cart B' : 'Cart A';
    });
    _toast(_following ? '已开始跟车：$_focusCart' : '已停止跟车');
  }

  void _overview() {
    setState(() {
      _following = false;
      _focusCart = 'All Carts';
    });
    _toast('地图已切换到全览');
  }

  void _toggleMapMode() {
    setState(() {
      _mapMode = _mapMode == '3D' ? '2D' : '3D';
    });
    _toast('已切换到 $_mapMode 模式');
  }

  void _toast(String message) {
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(message)));
  }
}

class _CartProgress extends StatelessWidget {
  const _CartProgress({required this.name, required this.percent});

  final String name;
  final double percent;

  @override
  Widget build(BuildContext context) {
    return Column(
      children: <Widget>[
        Row(
          children: <Widget>[
            Text(name),
            const Spacer(),
            Text('${(percent * 100).toStringAsFixed(0)}%'),
          ],
        ),
        const SizedBox(height: 6),
        LinearProgressIndicator(
          value: percent,
          minHeight: 8,
          backgroundColor: const Color(0xFFE3EAF8),
          color: const Color(0xFF748A78),
        ),
      ],
    );
  }
}
