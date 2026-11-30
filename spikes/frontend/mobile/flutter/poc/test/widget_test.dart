import 'package:flutter_test/flutter_test.dart';

import 'package:poc/main.dart';

void main() {
  testWidgets('Test button opens the test page', (tester) async {
    await tester.pumpWidget(const PocApp());
    expect(find.text('Home'), findsOneWidget);

    await tester.tap(find.text('Test'));
    await tester.pumpAndSettle();
    expect(find.text('Test page'), findsOneWidget);
  });
}
