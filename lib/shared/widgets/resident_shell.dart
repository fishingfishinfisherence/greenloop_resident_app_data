import 'package:flutter/material.dart';
import 'package:greenloop_resident_app/features/cart/presentation/cart_page.dart';
import 'package:greenloop_resident_app/features/community/presentation/community_page.dart';
import 'package:greenloop_resident_app/features/forest/presentation/forest_page.dart';
import 'package:greenloop_resident_app/features/profile/presentation/profile_page.dart';
import 'package:greenloop_resident_app/features/recycle/presentation/recycle_page.dart';
import 'package:greenloop_resident_app/features/rewards/presentation/rewards_page.dart';

class ResidentShell extends StatefulWidget {
  const ResidentShell({super.key});

  @override
  State<ResidentShell> createState() => _ResidentShellState();
}

class _ResidentShellState extends State<ResidentShell> {
  int _currentIndex = 0;
  final GlobalKey<ScaffoldState> _scaffoldKey = GlobalKey<ScaffoldState>();

  static const List<NavigationDestination> _destinations = <NavigationDestination>[
    NavigationDestination(icon: Icon(Icons.park_outlined), selectedIcon: Icon(Icons.park), label: 'Forest'),
    NavigationDestination(icon: Icon(Icons.recycling_outlined), selectedIcon: Icon(Icons.recycling), label: 'Recycle'),
    NavigationDestination(icon: Icon(Icons.local_shipping_outlined), selectedIcon: Icon(Icons.local_shipping), label: 'Cart'),
    NavigationDestination(icon: Icon(Icons.card_giftcard_outlined), selectedIcon: Icon(Icons.card_giftcard), label: 'Rewards'),
    NavigationDestination(icon: Icon(Icons.groups_outlined), selectedIcon: Icon(Icons.groups), label: 'Community'),
  ];

  @override
  Widget build(BuildContext context) {
    final List<Widget> pages = <Widget>[
      ForestPage(onOpenDrawer: () => _scaffoldKey.currentState?.openDrawer()),
      const RecyclePage(),
      const CartPage(),
      const RewardsPage(),
      const CommunityPage(),
    ];

    return Scaffold(
      key: _scaffoldKey,
      body: IndexedStack(index: _currentIndex, children: pages),
      drawer: Drawer(
        child: SafeArea(
          child: Column(
            children: <Widget>[
              const ListTile(
                title: Text('GreenLoop Menu', style: TextStyle(fontWeight: FontWeight.w700)),
              ),
              const Divider(height: 1),
              ListTile(
                leading: const Icon(Icons.person_outline),
                title: const Text('用户信息'),
                onTap: () {
                  Navigator.of(context).pop();
                  Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => const ProfilePage()));
                },
              ),
            ],
          ),
        ),
      ),
      bottomNavigationBar: Container(
        margin: const EdgeInsets.fromLTRB(12, 0, 12, 12),
        decoration: BoxDecoration(
          color: const Color(0xEFFFFFFF),
          borderRadius: BorderRadius.circular(24),
          border: Border.all(color: const Color(0xFFD6C2D5)),
          boxShadow: const <BoxShadow>[
            BoxShadow(color: Color(0x24785078), blurRadius: 24, offset: Offset(0, 10)),
          ],
        ),
        child: NavigationBar(
          backgroundColor: Colors.transparent,
          indicatorColor: const Color(0xFFDDEADf),
          selectedIndex: _currentIndex,
          destinations: _destinations,
          onDestinationSelected: (int index) {
            setState(() {
              _currentIndex = index;
            });
          },
        ),
      ),
    );
  }
}
