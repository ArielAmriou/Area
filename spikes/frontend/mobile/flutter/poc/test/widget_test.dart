import 'package:flutter_test/flutter_test.dart';

import 'package:poc/main.dart';
import 'package:poc/widgets/draggable_button.dart';

void main() {
  setUp(DraggableButton.positions.clear);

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

  testWidgets('dragging a button moves it without navigating', (tester) async {
    await tester.pumpWidget(const PocApp());

    final before = tester.getCenter(find.text('Test'));
    await tester.drag(find.text('Test'), const Offset(100, 150));
    await tester.pumpAndSettle();

    expect(
      tester.getCenter(find.text('Test')),
      before + const Offset(100, 150),
    );
    expect(find.text('Home'), findsOneWidget);
  });

  testWidgets('a moved button keeps its place on the next page', (
    tester,
  ) async {
    await tester.pumpWidget(const PocApp());
    await tester.tap(find.text('Pages'));
    await tester.pumpAndSettle();

    await tester.drag(find.text('Next'), const Offset(0, 200));
    await tester.pumpAndSettle();
    final moved = tester.getCenter(find.text('Next'));

    await tester.tap(find.text('Next'));
    await tester.pumpAndSettle();
    expect(find.text('Page 2'), findsOneWidget);
    expect(tester.getCenter(find.text('Next')), moved);
  });
}
