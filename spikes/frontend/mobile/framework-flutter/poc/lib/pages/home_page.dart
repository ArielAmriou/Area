import 'package:material_ui/material_ui.dart';

import '../widgets/draggable_button.dart';

class HomePage extends StatelessWidget {
  const HomePage({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Home')),
      body: SizedBox.expand(
        child: Row(
          mainAxisAlignment: .center,
          spacing: 8,
          children: [
            DraggableButton(
              onPressed: () => Navigator.pushNamed(context, '/test'),
              dragId: 'test',
              label: 'Test',
            ),
            DraggableButton(
              onPressed: () => Navigator.pushNamed(context, '/1'),
              dragId: 'pages',
              label: 'Pages',
            ),
          ],
        ),
      ),
    );
  }
}
