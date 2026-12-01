import 'package:acme_pos_core/acme_pos_core.dart';
import 'package:test/test.dart';

void main() {
  group('Money', () {
    test('percent rounds half up to the minor unit', () {
      expect(const Money(1225).percent(1800), const Money(221));
      expect(const Money(1000).percent(1250), const Money(125));
      expect(const Money(1).percent(4999), const Money(0));
      expect(const Money(1).percent(5000), const Money(1));
    });

    test('percent refuses negative rates', () {
      expect(() => const Money(100).percent(-1), throwsArgumentError);
    });

    test('refuses to mix currencies', () {
      expect(
        () => const Money(100) + const Money(100, currency: 'EUR'),
        throwsArgumentError,
      );
    });

    test('compares amounts in the same currency', () {
      expect(const Money(500) > const Money(499), isTrue);
      expect(const Money(500) <= const Money(500), isTrue);
    });

    test('formats for logs', () {
      expect(const Money(1205).toString(), 'USD 12.05');
      expect(const Money(-1205).toString(), 'USD -12.05');
    });
  });
}
