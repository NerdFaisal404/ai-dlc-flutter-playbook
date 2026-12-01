/// An amount of money in integer minor units (for example cents).
///
/// AcmePOS never uses `double` for money. Percentages are integer basis
/// points: 1800 basis points is 18%.
class Money implements Comparable<Money> {
  const Money(this.minor, {this.currency = 'USD'});

  const Money.zero({this.currency = 'USD'}) : minor = 0;

  final int minor;
  final String currency;

  bool get isZero => minor == 0;
  bool get isNegative => minor < 0;

  Money operator +(Money other) {
    _checkCurrency(other);
    return Money(minor + other.minor, currency: currency);
  }

  Money operator -(Money other) {
    _checkCurrency(other);
    return Money(minor - other.minor, currency: currency);
  }

  Money times(int quantity) => Money(minor * quantity, currency: currency);

  /// Returns [basisPoints] / 10000 of this amount, rounded half up to the
  /// nearest minor unit.
  Money percent(int basisPoints) {
    if (basisPoints < 0) {
      throw ArgumentError.value(basisPoints, 'basisPoints', 'must be >= 0');
    }
    if (minor < 0) {
      throw StateError('percent() is only defined for amounts >= 0');
    }
    final rounded = (minor * basisPoints + 5000) ~/ 10000;
    return Money(rounded, currency: currency);
  }

  bool operator >(Money other) => compareTo(other) > 0;
  bool operator >=(Money other) => compareTo(other) >= 0;
  bool operator <(Money other) => compareTo(other) < 0;
  bool operator <=(Money other) => compareTo(other) <= 0;

  @override
  int compareTo(Money other) {
    _checkCurrency(other);
    return minor.compareTo(other.minor);
  }

  void _checkCurrency(Money other) {
    if (other.currency != currency) {
      throw ArgumentError('Currency mismatch: $currency vs ${other.currency}');
    }
  }

  @override
  bool operator ==(Object other) =>
      other is Money && other.minor == minor && other.currency == currency;

  @override
  int get hashCode => Object.hash(minor, currency);

  @override
  String toString() {
    final sign = minor < 0 ? '-' : '';
    final major = minor.abs() ~/ 100;
    final cents = (minor.abs() % 100).toString().padLeft(2, '0');
    return '$currency $sign$major.$cents';
  }
}
