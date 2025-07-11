from datetime import datetime
from django.core.exceptions import ValidationError

def validate_date_range(self, date_from, date_to):
    if date_from and date_to:
        try:
            from_date = datetime.strptime(date_from, '%Y-%m-%d').date()
            to_date = datetime.strptime(date_to, '%Y-%m-%d').date()

            if from_date > to_date:
                raise ValidationError("Date from cannot be later than date to")

            return from_date, to_date
        except ValueError:
            raise ValidationError("Invalid date format. Use YYYY-MM-DD")
    return None, None


