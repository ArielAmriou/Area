import 'package:material_ui/material_ui.dart';

class HomePage extends StatelessWidget {
  const HomePage({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Home')),
      body: Center(
        child: Row(
          mainAxisSize: .min,
          spacing: 8,
          children: [
            OutlinedButton(
              onPressed: () => Navigator.pushNamed(context, '/test'),
              child: const Text('Test'),
            ),
            OutlinedButton(
              onPressed: () => Navigator.pushNamed(context, '/1'),
              child: const Text('Pages'),
            ),
          ],
        ),
      ),
    );
  }
}
