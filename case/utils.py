import sys
from .models import Case, CaseXMLHistory
    
# utils.py


def save_case_history(case: Case):
    CaseXMLHistory.objects.create(case=case, xml_content=case.raw_xml)

def format_bytes(size):
    # 2**10 = 1024
    for unit in ['bytes', 'KB', 'MB', 'GB', 'TB']:
        if size < 1024.0:
            return f"{size:.2f} {unit}"
        size /= 1024.0
    return f"{size:.2f} PB"


def calculate_case_size(case: Case) -> int:
    total_size = 0

    # Fields you want to calculate size for (only text-based fields are meaningful for byte size)
    fields_to_measure = [
        'id',
        'uuid',
        'slug',
        'publication',
        'identification',
        'primary_title',
        'primary_case_number',
        'full_text',
        'ponente',
        'division',
        'motion',
        'opinion',
        'relationship_to_preceding_case',
        'raw_xml',
        'fallo',
        'status',
    ]

    for field in fields_to_measure:
        value = getattr(case, field)
        if value:
            if isinstance(value, str):
                total_size += len(value.encode('utf-8'))
            else:
                total_size += sys.getsizeof(value)

    return total_size
