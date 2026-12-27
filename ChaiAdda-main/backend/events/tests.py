from io import BytesIO
import tempfile
from datetime import timedelta

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.utils import timezone
from PIL import Image
from rest_framework.test import APITestCase

from .models import Attendance, Category, Club, ClubFollow, Event, EventHighlight, User, VolunteerApplication


class EventAttendanceTests(APITestCase):
	def setUp(self):
		self.user = User.objects.create_user(
			email='student@example.com',
			username='student',
			first_name='Campus',
			last_name='Student',
			password='test-password-123',
		)
		self.category = Category.objects.create(name='Academic')
		self.event = Event.objects.create(
			title='Study group',
			description='Prepare together',
			category=self.category,
			organizer=self.user,
			date=timezone.localdate() + timedelta(days=2),
			time='15:00',
			location='Library',
			capacity=2,
		)
		self.client.force_authenticate(user=self.user)

	def test_user_can_join_and_leave_event(self):
		events_response = self.client.get('/api/events/')
		self.assertFalse(events_response.data[0]['is_attending'])

		join_response = self.client.post(f'/api/events/{self.event.id}/attendance/')
		self.assertEqual(join_response.status_code, 200)
		self.assertTrue(join_response.data['is_attending'])
		self.assertEqual(join_response.data['attendee_count'], 1)
		self.assertEqual(Attendance.objects.filter(user=self.user, event=self.event).count(), 1)

		joined_events_response = self.client.get('/api/events/')
		self.assertTrue(joined_events_response.data[0]['is_attending'])

		leave_response = self.client.delete(f'/api/events/{self.event.id}/attendance/')
		self.assertEqual(leave_response.status_code, 200)
		self.assertFalse(leave_response.data['is_attending'])
		self.assertEqual(leave_response.data['available_spots'], 2)
		self.assertFalse(Attendance.objects.filter(user=self.user, event=self.event).exists())

	def test_joining_full_event_is_rejected(self):
		Event.objects.create(
			title='Full event',
			description='No seats left',
			category=self.category,
			organizer=self.user,
			date=timezone.localdate() + timedelta(days=3),
			time='15:00',
			location='Hall',
			capacity=1,
		)
		full_event = Event.objects.get(title='Full event')
		other_user = User.objects.create_user(
			email='another@example.com', username='another', password='test-password-123'
		)
		Attendance.objects.create(user=other_user, event=full_event)

		response = self.client.post(f'/api/events/{full_event.id}/attendance/')

		self.assertEqual(response.status_code, 400)
		self.assertEqual(response.data['error'], 'This event is full.')


class EventHighlightTests(APITestCase):
	def setUp(self):
		self.user = User.objects.create_user(
			email='highlight.user@example.com',
			username='highlightuser',
			password='test-password-123',
		)
		self.admin = User.objects.create_user(
			email='highlight.admin@example.com',
			username='highlightadmin',
			password='test-password-123',
			is_admin=True,
		)
		self.category = Category.objects.create(name='Highlights')
		self.past_event = Event.objects.create(
			title='Completed program',
			description='A completed campus program',
			category=self.category,
			organizer=self.admin,
			date=timezone.localdate() - timedelta(days=1),
			time='15:00',
			location='Auditorium',
		)
		self.highlight = EventHighlight.objects.create(
			event=self.past_event,
			user=self.user,
			image='event_highlights/moment.png',
			caption='A favorite moment',
		)

	def test_regular_user_can_view_highlights_and_only_delete_their_own(self):
		self.client.force_authenticate(user=self.user)
		list_response = self.client.get('/api/highlights/')
		self.assertEqual(list_response.status_code, 200)
		self.assertEqual(len(list_response.data), 1)
		self.assertEqual(list_response.data[0]['id'], self.highlight.id)

		other_user = User.objects.create_user(
			email='another.highlight@example.com',
			username='anotherhighlight',
			password='test-password-123',
		)
		self.client.force_authenticate(user=other_user)
		self.assertEqual(
			self.client.delete(f'/api/highlights/{self.highlight.id}/').status_code,
			403,
		)

		self.client.force_authenticate(user=self.user)
		self.assertEqual(
			self.client.delete(f'/api/highlights/{self.highlight.id}/').status_code,
			204,
		)

	def test_regular_user_can_share_a_community_highlight(self):
		image_data = BytesIO()
		Image.new('RGB', (1, 1), color='red').save(image_data, format='PNG')
		image_data.seek(0)
		self.client.force_authenticate(user=self.user)

		with tempfile.TemporaryDirectory() as media_root:
			with override_settings(MEDIA_ROOT=media_root):
				response = self.client.post('/api/highlights/', {
					'caption': 'A great campus moment',
					'image': SimpleUploadedFile('moment.png', image_data.read(), content_type='image/png'),
				}, format='multipart')

		self.assertEqual(response.status_code, 201)
		self.assertEqual(response.data['caption'], 'A great campus moment')
		self.assertEqual(EventHighlight.objects.get(caption='A great campus moment').user, self.user)

	def test_admin_cannot_access_highlight_feature(self):
		self.client.force_authenticate(user=self.admin)
		self.assertEqual(self.client.get('/api/highlights/').status_code, 403)
		self.assertEqual(self.client.post('/api/highlights/', {}).status_code, 403)
		self.assertEqual(
			self.client.delete(f'/api/highlights/{self.highlight.id}/').status_code,
			403,
		)

	def test_highlight_cannot_be_linked_to_a_future_event(self):
		future_event = Event.objects.create(
			title='Upcoming program',
			description='A future campus program',
			category=self.category,
			organizer=self.admin,
			date=timezone.localdate() + timedelta(days=1),
			time='15:00',
			location='Auditorium',
		)
		image_data = BytesIO()
		Image.new('RGB', (1, 1), color='red').save(image_data, format='PNG')
		image_data.seek(0)
		self.client.force_authenticate(user=self.user)
		response = self.client.post('/api/highlights/', {
			'event': future_event.id,
			'caption': 'Looking forward to this',
			'image': SimpleUploadedFile('moment.png', image_data.read(), content_type='image/png'),
		}, format='multipart')
		self.assertEqual(response.status_code, 400)
		self.assertIn('event', response.data)
		self.assertFalse(EventHighlight.objects.filter(event=future_event).exists())


class ClubFeatureTests(APITestCase):
	def setUp(self):
		self.student = User.objects.create_user(
			email='club.student@example.com',
			username='clubstudent',
			password='test-password-123',
		)
		self.club, _ = Club.objects.get_or_create(
			name='SMUCT Cultural Club',
			defaults={
				'category': 'Student Club',
				'description': 'Cultural events and performances',
			},
		)
		self.category = Category.objects.create(name='Cultural')
		self.manager = User.objects.create_user(
			email='club.admin@example.com',
			username='clubadmin',
			password='test-password-123',
			is_admin=True,
		)
		self.client.force_authenticate(user=self.student)

	def test_student_can_follow_club_and_see_club_events(self):
		event = Event.objects.create(
			title='Annual Cultural Fest',
			description='Music and drama',
			category=self.category,
			organizer=self.manager,
			club=self.club,
			volunteer_needed=True,
			volunteer_roles='Stage Management, Decoration',
			date=timezone.localdate() + timedelta(days=5),
			time='18:00',
			location='SMUCT Auditorium',
		)
		follow_response = self.client.post(f'/api/clubs/{self.club.id}/follow/')
		self.assertEqual(follow_response.status_code, 200)
		self.assertTrue(follow_response.data['is_following'])
		self.assertTrue(ClubFollow.objects.filter(user=self.student, club=self.club).exists())

		detail_response = self.client.get(f'/api/clubs/{self.club.id}/')
		self.assertEqual(detail_response.status_code, 200)
		self.assertTrue(detail_response.data['club']['is_following'])
		self.assertEqual(detail_response.data['upcoming_events'][0]['id'], event.id)

		unfollow_response = self.client.delete(f'/api/clubs/{self.club.id}/follow/')
		self.assertEqual(unfollow_response.status_code, 200)
		self.assertFalse(unfollow_response.data['is_following'])

	def test_only_admin_can_create_club(self):
		payload = {
			'name': 'Debating Club',
			'category': 'Student Club',
			'description': 'Campus debates',
		}
		student_response = self.client.post('/api/clubs/create/', payload, format='json')
		self.assertEqual(student_response.status_code, 403)

		self.client.force_authenticate(user=self.manager)
		admin_response = self.client.post('/api/clubs/create/', payload, format='json')
		self.assertEqual(admin_response.status_code, 201)
		self.assertTrue(Club.objects.filter(name='Debating Club').exists())

	def test_only_admin_can_edit_and_archive_club(self):
		event = Event.objects.create(
			title='Club meeting',
			description='A meeting hosted by the club',
			category=self.category,
			organizer=self.manager,
			club=self.club,
			date=timezone.localdate() + timedelta(days=2),
			time='15:00',
			location='Campus',
		)
		manage_url = f'/api/clubs/{self.club.id}/manage/'

		self.assertEqual(
			self.client.patch(manage_url, {'description': 'Changed'}, format='json').status_code,
			403,
		)
		self.assertEqual(self.client.delete(manage_url).status_code, 403)

		self.client.force_authenticate(user=self.manager)
		update_response = self.client.patch(
			manage_url,
			{'description': 'Updated club description'},
			format='json',
		)
		self.assertEqual(update_response.status_code, 200)
		self.assertEqual(update_response.data['description'], 'Updated club description')

		delete_response = self.client.delete(manage_url)
		self.assertEqual(delete_response.status_code, 204)
		self.club.refresh_from_db()
		event.refresh_from_db()
		self.assertFalse(self.club.is_active)
		self.assertEqual(event.club_id, self.club.id)
		self.assertNotIn(
			self.club.id,
			[club['id'] for club in self.client.get('/api/clubs/').data],
		)


class VolunteerManagementTests(APITestCase):
	def setUp(self):
		self.student = User.objects.create_user(
			email='volunteer@example.com', username='volunteer', password='test-password-123'
		)
		self.manager = User.objects.create_user(
			email='manager@example.com', username='manager', password='test-password-123', is_admin=True
		)
		self.category = Category.objects.create(name='Community')
		self.event = Event.objects.create(
			title='Campus festival', description='A campus event', category=self.category,
			organizer=self.manager, date=timezone.localdate() + timedelta(days=2),
			time='15:00', location='Main quad', capacity=100,
		)
		self.client.force_authenticate(user=self.student)

	def test_application_assignment_check_in_and_completion(self):
		application_url = f'/api/events/{self.event.id}/volunteers/'
		apply_response = self.client.post(application_url, {
			'requested_role': 'Photography', 'skills': 'Campus event photography',
		})
		self.assertEqual(apply_response.status_code, 201)
		self.assertEqual(apply_response.data['status'], 'pending')
		self.assertEqual(self.client.post(application_url, {
			'requested_role': 'Photography', 'skills': '',
		}).status_code, 409)
		application = VolunteerApplication.objects.get(event=self.event, user=self.student)
		self.client.force_authenticate(user=self.manager)
		manage_response = self.client.patch(f'/api/volunteers/{application.id}/manage/', {
			'status': 'approved', 'assigned_role': 'Stage photographer',
			'reporting_time': '14:00:00', 'shift_start': '14:30:00',
			'shift_end': '18:00:00', 'duty_zone': 'Main stage',
		}, format='json')
		self.assertEqual(manage_response.status_code, 200)
		self.assertEqual(manage_response.data['assigned_role'], 'Stage photographer')

		self.event.date = timezone.localdate()
		self.event.save(update_fields=['date'])
		self.client.force_authenticate(user=self.student)
		check_in_response = self.client.post(f'/api/volunteers/{application.id}/check-in/')
		self.assertEqual(check_in_response.status_code, 200)
		self.assertIsNotNone(check_in_response.data['checked_in_at'])

		self.client.force_authenticate(user=self.manager)
		complete_response = self.client.patch(
			f'/api/volunteers/{application.id}/manage/',
			{'status': 'completed', 'certificate_note': 'Campus festival volunteer'},
			format='json',
		)
		self.assertEqual(complete_response.status_code, 200)
		self.assertEqual(complete_response.data['status'], 'completed')
		self.assertIsNotNone(complete_response.data['completed_at'])

	def test_event_manager_cannot_apply_as_volunteer(self):
		self.client.force_authenticate(user=self.manager)
		response = self.client.post(f'/api/events/{self.event.id}/volunteers/', {
			'requested_role': 'Stage support', 'skills': '',
		})
		self.assertEqual(response.status_code, 403)
		self.assertFalse(VolunteerApplication.objects.filter(event=self.event, user=self.manager).exists())

	def test_non_manager_cannot_manage_application(self):
		application = VolunteerApplication.objects.create(
			event=self.event, user=self.student, requested_role='Registration desk'
		)
		other_user = User.objects.create_user(
			email='other@example.com', username='other', password='test-password-123'
		)
		self.client.force_authenticate(user=other_user)
		response = self.client.patch(
			f'/api/volunteers/{application.id}/manage/', {'status': 'approved'}, format='json'
		)
		self.assertEqual(response.status_code, 403)

	def test_volunteer_dashboard_only_returns_current_users_applications(self):
		VolunteerApplication.objects.create(
			event=self.event, user=self.student, requested_role='Guest hospitality'
		)
		other_user = User.objects.create_user(
			email='other@example.com', username='other', password='test-password-123'
		)
		VolunteerApplication.objects.create(
			event=self.event, user=other_user, requested_role='Crowd control'
		)
		response = self.client.get('/api/volunteers/mine/')
		self.assertEqual(response.status_code, 200)
		self.assertEqual(len(response.data), 1)
		self.assertEqual(response.data[0]['user']['id'], self.student.id)
