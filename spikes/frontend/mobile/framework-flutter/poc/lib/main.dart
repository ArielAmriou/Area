import 'package:material_ui/material_ui.dart';

import 'pages/home_page.dart';
import 'pages/number_page.dart';
import 'pages/test_page.dart';

void main() {
  runApp(const PocApp());
}

class PocApp extends StatelessWidget {
  const PocApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'AREA mobile POC',
      theme: ThemeData(colorScheme: .fromSeed(seedColor: Colors.deepPurple)),
      initialRoute: '/',
      routes: {'/': (_) => const HomePage(), '/test': (_) => const TestPage()},
      onGenerateRoute: (settings) {
        final nb = int.tryParse(settings.name?.substring(1) ?? '');
        if (nb == null || nb < 1) return null;
        return MaterialPageRoute(
          settings: settings,
          builder: (_) => NumberPage(nb: nb),
        );
      },
    );
  }
}
