import 'money.dart';

/// One line on an order.
class LineItem {
  const LineItem({
    required this.name,
    required this.unitPrice,
    this.quantity = 1,
    this.comped = false,
  });

  final String name;
  final Money unitPrice;
  final int quantity;

  /// A comped item is given away: it stays on the order but totals to zero.
  final bool comped;

  Money get total =>
      comped ? Money.zero(currency: unitPrice.currency) : unitPrice.times(quantity);

  LineItem comp() => LineItem(
        name: name,
        unitPrice: unitPrice,
        quantity: quantity,
        comped: true,
      );
}

/// An order. Tax is calculated once, on the subtotal.
class Order {
  Order({
    required this.items,
    this.taxBasisPoints = 0,
    this.currency = 'USD',
  }) {
    if (items.isEmpty) {
      throw ArgumentError('An order needs at least one item');
    }
    if (taxBasisPoints < 0) {
      throw ArgumentError.value(taxBasisPoints, 'taxBasisPoints', 'must be >= 0');
    }
    for (final item in items) {
      if (item.unitPrice.currency != currency) {
        throw ArgumentError('${item.name} is priced in ${item.unitPrice.currency}, '
            'but the order is in $currency');
      }
      if (item.quantity < 1) {
        throw ArgumentError('${item.name} has quantity ${item.quantity}');
      }
    }
  }

  final List<LineItem> items;
  final int taxBasisPoints;
  final String currency;

  Money get subtotal => items.fold<Money>(
        Money.zero(currency: currency),
        (sum, item) => sum + item.total,
      );

  Money get tax => subtotal.percent(taxBasisPoints);

  Money get total => subtotal + tax;
}
