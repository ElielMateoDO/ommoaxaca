from datetime import timedelta
from django.core.management.base import BaseCommand
from django.utils import timezone
from django.db.models import Q
from core.models import CustomUser


class Command(BaseCommand):
    help = 'Purges Student and Teacher accounts that have been completely inactive for 2 or more years.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Simulate the deletion without actually removing records from the database.',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        two_years_ago = timezone.now() - timedelta(days=730)

        # Exclude Delegates, Coaches, and Administrators
        eligible_roles = [CustomUser.ROLE_ESTUDIANTE, CustomUser.ROLE_MAESTRO]

        # Accounts inactive for 2+ years:
        # 1) Logged in, but last_login <= 2 years ago
        # 2) Never logged in (last_login is None) AND date_joined <= 2 years ago
        inactive_users = CustomUser.objects.filter(
            role__in=eligible_roles,
            is_staff=False,
            is_superuser=False
        ).filter(
            Q(last_login__lte=two_years_ago) |
            Q(last_login__isnull=True, date_joined__lte=two_years_ago)
        )

        count = inactive_users.count()

        if count == 0:
            self.stdout.write(self.style.SUCCESS('No inactive Student or Teacher accounts found (>= 2 years).'))
            return

        self.stdout.write(self.style.WARNING(f'Found {count} inactive accounts eligible for deletion:'))
        for u in inactive_users:
            last_activity = u.last_login or u.date_joined
            self.stdout.write(f' - ID: {u.id} | User: {u.username} | Role: {u.role} | Last Activity: {last_activity}')

        if dry_run:
            self.stdout.write(self.style.SUCCESS(f'[DRY RUN] Would physically delete {count} accounts.'))
        else:
            deleted_info = inactive_users.delete()
            self.stdout.write(self.style.SUCCESS(f'Successfully deleted {count} inactive accounts. Details: {deleted_info}'))
