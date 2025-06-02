from collections import defaultdict
from datetime import datetime
from django.db.models import Count, Q
from django.db.models.functions import TruncDay, TruncWeek, TruncMonth, TruncYear
from django.utils.timezone import now
from django.contrib.auth import get_user_model
import calendar
from highlight.models import Highlight

User = get_user_model()

WEEKDAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
MONTHS = list(calendar.month_name)[1:]  # ['January', ..., 'December']

def get_signup_metrics(group_by='daily'):
    trunc_map = {
        'daily': TruncDay,
        'weekly': TruncWeek,
        'monthly': TruncMonth,
        'yearly': TruncYear
    }

    trunc_func = trunc_map.get(group_by, TruncDay)

    queryset = (
        User.objects
        .annotate(period=trunc_func('date_joined'))
        .values('period')
        .annotate(count=Count('id'))
    )

    metrics = defaultdict(int)
    current_time = now()

    for item in queryset:
        date = item["period"]
        count = item["count"]

        if group_by == 'daily':
            label = date.strftime('%A')  # e.g., "Monday"

        elif group_by == 'weekly':
            if date.month == current_time.month and date.year == current_time.year:
                week_num = (date.day - 1) // 7 + 1
                label = f"Week {week_num}"
            else:
                label = f"{date.strftime('%b %d')}"

        elif group_by == 'monthly':
            if date.year == current_time.year:
                label = date.strftime('%B')  # e.g., "January"
            else:
                label = f"{date.strftime('%B %Y')}"

        elif group_by == 'yearly':
            label = str(date.year)

        else:
            label = str(date)

        metrics[label] += count

    # Sort labels for consistent frontend display
    if group_by == 'daily':
        ordered = [{ "label": day, "count": metrics.get(day, 0) } for day in WEEKDAYS]

    elif group_by == 'weekly':
        ordered = []
        for i in range(1, 6):  # Week 1 to Week 5
            label = f"Week {i}"
            ordered.append({ "label": label, "count": metrics.get(label, 0) })

    elif group_by == 'monthly':
        current_month_index = current_time.month
        ordered = [
            { "label": month, "count": metrics.get(month, 0) }
            for month in MONTHS[:current_month_index]
        ]

    elif group_by == 'yearly':
        sorted_years = sorted(metrics.keys())
        ordered = [{ "label": year, "count": metrics[year] } for year in sorted_years]

    else:
        ordered = [{ "label": k, "count": v } for k, v in metrics.items()]

    return ordered



def get_highlight_and_note_metrics(group_by='daily'):
    trunc_map = {
        'daily': TruncDay,
        'weekly': TruncWeek,
        'monthly': TruncMonth,
        'yearly': TruncYear,
    }
    trunc_func = trunc_map.get(group_by, TruncDay)
    current_time = now()

    queryset = (
        Highlight.objects
        .annotate(period=trunc_func('created_at'))
        .values('period')
        .annotate(
            highlight_count=Count('id'),
            note_count=Count('id', filter=Q(note__isnull=False) & ~Q(note=''))
        )
    )

    highlight_metrics = defaultdict(int)
    note_metrics = defaultdict(int)

    for item in queryset:
        date = item['period']

        # Determine label based on group_by
        if group_by == 'daily':
            label = date.strftime('%A')  # Monday, Tuesday, etc.

        elif group_by == 'weekly':
            if date.month == current_time.month and date.year == current_time.year:
                week_num = (date.day - 1) // 7 + 1
                label = f"Week {week_num}"
            else:
                label = date.strftime('%b %d')

        elif group_by == 'monthly':
            if date.year == current_time.year:
                label = date.strftime('%B')  # January, February, etc.
            else:
                label = date.strftime('%B %Y')

        elif group_by == 'yearly':
            label = str(date.year)

        else:
            label = str(date)

        highlight_metrics[label] += item['highlight_count']
        note_metrics[label] += item['note_count']

    # Prepare ordered lists for output with consistent label order
    if group_by == 'daily':
        ordered_labels = WEEKDAYS

    elif group_by == 'weekly':
        ordered_labels = [f"Week {i}" for i in range(1, 6)]  # Weeks 1-5

    elif group_by == 'monthly':
        current_month_index = current_time.month
        ordered_labels = MONTHS[:current_month_index]

    elif group_by == 'yearly':
        ordered_labels = sorted(set(highlight_metrics.keys()) | set(note_metrics.keys()))

    else:
        ordered_labels = sorted(set(highlight_metrics.keys()) | set(note_metrics.keys()))

    highlights = [{"label": label, "count": highlight_metrics.get(label, 0)} for label in ordered_labels]
    notes = [{"label": label, "count": note_metrics.get(label, 0)} for label in ordered_labels]

    return {
        "highlights": highlights,
        "notes": notes
    }
