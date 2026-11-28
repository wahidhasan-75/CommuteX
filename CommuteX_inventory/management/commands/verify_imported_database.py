"""Validate imported legacy tables; optionally create the missing seen table."""
from django.apps import apps
from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from CommuteX_inventory.models import AnnouncementSeen

class Command(BaseCommand):
    def add_arguments(self, parser):
        parser.add_argument('--create-announcement-seen', action='store_true')

    def handle(self, *args, **options):
        tables = set(connection.introspection.table_names())
        if options['create_announcement_seen'] and AnnouncementSeen._meta.db_table not in tables:
            dependencies = {'commute_announcement', 'auth_user'}
            if not dependencies <= tables:
                raise CommandError('Import the existing database before creating the seen table.')
            with connection.schema_editor() as editor:
                editor.create_model(AnnouncementSeen)
            tables.add(AnnouncementSeen._meta.db_table)
            self.stdout.write('Created commute_announcement_seen.')
        errors = []
        with connection.cursor() as cursor:
            for model in apps.get_models():
                table = model._meta.db_table
                if table not in tables:
                    errors.append(f'Missing table: {table}')
                    continue
                columns = {column.name for column in connection.introspection.get_table_description(cursor, table)}
                for field in model._meta.local_fields:
                    if field.column not in columns:
                        errors.append(f'Missing column: {table}.{field.column}')
        if errors:
            raise CommandError('\n'.join(errors))
        self.stdout.write(self.style.SUCCESS('All model tables and columns are present.'))
