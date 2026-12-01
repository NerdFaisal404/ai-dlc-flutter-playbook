import 'money.dart';
import 'order.dart';

/// What a tip percentage is applied to.
enum TipBase { subtotal, total }

/// Tip presets, custom tips and the tip cap for one venue.
class TipCalculator {
  const TipCalculator({
    this.base = TipBase.subtotal,
    this.presetsBasisPoints = const [1500, 1800, 2000],
    this.maxBasisPoints = 5000,
  });

  final TipBase base;
  final List<int> presetsBasisPoints;

  /// The largest custom tip allowed, as basis points of the tip base.
  final int maxBasisPoints;

  Money baseAmount(Order order) =>
      base == TipBase.subtotal ? order.subtotal : order.total;

  List<Money> presets(Order order) => [
        for (final bps in presetsBasisPoints) baseAmount(order).percent(bps),
      ];

  Money preset(Order order, int basisPoints) {
    if (!presetsBasisPoints.contains(basisPoints)) {
      throw ArgumentError.value(basisPoints, 'basisPoints', 'is not a configured preset');
    }
    return baseAmount(order).percent(basisPoints);
  }

  Money custom(Order order, Money amount) {
    if (amount.isNegative) {
      throw ArgumentError('A tip cannot be negative');
    }
    final cap = baseAmount(order).percent(maxBasisPoints);
    if (amount > cap) {
      throw TipTooLargeException(amount, cap);
    }
    return amount;
  }
}

class TipTooLargeException implements Exception {
  TipTooLargeException(this.requested, this.cap);

  final Money requested;
  final Money cap;

  @override
  String toString() => 'Tip $requested is over the cap of $cap';
}
