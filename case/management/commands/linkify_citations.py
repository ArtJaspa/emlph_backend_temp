from django.core.management.base import BaseCommand
from case.models import Case, CaseCitation
from tqdm import tqdm
from case.handlers import CaseXMLHandler

import re

class Command(BaseCommand):
    help = 'Linkifies citations in all cases'

    def handle(self, *args, **options):
        self.stdout.write("🔗 Starting linkification of case citations...\n")
        cases = Case.objects.filter(is_linked = False)
        updated_cases = []

        for case in tqdm(cases, desc="Processing cases"):
            updated_xml, updated = linkify_case_citations(case)

            if updated_xml and updated:
                case.raw_xml = updated_xml
                updated_cases.append(case)
                case.is_linked = True


        if updated_cases:
            Case.objects.bulk_update(updated_cases, ['raw_xml', 'is_linked'])
            self.stdout.write(self.style.SUCCESS(f"✔ Updated {len(updated_cases)} cases."))
        else:
            self.stdout.write("ℹ️ No changes detected.")

def linkify_case_citations(case:Case):
    handler = CaseXMLHandler(case)
    refs = handler.get_refs()
    updated = False
    for c in refs:
        text = ''.join(c.itertext()).strip()
        if not text:
            continue
        case_found = Case.objects.filter(primary_case_number__icontains=text).exclude(id = case.id).first()

        if case_found:
            c.set('href', f'{case_found.slug}')
            c.set('doc-id', str(case_found.pk))
            c.set('title', case_found.primary_title)
            c.set('gr_number', case_found.primary_case_number)
            if case_found.ponente is not None:
                c.set('ponente', case_found.ponente)
            c.set('decision_date', str(case_found.decision_date))
            c.set('treatment', 'cited')
            citation = CaseCitation.objects.create(
                cited_case = case_found,
                citing_case = case,
                treatment = 'cited',
                citation_type = 'case'
            )
            c.set('citation-id', str(citation.pk))
            print(f"{case_found} cited by {case}")

            updated = True
        c.set('type', determine_citation_type(text))
    return handler.get_updated_xml(),updated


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
