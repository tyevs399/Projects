from django.conf import settings
from django.core.mail import send_mail


def send_order_email(order, subject, message):
    if not order.email:
        return
    send_mail(
        subject=subject,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[order.email],
        fail_silently=True,
    )


def send_order_receipt(order):
    if order.payment_status not in ('paid', 'demo'):
        return
    send_order_email(
        order,
        f'Blue Trestle order {order.confirmation_code}',
        f'Thank you, {order.customer_name}.\n\nOrder reference: {order.confirmation_code}\nPayment status: {order.get_payment_status_display()}\nOrder total: ${order.total}\nTracking: {order.tracking_number or "Not yet available"}\nSupport: {settings.ORDER_SUPPORT_EMAIL}\n',
    )
