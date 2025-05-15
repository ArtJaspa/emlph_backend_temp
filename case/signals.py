from django.dispatch import Signal, receiver
from case.models import RecentlyOpenedCase

case_viewed = Signal()

@receiver(case_viewed)
def log_recently_opened_case(sender, user, case, **kwargs):
    RecentlyOpenedCase.objects.update_or_create(
        user=user,
        case=case
    )
