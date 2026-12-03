import 'dart:async';

import 'package:flet/flet.dart';
import 'package:flutter/widgets.dart';
import 'package:receive_sharing_intent/receive_sharing_intent.dart';

/// Hands what other apps share to Escale to Python (S025b, ADR-0009): a share made
/// while Escale was closed, then each one made while it runs.
class EscaleShareService extends FletService {
  EscaleShareService({required super.control});

  StreamSubscription<List<SharedMediaFile>>? _shares;

  @override
  void init() {
    super.init();
    debugPrint("EscaleShareService(${control.id}).init");
    _shares = ReceiveSharingIntent.instance.getMediaStream().listen(
      _send,
      onError: (error) => debugPrint("EscaleShareService: $error"),
    );
    ReceiveSharingIntent.instance.getInitialMedia().then((items) {
      _send(items);
      ReceiveSharingIntent.instance.reset();
    });
  }

  void _send(List<SharedMediaFile> items) {
    if (items.isEmpty) {
      return;
    }
    control.triggerEvent("shared", {
      "items": items
          .map((item) => {
                "path": item.path,
                "type": item.type.value,
                "mime_type": item.mimeType,
              })
          .toList(),
    });
  }

  @override
  void dispose() {
    _shares?.cancel();
    _shares = null;
    super.dispose();
  }
}
