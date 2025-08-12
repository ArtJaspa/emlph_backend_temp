import os
from datetime import date, datetime
from django.core.management.base import BaseCommand
from tqdm import tqdm
from case.models import Case, Keyword, CaseSummary, PracticeArea
from openpyxl import Workbook
import xml.etree.ElementTree as ET



class Command(BaseCommand):
    help = 'Import all XML case files from a directory'

    def add_arguments(self, parser):
        parser.add_argument('directory_path', type=str, help='Path to the directory containing XML files')
        parser.add_argument('--dry-run', action='store_true', help='Run without saving anything to the database')

    def handle(self, *args, **options):
        directory_path = options['directory_path']
        dry_run = options['dry_run']

        if not os.path.isdir(directory_path):
            self.stderr.write(self.style.ERROR(f"'{directory_path}' is not a valid directory."))
            return

        xml_files = [f for f in os.listdir(directory_path) if f.lower().endswith('.xml')]

        if not xml_files:
            self.stdout.write(self.style.WARNING("No XML files found in the directory."))
            return

        results = []

        self.stdout.write(self.style.NOTICE(f"📂 Found {len(xml_files)} XML files. Starting import...\n"))

        for file_name in tqdm(xml_files, desc="Importing cases"):
            file_path = os.path.join(directory_path, file_name)
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    xml_content = f.read()
                    case, keywords, summary = migrate_case_from_xml(xml_content, dry_run)

                    decision_date = case.decision_date
                    if isinstance(decision_date, str):
                        try:
                            decision_date = datetime.fromisoformat(decision_date).date()
                        except ValueError:
                            decision_date = None

                    results.append({
                        "File Name": file_name,
                        "Title": case.primary_title,
                        "Case Number": case.primary_case_number,
                        "Date": decision_date.strftime('%Y-%m-%d') if decision_date else '',
                        "Status": "✅ Success" if not dry_run else "🟡 Dry Run",
                        "Error": "",
                        "Keywords": '\n'.join(f'-{kw.strip()}' for kw in keywords),
                        "Summary": summary[:500] + '...' if len(summary) > 500 else summary
                    })

            except Exception as e:
                results.append({
                    "File Name": file_name,
                    "Title": "",
                    "Case Number": "",
                    "Date": "",
                    "Status": "❌ Failed",
                    "Error": str(e),
                    "Keywords": "",
                    "Summary": ""
                })
                self.stderr.write(self.style.ERROR(f"❌ Failed to import '{file_name}': {e}"))

        self.stdout.write(self.style.SUCCESS(f"\n✅ Finished importing {len(xml_files)} files.\n"))
        self._generate_excel_report(results)

    def _generate_excel_report(self, data):
        report_name = f"case_import_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        wb = Workbook()
        ws = wb.active
        ws.title = "Import Results"

        headers = ["File Name", "Title", "Case Number", "Date", "Status", "Error", "Keywords", "Summary"]
        ws.append(headers)

        for item in data:
            ws.append([
                item.get("File Name"),
                item.get("Title"),
                item.get("Case Number"),
                item.get("Date"),
                item.get("Status"),
                item.get("Error"),
                item.get("Keywords", ""),
                item.get("Summary", "")
            ])

        wb.save(report_name)
        self.stdout.write(self.style.SUCCESS(f"📄 Report saved as '{report_name}'"))

def migrate_case_from_xml(xml_content, dry_run=False):
    ns = {'phillaw': 'redphil/resources/schema'}
    try:
        root = ET.fromstring(xml_content)
    except ET.ParseError as e:
        raise ValueError(f"Invalid XML content: {e}")

    judgment = root.find('.//phillaw:judgment', ns)
    if judgment is None:
        raise ValueError("Missing <judgment>")

    def safe_find(path):
        return judgment.find(f'.//phillaw:{path}', ns)

    def safe_text(path):
        el = safe_find(path)
        return ''.join(el.itertext()).strip() if el is not None else None
        

    case_id = judgment.attrib.get('name')
    if not case_id:
        raise ValueError("Missing judgment 'name' attribute")

    if not dry_run and Case.objects.filter(uuid=case_id).exists():
        raise ValueError(f"Case with ID '{case_id}' already exists.")

    decision_date_el = safe_find('date')
    decision_date_str = decision_date_el.attrib.get('date') if decision_date_el is not None else str(date.today())
    try:
        decision_date = datetime.fromisoformat(decision_date_str).date()
    except ValueError:
        decision_date = date.today()

    case_data = {
        'uuid': case_id,
        'primary_case_number': safe_text('docNumber'),
        'primary_title': safe_text('docTitle'),
        'decision_date': decision_date,
        'full_text': safe_text('judgmentBody'),
        'ponente': safe_text('ponente'),
        'division': safe_text('division'),
        'identification': safe_find('identification').attrib.get('source') if safe_find('identification') is not None else None,
        'publication': safe_text('citation[@type="publication"]')
    }

    if not all([case_data['primary_case_number'], case_data['primary_title'], case_data['decision_date'], case_data['full_text']]):
        raise ValueError("Missing one or more required fields.")

    new_case = Case(
        uuid=case_data['uuid'],
        primary_case_number=case_data['primary_case_number'],
        primary_title=case_data['primary_title'],
        decision_date=case_data['decision_date'],
        full_text=case_data['full_text'],
        ponente=case_data['ponente'],
        division=case_data['division'],
        identification=case_data['identification'],
        publication=case_data['publication'],
        raw_xml=ET.tostring(root, encoding='unicode')
    )

    if not dry_run:
        new_case.save()

    # Practice Areas
    practice_area_elements = judgment.findall('.//phillaw:practiceArea', ns)
    for pa_el in practice_area_elements:
        pa_name = pa_el.attrib.get('type') or pa_el.text
        if pa_name:
            pa_name = pa_name.strip()
            if not dry_run:
                pa_obj, _ = PracticeArea.objects.get_or_create(name=pa_name)
                new_case.practice_areas.add(pa_obj)

    # Keywords (ManyToManyField)
    keywords = []
    keyword_elements = judgment.findall('.//phillaw:keyword', ns)
    for kw in keyword_elements:
        text = kw.attrib.get('value') or kw.text
        if text:
            keyword_text = text.strip()
            keywords.append(keyword_text)
            if not dry_run:
                keyword_obj, _ = Keyword.objects.get_or_create(text=keyword_text)
                new_case.keywords.add(keyword_obj)

    # Summary
    general_summary = ''
    summary_el = safe_find('summary')
    if summary_el is not None:
        general_summary = ''.join(summary_el.itertext()).strip()
        if not dry_run:
            CaseSummary.objects.create(
                case=new_case,
                general=general_summary,
                key_facts='',
                legal_issues='',
                decision='',
                relevant_principles='',
                implications=''
            )

    if not dry_run:
        new_case.save()

    return new_case, keywords, general_summary
