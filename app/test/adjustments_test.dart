import 'package:acme_pos_core/acme_pos_core.dart';
import 'package:test/test.dart';

void main() {
  final authorized = Payment.authorized(const Money(2000));
  final captured = PaymentAdjustments.capture(authorized);
  final settled = PaymentAdjustments.settle(captured);

  group('void', () {
    test('cancels a payment that has not settled', () {
      expect(
        PaymentAdjustments.voidPayment(captured).status,
        PaymentStatus.voided,
      );
    });

    test('is refused once the payment has settled', () {
      expect(
        () => PaymentAdjustments.voidPayment(settled),
        throwsA(isA<AdjustmentNotAllowed>()),
      );
    });

    test('is refused when a refund has already been made', () {
      final partlyRefunded = PaymentAdjustments.refund(captured, const Money(500));
      expect(
        () => PaymentAdjustments.voidPayment(partlyRefunded),
        throwsA(isA<AdjustmentNotAllowed>()),
      );
    });
  });

  group('refund', () {
    test('returns part of a settled payment', () {
      final refunded = PaymentAdjustments.refund(settled, const Money(500));
      expect(refunded.refunded, const Money(500));
      expect(refunded.refundable, const Money(1500));
    });

    test('cannot exceed what is left', () {
      final once = PaymentAdjustments.refund(captured, const Money(1500));
      expect(
        () => PaymentAdjustments.refund(once, const Money(501)),
        throwsA(isA<RefundTooLarge>()),
      );
      expect(
        PaymentAdjustments.refund(once, const Money(500)).refundable,
        const Money(0),
      );
    });

    test('is refused before capture', () {
      expect(
        () => PaymentAdjustments.refund(authorized, const Money(100)),
        throwsA(isA<AdjustmentNotAllowed>()),
      );
    });
  });
}
