import 'package:flutter_test/flutter_test.dart';
import 'package:pw180088/services/realtime_ws.dart';

void main() {
  test('opóźnienie reconnectu rośnie wykładniczo do 60 s', () {
    expect(nextWsReconnectDelaySeconds(0), 3);
    expect(nextWsReconnectDelaySeconds(1), 6);
    expect(nextWsReconnectDelaySeconds(2), 12);
    expect(nextWsReconnectDelaySeconds(3), 24);
    expect(nextWsReconnectDelaySeconds(4), 48);
    expect(nextWsReconnectDelaySeconds(5), 60);
    expect(nextWsReconnectDelaySeconds(6), 60);
    expect(nextWsReconnectDelaySeconds(100), 60);
  });
}
