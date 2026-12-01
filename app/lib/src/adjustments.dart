import 'money.dart';

enum PaymentStatus { authorized, captured, settled, voided }

/// A card payment. Immutable: every adjustment returns a new [Payment].
class Payment {
  const Payment._(this.amount, this.status, this.refunded);

  factory Payment.authorized(Money amount) {
    if (amount.isNegative || amount.isZero) {
      throw ArgumentError('A payment must be for more than zero');
    }
    return Payment._(
      amount,
      PaymentStatus.authorized,
      Money.zero(currency: amount.currency),
    );
  }

  final Money amount;
  final PaymentStatus status;

  /// Total refunded so far.
  final Money refunded;

  /// What can still be refunded: captured money minus earlier refunds.
  Money get refundable => switch (status) {
        PaymentStatus.captured || PaymentStatus.settled => amount - refunded,
        _ => Money.zero(currency: amount.currency),
      };

  Payment _with({PaymentStatus? status, Money? refunded}) =>
      Payment._(amount, status ?? this.status, refunded ?? this.refunded);
}

/// The allowed payment transitions.
///
/// Void, refund and comp are three different workflows:
/// - void cancels the whole payment before settlement (no money moves back);
/// - refund returns captured money, full or partial;
/// - comp gives an item away on the order (see `LineItem.comp`).
class PaymentAdjustments {
  const PaymentAdjustments._();

  static Payment capture(Payment payment) {
    if (payment.status != PaymentStatus.authorized) {
      throw AdjustmentNotAllowed('capture', payment.status);
    }
    return payment._with(status: PaymentStatus.captured);
  }

  static Payment settle(Payment payment) {
    if (payment.status != PaymentStatus.captured) {
      throw AdjustmentNotAllowed('settle', payment.status);
    }
    return payment._with(status: PaymentStatus.settled);
  }

  static Payment voidPayment(Payment payment) {
    if (payment.status == PaymentStatus.settled ||
        payment.status == PaymentStatus.voided) {
      throw AdjustmentNotAllowed('void', payment.status);
    }
    if (!payment.refunded.isZero) {
      throw AdjustmentNotAllowed('void (it has a refund)', payment.status);
    }
    return payment._with(status: PaymentStatus.voided);
  }

  static Payment refund(Payment payment, Money amount) {
    if (payment.status != PaymentStatus.captured &&
        payment.status != PaymentStatus.settled) {
      throw AdjustmentNotAllowed('refund', payment.status);
    }
    if (amount.isNegative || amount.isZero) {
      throw ArgumentError('A refund must be for more than zero');
    }
    if (amount > payment.refundable) {
      throw RefundTooLarge(amount, payment.refundable);
    }
    return payment._with(refunded: payment.refunded + amount);
  }
}

class AdjustmentNotAllowed implements Exception {
  AdjustmentNotAllowed(this.action, this.status);

  final String action;
  final PaymentStatus status;

  @override
  String toString() => 'Cannot $action a payment that is ${status.name}';
}

class RefundTooLarge implements Exception {
  RefundTooLarge(this.requested, this.refundable);

  final Money requested;
  final Money refundable;

  @override
  String toString() => 'Refund of $requested is more than the $refundable left';
}
