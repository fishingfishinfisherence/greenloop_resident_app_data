import 'package:flutter/material.dart';
import 'package:greenloop_resident_app/shared/services/resident_wallet.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:greenloop_resident_app/shared/widgets/resident_shell.dart';

class GreenLoopApp extends StatefulWidget {
  const GreenLoopApp({super.key});

  @override
  State<GreenLoopApp> createState() => _GreenLoopAppState();
}

class _GreenLoopAppState extends State<GreenLoopApp> {
  final ResidentWallet _wallet = ResidentWallet();

  @override
  void dispose() {
    _wallet.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final ColorScheme scheme = ColorScheme.fromSeed(
      seedColor: const Color(0xFF8FA38F),
      primary: const Color(0xFF8FA38F),
      secondary: const Color(0xFFC4A88A),
      surface: const Color(0xFFFFFCFE),
      brightness: Brightness.light,
    );

    return MaterialApp(
      debugShowCheckedModeBanner: false,
      title: 'GreenLoop Resident',
      scrollBehavior: const _AppNoJellyScrollBehavior(),
      theme: ThemeData(
        colorScheme: scheme,
        useMaterial3: true,
        scaffoldBackgroundColor: const Color(0xFFFFE5EC),
        textTheme: GoogleFonts.plusJakartaSansTextTheme(),
        cardTheme: CardThemeData(
          elevation: 0,
          color: const Color(0xFFFFFCFE),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(18),
            side: const BorderSide(color: Color(0xFFDBC7D8), width: 1),
          ),
        ),
        inputDecorationTheme: InputDecorationTheme(
          filled: true,
          fillColor: const Color(0xFFFFFCFE),
          contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 13),
          border: OutlineInputBorder(
            borderRadius: BorderRadius.circular(14),
            borderSide: const BorderSide(color: Color(0xFFD1BED5)),
          ),
          enabledBorder: OutlineInputBorder(
            borderRadius: BorderRadius.circular(14),
            borderSide: const BorderSide(color: Color(0xFFD1BED5)),
          ),
          focusedBorder: OutlineInputBorder(
            borderRadius: BorderRadius.circular(14),
            borderSide: BorderSide(color: scheme.primary, width: 1.4),
          ),
        ),
        outlinedButtonTheme: OutlinedButtonThemeData(
          style: OutlinedButton.styleFrom(
            shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
            side: const BorderSide(color: Color(0xFFD1BED5)),
            padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
            foregroundColor: const Color(0xFF4A4642),
          ),
        ),
        filledButtonTheme: FilledButtonThemeData(
          style: FilledButton.styleFrom(
            backgroundColor: const Color(0xFF748A78),
            foregroundColor: const Color(0xFFFFFBF6),
            shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 13),
          ),
        ),
        elevatedButtonTheme: ElevatedButtonThemeData(
          style: ElevatedButton.styleFrom(
            shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 13),
          ),
        ),
      ),
      builder: (context, child) => WalletScope(wallet: _wallet, child: child!),
      home: const ResidentShell(),
    );
  }
}

class _AppNoJellyScrollBehavior extends MaterialScrollBehavior {
  const _AppNoJellyScrollBehavior();

  @override
  Widget buildOverscrollIndicator(BuildContext context, Widget child, ScrollableDetails details) {
    return child;
  }

  @override
  ScrollPhysics getScrollPhysics(BuildContext context) {
    return const ClampingScrollPhysics();
  }
}
