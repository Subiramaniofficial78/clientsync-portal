from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from .models import (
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


class PortalTestCase(TestCase):
    def setUp(self):
        self.manager = User.objects.create_user(username='pm', password='Password123!', email='pm@test.local')
        self.manager.profile.role = UserProfile.ROLE_MANAGER
        self.manager.profile.save()

        self.dev = User.objects.create_user(username='dev', password='Password123!', email='dev@test.local')
        self.dev.profile.role = UserProfile.ROLE_TEAM
        self.dev.profile.save()

        self.client_user = User.objects.create_user(username='client1', password='Password123!', email='c1@test.local')
        self.client_user.profile.role = UserProfile.ROLE_CLIENT
        self.client_user.profile.save()

        self.other_client = User.objects.create_user(username='client2', password='Password123!', email='c2@test.local')
        self.other_client.profile.role = UserProfile.ROLE_CLIENT
        self.other_client.profile.save()

        today = timezone.localdate()
        self.project = Project.objects.create(
            name='Portal MVP',
            description='Client portal delivery',
            client=self.client_user,
            manager=self.manager,
            status=Project.STATUS_ACTIVE,
            priority=Project.PRIORITY_HIGH,
            start_date=today,
            end_date=today + timedelta(days=30),
            budget=Decimal('10000.00'),
        )
        self.project.team_members.add(self.dev)

    def test_project_progress_from_milestones_and_tasks(self):
        self.assertEqual(self.project.progress_percentage, 0)

        t1 = Task.objects.create(project=self.project, title='Task 1', status=Task.STATUS_DONE)
        Task.objects.create(project=self.project, title='Task 2', status=Task.STATUS_TODO)
        self.assertEqual(self.project.progress_percentage, 50)
        self.assertEqual(t1.project, self.project)

        Milestone.objects.create(
            project=self.project,
            title='Phase 1',
            status=Milestone.STATUS_COMPLETED,
            completion_percentage=100,
        )
        Milestone.objects.create(
            project=self.project,
            title='Phase 2',
            status=Milestone.STATUS_IN_PROGRESS,
            completion_percentage=40,
        )
        self.assertEqual(self.project.progress_percentage, 70)

    def test_invoice_totals_and_pdf_export(self):
        inv = Invoice.objects.create(
            project=self.project,
            client=self.client_user,
            due_date=timezone.localdate() + timedelta(days=14),
            status=Invoice.STATUS_SENT,
            tax_rate=Decimal('10.00'),
            created_by=self.manager,
        )
        InvoiceItem.objects.create(
            invoice=inv,
            description='Development Sprint',
            quantity=Decimal('10.00'),
            unit_price=Decimal('100.00'),
        )
        self.assertTrue(inv.invoice_number.startswith('INV-'))
        self.assertEqual(inv.subtotal, Decimal('1000.00'))
        self.assertEqual(inv.tax_amount, Decimal('100.00'))
        self.assertEqual(inv.total_amount, Decimal('1100.00'))

        self.client.force_login(self.client_user)
        resp = self.client.get(reverse('projects:invoice_pdf', kwargs={'pk': inv.pk}))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp['Content-Type'], 'application/pdf')
        self.assertTrue(resp.content.startswith(b'%PDF'))

    def test_client_isolation_and_permissions(self):
        # Create an internal note and hidden document
        ProjectMessage.objects.create(
            project=self.project,
            sender=self.manager,
            subject='Internal Note',
            body='Secret staff discussion',
            is_internal=True,
        )
        ProjectMessage.objects.create(
            project=self.project,
            sender=self.manager,
            subject='Client Update',
            body='Public update for client',
            is_internal=False,
        )
        Document.objects.create(
            project=self.project,
            uploaded_by=self.manager,
            title='Internal Spec',
            file=SimpleUploadedFile('internal.txt', b'internal'),
            shared_with_client=False,
        )

        # Unrelated client cannot see project
        self.client.force_login(self.other_client)
        resp_other = self.client.get(reverse('projects:project_detail', kwargs={'pk': self.project.pk}))
        self.assertEqual(resp_other.status_code, 404)

        # Assigned client sees project but NOT internal notes or hidden docs
        self.client.force_login(self.client_user)
        resp_client = self.client.get(reverse('projects:project_detail', kwargs={'pk': self.project.pk}))
        self.assertEqual(resp_client.status_code, 200)
        self.assertContains(resp_client, 'Client Update')
        self.assertNotContains(resp_client, 'Secret staff discussion')
        self.assertNotContains(resp_client, 'Internal Spec')

        # Client cannot create projects
        resp_create = self.client.get(reverse('projects:project_create'))
        self.assertEqual(resp_create.status_code, 302)

    def test_task_status_ajax_and_time_entry_and_reports(self):
        task = Task.objects.create(
            project=self.project,
            title='API Endpoint',
            assigned_to=self.dev,
            created_by=self.manager,
        )
        self.client.force_login(self.dev)
        resp = self.client.post(
            reverse('projects:task_status', kwargs={'pk': task.pk}),
            {'status': Task.STATUS_DONE},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()['status'], Task.STATUS_DONE)
        self.assertEqual(resp.json()['project_progress'], 100)

        # Log time
        TimeEntry.objects.create(
            project=self.project,
            task=task,
            user=self.dev,
            hours=Decimal('3.50'),
            description='Built DRF endpoints',
            billable=True,
        )
        self.assertEqual(self.project.total_hours_logged, Decimal('3.50'))

        # Dashboard and CSV report
        dash = self.client.get(reverse('projects:dashboard'))
        self.assertEqual(dash.status_code, 200)
        csv_resp = self.client.get(reverse('projects:reports_export_csv'))
        self.assertEqual(csv_resp.status_code, 200)
        self.assertIn('Portal MVP', csv_resp.content.decode())

    def test_document_upload_and_download(self):
        self.client.force_login(self.manager)
        upload = SimpleUploadedFile('deliverable.txt', b'deliverable content')
        resp = self.client.post(
            reverse('projects:document_upload'),
            {
                'project': self.project.pk,
                'title': 'Sprint Deliverable',
                'category': Document.CATEGORY_DELIVERABLE,
                'version': '1.0',
                'file': upload,
                'shared_with_client': 'on',
            },
        )
        self.assertEqual(resp.status_code, 302)
        doc = Document.objects.get(title='Sprint Deliverable')
        dl = self.client.get(reverse('projects:document_download', kwargs={'pk': doc.pk}))
        self.assertEqual(dl.status_code, 200)
        self.assertEqual(b''.join(dl.streaming_content), b'deliverable content')

    def test_rest_api_endpoints(self):
        api = APIClient()
        api.force_authenticate(user=self.manager)
        resp = api.get('/api/projects/')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()['count'], 1)
        self.assertEqual(resp.json()['results'][0]['name'], 'Portal MVP')

    def test_all_primary_web_views_and_crud(self):
        self.client.force_login(self.manager)
        for url_name in [
            'projects:dashboard',
            'projects:project_list',
            'projects:task_list',
            'projects:document_list',
            'projects:message_list',
            'projects:time_entry_list',
            'projects:invoice_list',
            'projects:reports',
            'projects:profile',
        ]:
            resp = self.client.get(reverse(url_name))
            self.assertEqual(resp.status_code, 200, f"Failed GET {url_name}")

        # Create project via view
        proj_resp = self.client.post(
            reverse('projects:project_create'),
            {
                'name': 'Website Revamp',
                'description': 'Full redesign',
                'client': self.client_user.pk,
                'manager': self.manager.pk,
                'team_members': [self.dev.pk],
                'status': Project.STATUS_ACTIVE,
                'priority': Project.PRIORITY_MEDIUM,
                'start_date': timezone.localdate().isoformat(),
                'budget': '5000.00',
            },
        )
        self.assertEqual(proj_resp.status_code, 302)
        new_proj = Project.objects.get(name='Website Revamp')

        # Add milestone and task via views
        ms_resp = self.client.post(
            reverse('projects:milestone_create', kwargs={'project_pk': new_proj.pk}),
            {
                'title': 'Kickoff',
                'status': Milestone.STATUS_COMPLETED,
                'completion_percentage': 100,
                'order': 1,
            },
        )
        self.assertEqual(ms_resp.status_code, 302)
        self.assertEqual(new_proj.progress_percentage, 100)

        # Create invoice with formset via view
        inv_resp = self.client.post(
            reverse('projects:invoice_create'),
            {
                'project': new_proj.pk,
                'client': self.client_user.pk,
                'issue_date': timezone.localdate().isoformat(),
                'due_date': (timezone.localdate() + timedelta(days=10)).isoformat(),
                'status': Invoice.STATUS_SENT,
                'tax_rate': '5.00',
                'notes': 'Thank you',
                'items-TOTAL_FORMS': '1',
                'items-INITIAL_FORMS': '0',
                'items-MIN_NUM_FORMS': '0',
                'items-MAX_NUM_FORMS': '1000',
                'items-0-description': 'Discovery Workshop',
                'items-0-quantity': '2.00',
                'items-0-unit_price': '500.00',
            },
        )
        self.assertEqual(inv_resp.status_code, 302)
        created_inv = Invoice.objects.get(project=new_proj)
        self.assertEqual(created_inv.total_amount, Decimal('1050.00'))
