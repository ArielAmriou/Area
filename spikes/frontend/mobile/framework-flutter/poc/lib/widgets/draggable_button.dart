import 'package:flutter/gestures.dart' show DragStartBehavior;
import 'package:material_ui/material_ui.dart';

class DraggableButton extends StatefulWidget {
  const DraggableButton({
    super.key,
    required this.dragId,
    required this.label,
    required this.onPressed,
  });

  final String dragId;
  final String label;
  final VoidCallback? onPressed;

  static final Map<String, Offset> positions = {};

  @override
  State<DraggableButton> createState() => _DraggableButtonState();
}

class _DraggableButtonState extends State<DraggableButton> {
  late Offset _offset = DraggableButton.positions[widget.dragId] ?? Offset.zero;

  @override
  Widget build(BuildContext context) {
    return Transform.translate(
      offset: _offset,
      child: GestureDetector(
        dragStartBehavior: DragStartBehavior.down,
        onPanUpdate: (details) => setState(() {
          _offset += details.delta;
          DraggableButton.positions[widget.dragId] = _offset;
        }),
        child: OutlinedButton(
          onPressed: widget.onPressed,
          child: Text(widget.label),
        ),
      ),
    );
  }
}
