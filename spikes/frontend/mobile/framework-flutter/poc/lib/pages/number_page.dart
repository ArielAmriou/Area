import 'package:material_ui/material_ui.dart';

import '../widgets/draggable_button.dart';

class NumberPage extends StatelessWidget {
  const NumberPage({super.key, required this.nb});

  final int nb;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text('Page $nb')),
      body: SizedBox.expand(
        child: Row(
          mainAxisAlignment: .center,
          spacing: 8,
          children: [
            DraggableButton(
              onPressed: nb > 1
                  ? () => Navigator.pushReplacementNamed(context, '/${nb - 1}')
                  : null,
              dragId: 'prev',
              label: 'Prev',
            ),
            DraggableButton(
              onPressed: () =>
                  Navigator.pushReplacementNamed(context, '/${nb + 1}'),
              dragId: 'next',
              label: 'Next',
            ),
          ],
        ),
      ),
    );
  }
}
