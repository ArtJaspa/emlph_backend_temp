import os
import xml.etree.ElementTree as ET
from datetime import datetime
from django.core.management.base import BaseCommand
from django.utils.text import slugify
from statute.models import Statute, StatuteSection


class Command(BaseCommand):
    help = "Import statute XML files and create Statute and StatuteSection entries"

    def add_arguments(self, parser):
        parser.add_argument('directory_path', type=str, help='Directory containing statute XML files')

    def handle(self, *args, **options):
        directory = options['directory_path']

        if not os.path.isdir(directory):
            self.stderr.write(self.style.ERROR(f"'{directory}' is not a valid directory"))
            return

        xml_files = [f for f in os.listdir(directory) if f.lower().endswith('.xml')]
        if not xml_files:
            self.stdout.write(self.style.WARNING("No XML files found in the directory."))
            return

        self.stdout.write(self.style.SUCCESS(f"📂 Found {len(xml_files)} XML files. Starting import...\n"))

        for filename in xml_files:
            file_path = os.path.join(directory, filename)
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    xml_string = f.read()
                    self.import_statute(xml_string)
                    self.stdout.write(self.style.SUCCESS(f"✅ Imported {filename}"))
            except Exception as e:
                self.stderr.write(self.style.ERROR(f"❌ Failed to import {filename}: {e}"))

    def import_statute(self, xml_string):
        ns = {'ns': 'redphil/resources/schema'}
        root = ET.fromstring(xml_string)
        act = root.find('ns:act', ns)
        if act is None:
            raise ValueError("No <act> found")

        act_id = act.attrib.get("name")
        meta = act.find('ns:meta', ns)
        practice_area = meta.find('ns:practiceArea', ns) if meta is not None else None
        code_type = practice_area.attrib.get('type').lower() if practice_area is not None else None
        body = act.find('ns:body/ns:level', ns)
        if body is None:
            raise ValueError("No <body><level> found")

        # Extract statute info
        title_el = body.find('ns:docTitle', ns)
        title = title_el.text.strip() if title_el is not None else "Untitled"

        doc_no_el = body.find("ns:citation[@type='statute']/ns:b/ns:docNumber", ns)
        republic_act_no = doc_no_el.text.strip() if doc_no_el is not None else None

        date_el = body.find("ns:citation[@type='statute']/ns:b/ns:date", ns)
        enactment_date = None
        if date_el is not None and 'date' in date_el.attrib:
            enactment_date = datetime.strptime(date_el.attrib['date'], '%Y-%m-%d').date()

        short_name = "Civil Code of the Philippines"  # Extract dynamically if needed

        statute = Statute.objects.create(
            id=act_id,
            slug=slugify(short_name),
            title=title,
            short_name=short_name,
            code_type=code_type if code_type in dict(Statute.CODE_TYPE_CHOICES) else None,
            jurisdiction="Philippines",
            enactment_date=enactment_date,
            effective_date=enactment_date,
            enacting_body="Congress of the Philippines",
            republic_act_no=republic_act_no,
            full_text_url=None,
            raw_xml=xml_string,
            status="active",
            description="Imported from XML",
            subject_areas=[practice_area.attrib.get("type")] if practice_area is not None else []
        )

        # # Parse section hierarchy
        # heading_stack = []
        # current_parent = None

        # for elem in body:
        #     tag = self.strip_ns(elem.tag)

        #     if tag == 'heading':
        #         heading_text = elem.text.strip() if elem.text else ""
        #         if heading_text.upper().startswith("TITLE"):
        #             level_type = 'title'
        #         elif heading_text.upper().startswith("CHAPTER"):
        #             level_type = 'chapter'
        #         elif heading_text.upper().startswith("ARTICLE"):
        #             level_type = 'article'
        #         else:
        #             level_type = 'section'

        #         section = StatuteSection.objects.create(
        #             statute=statute,
        #             parent=None,  # Will be adjusted below
        #             level=level_type,
        #             identifier=heading_text,
        #             heading='',
        #             text=''
        #         )
        #         heading_stack.append((level_type, section))
        #         current_parent = section

        #     elif tag == 'p':
        #         heading_el = elem.find('ns:heading', ns)
        #         if heading_el is not None:
        #             ident = heading_el.text.strip()
        #             text = ''.join(elem.itertext()).replace(ident, '').strip()
        #             section = StatuteSection.objects.create(
        #                 statute=statute,
        #                 parent=current_parent,
        #                 level='article',
        #                 identifier=ident,
        #                 heading='',
        #                 text=text
        #             )
        #         else:
        #             # Paragraph or extra clause
        #             text = ''.join(elem.itertext()).strip()
        #             if text:
        #                 StatuteSection.objects.create(
        #                     statute=statute,
        #                     parent=current_parent,
        #                     level='paragraph',
        #                     identifier='',
        #                     heading='',
        #                     text=text
        #                 )

        #     elif tag == 'ol':
        #         for li in elem.findall('ns:li', ns):
        #             li_text = ''.join(li.itertext()).strip()
        #             if li_text:
        #                 StatuteSection.objects.create(
        #                     statute=statute,
        #                     parent=current_parent,
        #                     level='paragraph',
        #                     identifier='',
        #                     heading='',
        #                     text=li_text
        #                 )

    def strip_ns(self, tag):
        return tag.split('}', 1)[-1] if '}' in tag else tag
