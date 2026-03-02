"""
Management command to set up initial data for IntelliCrime.
Creates default admin user, camera, and sample data.
"""
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from dashboard.models import Camera, UserProfile, Incident
from django.utils import timezone
import random


class Command(BaseCommand):
    help = 'Initialize IntelliCrime with default data'

    def add_arguments(self, parser):
        parser.add_argument('--demo', action='store_true', help='Add demo incident data')

    def handle(self, *args, **options):
        self.stdout.write(self.style.MIGRATE_HEADING('🛡️  IntelliCrime Setup'))
        self.stdout.write('')

        # Create admin user
        if not User.objects.filter(username='admin').exists():
            admin = User.objects.create_superuser(
                username='admin',
                email='admin@intellicrime.local',
                password='admin1234'
            )
            UserProfile.objects.create(user=admin, role='admin')
            self.stdout.write(self.style.SUCCESS('✅ Admin user created (admin / admin1234)'))
        else:
            self.stdout.write('   Admin user already exists')

        # Create security officer
        if not User.objects.filter(username='officer').exists():
            officer = User.objects.create_user(
                username='officer',
                email='officer@intellicrime.local',
                password='officer1234'
            )
            UserProfile.objects.create(user=officer, role='officer')
            self.stdout.write(self.style.SUCCESS('✅ Officer user created (officer / officer1234)'))
        else:
            self.stdout.write('   Officer user already exists')

        # Create default camera
        cam, created = Camera.objects.get_or_create(
            device_index=0,
            defaults={'name': 'USB Camera 0', 'status': 'offline'}
        )
        if created:
            self.stdout.write(self.style.SUCCESS('✅ Default camera (Device 0) created'))
        else:
            self.stdout.write('   Default camera already exists')

        # Add demo data
        if options['demo']:
            self.stdout.write('')
            self.stdout.write(self.style.MIGRATE_HEADING('📊 Adding demo data...'))
            self._create_demo_data(cam)

        self.stdout.write('')
        self.stdout.write(self.style.SUCCESS('🚀 Setup complete! Run: python manage.py runserver'))
        self.stdout.write(self.style.SUCCESS('   Dashboard: http://127.0.0.1:8000/'))
        self.stdout.write(self.style.SUCCESS('   Login: admin / admin1234'))

    def _create_demo_data(self, camera):
        """Create sample incidents for demo purposes."""
        incident_samples = [
            ('weapon_detected', 'critical', 0.92, '🔴 Knife detected near entrance'),
            ('knife_detected', 'critical', 0.88, '🔴 Sharp object detected in zone A'),
            ('gun_detected', 'critical', 0.91, '🔴 Firearm detected at gate B'),
            ('theft_suspected', 'high', 0.75, '🟡 Bag removed while person nearby'),
            ('loitering', 'medium', 0.68, '🟠 Person loitering for 45 seconds'),
            ('running', 'medium', 0.72, '🟠 Running detected in restricted area'),
            ('unusual_activity', 'medium', 0.65, '🟠 Unusual movement pattern detected'),
            ('after_hours', 'high', 0.80, '🟠 Activity detected at 2:30 AM'),
            ('suspicious_object', 'medium', 0.60, '🟡 Unattended bag detected'),
            ('loitering', 'medium', 0.55, '🟠 Person standing at gate for 60s'),
            ('weapon_detected', 'critical', 0.95, '🔴 Weapon-like object in hand'),
            ('vehicle_detected', 'low', 0.85, '🔵 Unknown vehicle in restricted zone'),
        ]

        count = 0
        for i, (itype, severity, conf, desc) in enumerate(incident_samples):
            offset = timezone.timedelta(hours=random.randint(1, 168))
            Incident.objects.create(
                incident_type=itype,
                severity=severity,
                confidence_score=conf,
                description=desc,
                camera=camera,
                timestamp=timezone.now() - offset,
            )
            count += 1

        self.stdout.write(self.style.SUCCESS(f'✅ Created {count} demo incidents'))
