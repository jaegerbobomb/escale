import 'package:flet/flet.dart';

import 'share.dart';

class Extension extends FletExtension {
  @override
  FletService? createService(Control control) {
    switch (control.type) {
      case "EscaleShare":
        return EscaleShareService(control: control);
      default:
        return null;
    }
  }
}
