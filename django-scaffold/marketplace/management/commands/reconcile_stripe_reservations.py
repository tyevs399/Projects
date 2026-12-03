import stripe
from django.core.management.base import BaseCommand, CommandError

from marketplace.payments import reconcile_expired_reservations


class Command(BaseCommand):
    help = 'Expire stale Stripe Checkout Sessions and release their stock reservations.'

    def handle(self, *args, **options):
        try:
            count = reconcile_expired_reservations()
        except RuntimeError as error:
            raise CommandError(str(error)) from error
        except stripe.StripeError as error:
            raise CommandError(f'Stripe reservation reconciliation failed: {error}') from error
        self.stdout.write(self.style.SUCCESS(f'Reconciled {count} expired or completed Stripe orders.'))
