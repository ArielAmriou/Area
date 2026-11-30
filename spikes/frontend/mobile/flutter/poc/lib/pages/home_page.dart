import 'package:material_ui/material_ui.dart';

class HomePage extends StatelessWidget {
  const HomePage({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Home')),
      body: Center(
        child: OutlinedButton(
          onPressed: () => Navigator.pushNamed(context, '/test'),
          child: const Text('Test'),
        ),
      ),
    );
  }
}
