import 'package:material_ui/material_ui.dart';

class NumberPage extends StatelessWidget {
  const NumberPage({super.key, required this.nb});

  final int nb;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text('Page $nb')),
      body: Center(
        child: Row(
          mainAxisSize: .min,
          spacing: 8,
          children: [
            OutlinedButton(
              onPressed: nb > 1
                  ? () => Navigator.pushReplacementNamed(context, '/${nb - 1}')
                  : null,
              child: const Text('Prev'),
            ),
            OutlinedButton(
              onPressed: () =>
                  Navigator.pushReplacementNamed(context, '/${nb + 1}'),
              child: const Text('Next'),
            ),
          ],
        ),
      ),
    );
  }
}
