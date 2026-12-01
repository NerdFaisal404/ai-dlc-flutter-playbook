import 'package:acme_pos_core/acme_pos_core.dart';
import 'package:test/test.dart';

void main() {
  group('Order', () {
    test('taxes the subtotal once', () {
      final order = Order(
        items: const [
          LineItem(name: 'Flat white', unitPrice: Money(450), quantity: 2),
          LineItem(name: 'Croissant', unitPrice: Money(325)),
        ],
        taxBasisPoints: 800,
      );

      expect(order.subtotal, const Money(1225));
      expect(order.tax, const Money(98));
      expect(order.total, const Money(1323));
    });

    test('comped items cost nothing and add no tax', () {
      final order = Order(
        items: [
          const LineItem(name: 'Soup', unitPrice: Money(800)),
          const LineItem(name: 'Bread', unitPrice: Money(300)).comp(),
        ],
        taxBasisPoints: 1000,
      );

      expect(order.subtotal, const Money(800));
      expect(order.tax, const Money(80));
      expect(order.total, const Money(880));
    });

    test('needs at least one item', () {
      expect(() => Order(items: const []), throwsArgumentError);
    });

    test('refuses items priced in another currency', () {
      expect(
        () => Order(
          items: const [
            LineItem(name: 'Tea', unitPrice: Money(300, currency: 'EUR')),
          ],
        ),
        throwsArgumentError,
      );
    });
  });
}
