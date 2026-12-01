import 'package:acme_pos_core/acme_pos_core.dart';
import 'package:test/test.dart';

void main() {
  // Subtotal 12.25, tax 0.98, total 13.23.
  final order = Order(
    items: const [
      LineItem(name: 'Flat white', unitPrice: Money(450), quantity: 2),
      LineItem(name: 'Croissant', unitPrice: Money(325)),
    ],
    taxBasisPoints: 800,
  );

  group('TipCalculator', () {
    test('tips on the subtotal by default, so tax is never tipped', () {
      // 18% of 12.25 is 2.205, which rounds half up to 2.21.
      expect(const TipCalculator().preset(order, 1800), const Money(221));
    });

    test('can tip on the total when a venue chooses that', () {
      const calc = TipCalculator(base: TipBase.total);
      // 20% of 13.23 is 2.646, which rounds to 2.65.
      expect(calc.preset(order, 2000), const Money(265));
    });

    test('lists presets in the configured order', () {
      expect(
        const TipCalculator().presets(order),
        const [Money(184), Money(221), Money(245)],
      );
    });

    test('rejects a preset that is not configured', () {
      expect(
        () => const TipCalculator().preset(order, 1234),
        throwsArgumentError,
      );
    });

    test('caps a custom tip at 50% of the base', () {
      const calc = TipCalculator();
      // 50% of 12.25 is 6.125, which rounds to 6.13.
      expect(calc.custom(order, const Money(613)), const Money(613));
      expect(
        () => calc.custom(order, const Money(614)),
        throwsA(isA<TipTooLargeException>()),
      );
    });

    test('refuses a negative tip', () {
      expect(
        () => const TipCalculator().custom(order, const Money(-1)),
        throwsArgumentError,
      );
    });
  });
}
