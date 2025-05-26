from django.core.management.base import BaseCommand
from case.models import Case
from tqdm import tqdm

import re

class Command(BaseCommand):
    help = 'Linkifies citations in all cases'

    def handle(self, *args, **options):
        self.stdout.write("🔗 Starting linkification of case citations...\n")
        cases = Case.objects.filter(status = 'raw')
        updated_cases = []

        for case in tqdm(cases, desc="Processing cases"):
            updated_xml = linkify_case_citations(case)

            if updated_xml and updated_xml != case.raw_xml:
                case.raw_xml = updated_xml
                updated_cases.append(case)
                case.status = 'processing'

        if updated_cases:
            Case.objects.bulk_update(updated_cases, ['raw_xml', 'status'])
            self.stdout.write(self.style.SUCCESS(f"✔ Updated {len(updated_cases)} cases."))
        else:
            self.stdout.write("ℹ️ No changes detected.")

def linkify_case_citations(case):
    handler = case.xml_handler
    refs = handler.get_refs()
    for c in refs:
        text = ''.join(c.itertext()).strip()
        case_found = Case.objects.filter(primary_case_number__icontains=text).first()
        if case_found:
            c.set('href', f'{case_found.slug}')
            c.set('doc-id', str(case_found.pk))
            c.set('title', case_found.primary_title)
            c.set('gr_number', case_found.primary_case_number)
            if case_found.ponente is not None:
                c.set('ponente', case_found.ponente)
            c.set('decision_date', str(case_found.decision_date))
            c.set('treatment', 'cited')
            case_found.cited += 1
            case_found.save()
        c.set('type', determine_citation_type(text))
    return handler.get_updated_xml()


def determine_citation_type(text):
    text = re.sub(r'\[[^\]]*\]', '', text).replace(',', '').strip().lower()

    # Patterns for different citation types
    patterns = {
        'case': [r'\b(g\.r\.|gr)\s*no\.?\s*\d+', r'\b(a\.c\.|b\.m\.|udk|adm|case)\s*no\.?\s*\d+'],
        'statute': [r'\b(republic act|ra)\s*(no\.?\s*)?\d+', r'\b(article)\s*\d+', r'\brpc\b', r'\b(administrative order|ao)\s*\d+', r'\bsection\s*\d+'],
        'rule': [r'\brule\s*\d+', r'rules of court'],
    }

    # Check text against patterns
    for citation_type, patterns_list in patterns.items():
        if any(re.search(pattern, text) for pattern in patterns_list):
            return citation_type

    return 'none'
