import 'package:flutter_test/flutter_test.dart';
import 'package:jardam_mobile/phone.dart';

void main() {
  test('Телефон: без пробелов, дефисов и скобок, 0XXXXXXXXX в +996', () {
    expect(normalizePhone(' +996 (700) 12-34-56 '), '+996700123456');
    expect(normalizePhone('0700 123 456'), '+996700123456');
    expect(normalizePhone('0(700)123456'), '+996700123456');
    expect(normalizePhone('+996700123456'), '+996700123456');
  });

  test('То, что не похоже на номер, не меняется', () {
    expect(normalizePhone('citizen'), 'citizen');
    expect(normalizePhone('ivan-petrov'), 'ivan-petrov');
    expect(normalizePhone('0700'), '0700');
  });
}
