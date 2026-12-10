import 'package:flet/flet.dart';

import 'notify.dart';

class Extension extends FletExtension {
  @override
  FletService? createService(Control control) {
    switch (control.type) {
      case "EscaleNotify":
        return EscaleNotifyService(control: control);
      default:
        return null;
    }
  }
}
