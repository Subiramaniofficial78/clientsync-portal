from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.utils import timezone

from projects.models import (
    Document,
    Invoice,
    InvoiceItem,
    Milestone,
    Project,
    ProjectMessage,
    Task,
    TimeEntry,
    UserProfile,
)

User = get_user_model()


class Command(BaseCommand):
    help = 'Seed the ClientSync Portal with realistic demo projects, tasks, documents, and invoices.'

    def handle(self, *args, **options):
        admin_user, _ = User.objects.get_or_create(
            username='admin',
            defaults={
                'email': 'admin@clientsync.local',
                'first_name': 'Alex',
                'last_name': 'Mercer',
                'is_staff': True,
                'is_superuser': True,
            },
        )
        admin_user.set_password('Admin@123')
        admin_user.save()
        UserProfile.objects.update_or_create(
            user=admin_user,
            defaults={'role': UserProfile.ROLE_ADMIN, 'company': 'ClientSync Studio', 'job_title': 'Director'},
        )

        manager_user, _ = User.objects.get_or_create(
            username='manager',
            defaults={
                'email': 'manager@clientsync.local',
                'first_name': 'Priya',
                'last_name': 'Nair',
                'is_staff': True,
            },
        )
        manager_user.set_password('Manager@123')
        manager_user.save()
        UserProfile.objects.update_or_create(
            user=manager_user,
            defaults={'role': UserProfile.ROLE_MANAGER, 'company': 'ClientSync Studio', 'job_title': 'Project Manager'},
        )

        dev_user, _ = User.objects.get_or_create(
            username='developer',
            defaults={
                'email': 'dev@clientsync.local',
                'first_name': 'Jordan',
                'last_name': 'Lee',
            },
        )
        dev_user.set_password('Dev@123')
        dev_user.save()
        UserProfile.objects.update_or_create(
            user=dev_user,
            defaults={'role': UserProfile.ROLE_TEAM, 'company': 'ClientSync Studio', 'job_title': 'Full Stack Engineer'},
        )

        client_user, _ = User.objects.get_or_create(
            username='acme_client',
            defaults={
                'email': 'contact@acmecorp.local',
                'first_name': 'Elena',
                'last_name': 'Vance',
            },
        )
        client_user.set_password('Client@123')
        client_user.save()
        UserProfile.objects.update_or_create(
            user=client_user,
            defaults={'role': UserProfile.ROLE_CLIENT, 'company': 'Acme Corp', 'job_title': 'VP of Operations'},
        )

        if Project.objects.exists():
            self.stdout.write(self.style.WARNING('Demo data already exists; skipping duplicate seed.'))
            return

        today = timezone.localdate()

        p1 = Project.objects.create(
            name='Acme E-Commerce Platform Redesign',
            description='Modernize checkout flow, integrate real-time inventory sync, and ship mobile-first storefront.',
            client=client_user,
            manager=manager_user,
            status=Project.STATUS_ACTIVE,
            priority=Project.PRIORITY_HIGH,
            start_date=today - timedelta(days=20),
            end_date=today + timedelta(days=25),
            budget=Decimal('24000.00'),
        )
        p1.team_members.add(dev_user)

        p2 = Project.objects.create(
            name='Customer Analytics & BI Portal',
            description='Build executive reporting dashboard with automated weekly KPI snapshots and CSV export.',
            client=client_user,
            manager=manager_user,
            status=Project.STATUS_PLANNING,
            priority=Project.PRIORITY_MEDIUM,
            start_date=today - timedelta(days=5),
            end_date=today + timedelta(days=45),
            budget=Decimal('15500.00'),
        )
        p2.team_members.add(dev_user)

        m1 = Milestone.objects.create(
            project=p1,
            title='UX Discovery & Wireframes',
            description='Stakeholder interviews and interactive Figma prototypes.',
            due_date=today - timedelta(days=10),
            status=Milestone.STATUS_COMPLETED,
            completion_percentage=100,
            order=1,
        )
        m2 = Milestone.objects.create(
            project=p1,
            title='Backend API & Checkout Integration',
            description='REST endpoints, order pipeline, and payment webhook verification.',
            due_date=today + timedelta(days=5),
            status=Milestone.STATUS_IN_PROGRESS,
            completion_percentage=65,
            order=2,
        )
        Milestone.objects.create(
            project=p1,
            title='QA Sign-Off & Production Cutover',
            description='Regression test suite and zero-downtime deployment.',
            due_date=today + timedelta(days=22),
            status=Milestone.STATUS_PENDING,
            completion_percentage=0,
            order=3,
        )

        t1 = Task.objects.create(
            project=p1,
            milestone=m1,
            title='Finalize navigation & responsive grid',
            description='Ensure mobile breakpoint parity across product catalog pages.',
            assigned_to=dev_user,
            created_by=manager_user,
            status=Task.STATUS_DONE,
            priority=Task.PRIORITY_HIGH,
            due_date=today - timedelta(days=8),
            estimated_hours=Decimal('8.00'),
        )
        t2 = Task.objects.create(
            project=p1,
            milestone=m2,
            title='Implement cart & promo code validation',
            description='Validate cart discounts and stock reservations via DRF API.',
            assigned_to=dev_user,
            created_by=manager_user,
            status=Task.STATUS_IN_PROGRESS,
            priority=Task.PRIORITY_URGENT,
            due_date=today + timedelta(days=3),
            estimated_hours=Decimal('12.00'),
        )
        Task.objects.create(
            project=p1,
            milestone=m2,
            title='Add automated order confirmation emails',
            assigned_to=manager_user,
            created_by=manager_user,
            status=Task.STATUS_REVIEW,
            priority=Task.PRIORITY_MEDIUM,
            due_date=today + timedelta(days=6),
            estimated_hours=Decimal('5.00'),
        )
        Task.objects.create(
            project=p2,
            title='Define KPI metric dictionary with Acme Corp',
            assigned_to=manager_user,
            created_by=manager_user,
            status=Task.STATUS_TODO,
            priority=Task.PRIORITY_MEDIUM,
            due_date=today + timedelta(days=10),
            estimated_hours=Decimal('4.00'),
        )

        TimeEntry.objects.create(
            project=p1,
            task=t1,
            user=dev_user,
            date=today - timedelta(days=9),
            hours=Decimal('7.50'),
            description='Built responsive grid components and tested breakpoints.',
            billable=True,
        )
        TimeEntry.objects.create(
            project=p1,
            task=t2,
            user=dev_user,
            date=today - timedelta(days=1),
            hours=Decimal('6.25'),
            description='Implemented promo code serializer and validation tests.',
            billable=True,
        )

        doc = Document(
            project=p1,
            uploaded_by=manager_user,
            title='Statement of Work & Technical Architecture',
            description='Approved project scope, milestone schedule, and deliverables.',
            category=Document.CATEGORY_CONTRACT,
            version='1.2',
            shared_with_client=True,
        )
        doc.file.save(
            'acme_sow_v1.2.txt',
            ContentFile(b'ClientSync Statement of Work\nProject: Acme E-Commerce Platform Redesign\nStatus: Approved\n'),
            save=True,
        )

        msg = ProjectMessage.objects.create(
            project=p1,
            sender=manager_user,
            subject='Sprint 2 Progress Update',
            body='Hi Elena, UX Discovery is 100% signed off and Checkout Integration is now at 65%. Please review the latest SOW document.',
            is_internal=False,
        )
        ProjectMessage.objects.create(
            project=p1,
            sender=client_user,
            parent=msg,
            body='Thanks Priya! Looks great — our team reviewed the SOW and is ready for the staging demo next week.',
            is_internal=False,
        )

        inv1 = Invoice.objects.create(
            project=p1,
            client=client_user,
            issue_date=today - timedelta(days=15),
            due_date=today - timedelta(days=1),
            status=Invoice.STATUS_PAID,
            tax_rate=Decimal('10.00'),
            notes='Milestone 1 payment received via ACH transfer. Thank you!',
            created_by=manager_user,
        )
        InvoiceItem.objects.create(invoice=inv1, description='UX Discovery & Wireframes Milestone', quantity=Decimal('1.00'), unit_price=Decimal('6500.00'))

        inv2 = Invoice.objects.create(
            project=p1,
            client=client_user,
            issue_date=today,
            due_date=today + timedelta(days=14),
            status=Invoice.STATUS_SENT,
            tax_rate=Decimal('10.00'),
            notes='Net 14 terms. Please reference invoice number on payment.',
            created_by=manager_user,
        )
        InvoiceItem.objects.create(invoice=inv2, description='Backend API Sprint Implementation', quantity=Decimal('40.00'), unit_price=Decimal('125.00'))
        InvoiceItem.objects.create(invoice=inv2, description='Cloud Staging Environment Setup', quantity=Decimal('1.00'), unit_price=Decimal('750.00'))

        self.stdout.write(self.style.SUCCESS('Demo data seeded successfully!'))
