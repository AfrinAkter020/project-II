from django.urls import path
from . import views

urlpatterns = [
    path('csrf-token/', views.get_csrf_token, name='csrf-token'),
    path('auth/register/', views.register_user, name='register'),
    path('auth/login/', views.login_user, name='login'),
    path('auth/logout/', views.logout_user, name='logout'),
    path('auth/user/', views.current_user, name='current_user'),
    path('categories/', views.category_list, name='categories'),
    path('clubs/', views.club_list, name='club-list'),
    path('clubs/create/', views.create_club, name='create-club'),
    path('clubs/<int:club_id>/manage/', views.manage_club, name='manage-club'),
    path('clubs/<int:club_id>/', views.club_detail, name='club-detail'),
    path('clubs/<int:club_id>/follow/', views.club_follow, name='club-follow'),
    path('events/', views.event_list, name='event-list'),
    path('events/create/', views.create_event, name='create-event'),
    path('events/<int:event_id>/attendance/', views.event_attendance, name='event-attendance'),
    path('events/<int:event_id>/volunteers/', views.event_volunteer_applications, name='event-volunteers'),
    path('events/<int:event_id>/', views.event_detail, name='event-detail'),
    path('highlights/', views.event_highlights, name='event-highlights'),
    path('highlights/<int:highlight_id>/', views.event_highlight_detail, name='event-highlight-detail'),
    path('volunteers/mine/', views.my_volunteer_applications, name='my-volunteer-applications'),
    path('volunteers/<int:application_id>/manage/', views.manage_volunteer_application, name='manage-volunteer-application'),
    path('volunteers/<int:application_id>/check-in/', views.volunteer_duty_check_in, name='volunteer-duty-check-in'),
]