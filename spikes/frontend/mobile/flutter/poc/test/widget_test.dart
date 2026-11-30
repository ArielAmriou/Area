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

  testWidgets('Pages button opens page 1, Prev / Next move between pages', (
    tester,
  ) async {
    await tester.pumpWidget(const PocApp());

    await tester.tap(find.text('Pages'));
    await tester.pumpAndSettle();
    expect(find.text('Page 1'), findsOneWidget);

    await tester.tap(find.text('Prev'));
    await tester.pumpAndSettle();
    expect(find.text('Page 1'), findsOneWidget);

    await tester.tap(find.text('Next'));
    await tester.pumpAndSettle();
    expect(find.text('Page 2'), findsOneWidget);

    await tester.tap(find.text('Prev'));
    await tester.pumpAndSettle();
    expect(find.text('Page 1'), findsOneWidget);
  });
}
