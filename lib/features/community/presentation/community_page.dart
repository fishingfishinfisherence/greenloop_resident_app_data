import 'package:flutter/material.dart';
import 'package:fl_chart/fl_chart.dart';
import 'package:greenloop_resident_app/shared/widgets/ui_primitives.dart';

class CommunityPage extends StatelessWidget {
  const CommunityPage({super.key});

  @override
  Widget build(BuildContext context) {
    return AppPage(
      title: 'Community Achievements',
      children: <Widget>[
        const AppCard(
          child: Column(
            children: <Widget>[
              Row(
                children: <Widget>[
                  Expanded(child: _Kpi(title: '社区总回收量', value: '3,482.1 kg')),
                  SizedBox(width: 8),
                  Expanded(child: _Kpi(title: '活跃居民', value: '186')),
                ],
              ),
              SizedBox(height: 8),
              _Kpi(title: '累计奖励积分', value: '28,940'),
            ],
          ),
        ),
        const SectionTitle('Waste Type Donut (Demo)'),
        AppCard(
          child: SizedBox(
            height: 220,
            child: PieChart(
              PieChartData(
                centerSpaceRadius: 52,
                sectionsSpace: 2,
                sections: <PieChartSectionData>[
                  PieChartSectionData(value: 34, title: 'Paper', color: const Color(0xFFEFCFE3), radius: 56),
                  PieChartSectionData(value: 26, title: 'Plastic', color: const Color(0xFFE8C8DB), radius: 56),
                  PieChartSectionData(value: 18, title: 'Metal', color: const Color(0xFFE0BDDC), radius: 56),
                  PieChartSectionData(value: 12, title: 'Glass', color: const Color(0xFFF2E8F0), radius: 56),
                  PieChartSectionData(value: 10, title: 'Other', color: const Color(0xFFDCC8D8), radius: 56),
                ],
              ),
            ),
          ),
        ),
        const SectionTitle('Yearly Trend (Demo)'),
        AppCard(
          child: SizedBox(
            height: 220,
            child: LineChart(
              LineChartData(
                borderData: FlBorderData(show: false),
                gridData: FlGridData(
                  drawVerticalLine: false,
                  horizontalInterval: 50,
                  getDrawingHorizontalLine: (double value) => const FlLine(
                    color: Color(0x33B487A8),
                    strokeWidth: 1,
                  ),
                ),
                titlesData: FlTitlesData(
                  topTitles: const AxisTitles(sideTitles: SideTitles(showTitles: false)),
                  rightTitles: const AxisTitles(sideTitles: SideTitles(showTitles: false)),
                  leftTitles: AxisTitles(
                    sideTitles: SideTitles(
                      showTitles: true,
                      interval: 50,
                      reservedSize: 34,
                      getTitlesWidget: (double v, TitleMeta m) => Text(v.toInt().toString(), style: const TextStyle(fontSize: 10)),
                    ),
                  ),
                  bottomTitles: AxisTitles(
                    sideTitles: SideTitles(
                      showTitles: true,
                      interval: 1,
                      getTitlesWidget: (double v, TitleMeta m) {
                        const List<String> ms = <String>['J', 'F', 'M', 'A', 'M', 'J', 'J', 'A', 'S', 'O', 'N', 'D'];
                        final int idx = v.toInt();
                        if (idx < 0 || idx >= ms.length) {
                          return const SizedBox.shrink();
                        }
                        return Text(ms[idx], style: const TextStyle(fontSize: 10));
                      },
                    ),
                  ),
                ),
                lineBarsData: <LineChartBarData>[
                  LineChartBarData(
                    spots: const <FlSpot>[
                      FlSpot(0, 120),
                      FlSpot(1, 140),
                      FlSpot(2, 160),
                      FlSpot(3, 150),
                      FlSpot(4, 190),
                      FlSpot(5, 205),
                      FlSpot(6, 220),
                      FlSpot(7, 230),
                      FlSpot(8, 250),
                      FlSpot(9, 240),
                      FlSpot(10, 270),
                      FlSpot(11, 295),
                    ],
                    isCurved: true,
                    color: const Color(0xFF748A78),
                    barWidth: 3,
                    dotData: const FlDotData(show: false),
                    belowBarData: BarAreaData(
                      show: true,
                      gradient: const LinearGradient(
                        begin: Alignment.topCenter,
                        end: Alignment.bottomCenter,
                        colors: <Color>[Color(0x668FA38F), Color(0x0A8FA38F)],
                      ),
                    ),
                  ),
                ],
                minX: 0,
                maxX: 11,
                minY: 80,
                maxY: 320,
              ),
            ),
          ),
        ),
        const SectionTitle('Environmental Contribution'),
        const AppCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: <Widget>[
              Text('再生利用', style: TextStyle(fontWeight: FontWeight.w700)),
              SizedBox(height: 6),
              Text('回收物进入再生链路，减少填埋与焚烧压力。'),
              SizedBox(height: 12),
              Text('节约了什么（估算）', style: TextStyle(fontWeight: FontWeight.w700)),
              SizedBox(height: 6),
              Text('约节水 124 吨、节电 8,460 kWh（演示值）。'),
            ],
          ),
        ),
      ],
    );
  }
}

class _Kpi extends StatelessWidget {
  const _Kpi({required this.title, required this.value});

  final String title;
  final String value;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(10),
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(12),
        color: const Color(0xFFF8FAFD),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: <Widget>[
          Text(title, style: Theme.of(context).textTheme.bodySmall),
          const SizedBox(height: 4),
          Text(value, style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w700)),
        ],
      ),
    );
  }
}
