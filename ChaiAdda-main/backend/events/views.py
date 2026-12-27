from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.contrib.auth import login, logout
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt, ensure_csrf_cookie
from django.middleware.csrf import get_token
from .models import User, Event, Category, Attendance, VolunteerApplication, Club, ClubFollow, EventHighlight
from .serializers import (
    UserRegistrationSerializer, UserLoginSerializer, UserSerializer,
    EventSerializer, CategorySerializer, ClubSerializer, VolunteerApplicationSerializer,
    VolunteerApplicationCreateSerializer, VolunteerManagementSerializer, EventHighlightSerializer,
)

# CSRF Token endpoint
@api_view(['GET'])
@permission_classes([AllowAny])
@ensure_csrf_cookie
def get_csrf_token(request):
    return Response({'csrfToken': get_token(request)})

# Authentication Views
@csrf_exempt
@api_view(['POST'])
@permission_classes([AllowAny])
def register_user(request):
    serializer = UserRegistrationSerializer(data=request.data)
    if serializer.is_valid():
        user = serializer.save()
        login(request, user)
        return Response({
            'user': UserSerializer(user).data,
            'message': 'Registration successful'
        }, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

@api_view(['POST'])
@permission_classes([AllowAny])
def login_user(request):
    print(f"Login attempt - Session key before: {request.session.session_key}")
    print(f"Login attempt - Request data: {request.data}")
    
    serializer = UserLoginSerializer(data=request.data)
    if serializer.is_valid():
        user = serializer.validated_data['user']
        login(request, user)
        print(f"Login successful - Session key after: {request.session.session_key}")
        print(f"Login successful - User: {user.email}")
        
        # Ensure session is saved
        request.session.save()
        
        return Response({
            'user': UserSerializer(user).data,
            'message': 'Login successful'
        }, status=status.HTTP_200_OK)
    
    print(f"Login failed - Errors: {serializer.errors}")
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def logout_user(request):
    logout(request)
    return Response({'message': 'Logout successful'}, status=status.HTTP_200_OK)

@api_view(['GET'])
@permission_classes([AllowAny])
def current_user(request):
    print(f"Current User - Session key: {request.session.session_key}")
    print(f"Current User - User: {request.user}")
    print(f"Current User - Cookies: {dict(request.COOKIES)}")
    
    if request.user.is_authenticated:
        serializer = UserSerializer(request.user)
        return Response(serializer.data)
    else:
        return Response({'error': 'Not authenticated'}, status=status.HTTP_401_UNAUTHORIZED)


@api_view(['GET'])
@permission_classes([AllowAny])
def category_list(request):
    categories = Category.objects.all().order_by('name')
    return Response(CategorySerializer(categories, many=True).data)


@api_view(['GET'])
@permission_classes([AllowAny])
def club_list(request):
    clubs = Club.objects.filter(is_active=True).prefetch_related('followers')
    return Response(ClubSerializer(clubs, many=True, context={'request': request}).data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_club(request):
    if not request.user.is_admin and not request.user.is_superuser:
        return Response(
            {'error': 'Only admin users can create clubs.'},
            status=status.HTTP_403_FORBIDDEN,
        )
        # In this line, the Club is created in the database
    serializer = ClubSerializer(data=request.data, context={'request': request})
    if serializer.is_valid():
        club = serializer.save()
        # In this line, the Club is created in the database
        return Response(
            ClubSerializer(club, context={'request': request}).data,
            status=status.HTTP_201_CREATED,
        )
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['PATCH', 'DELETE'])
@permission_classes([IsAuthenticated])
def manage_club(request, club_id):
    if not request.user.is_admin and not request.user.is_superuser:
        return Response(
            {'error': 'Only admin users can manage clubs.'},
            status=status.HTTP_403_FORBIDDEN,
        )

    club = get_object_or_404(Club, id=club_id, is_active=True)
    if request.method == 'DELETE':
        club.is_active = False
        club.save(update_fields=['is_active', 'updated_at'])
        return Response(status=status.HTTP_204_NO_CONTENT)

    serializer = ClubSerializer(
        club,
        data=request.data,
        partial=True,
        context={'request': request},
    )
    if serializer.is_valid():
        updated_club = serializer.save()
        return Response(ClubSerializer(updated_club, context={'request': request}).data)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
@permission_classes([AllowAny])
def club_detail(request, club_id):
    club = get_object_or_404(Club, id=club_id, is_active=True)
    upcoming = club.events.filter(is_active=True, date__gte=timezone.localdate()).order_by('date', 'time')
    past = club.events.filter(is_active=True, date__lt=timezone.localdate()).order_by('-date', '-time')
    return Response({
        'club': ClubSerializer(club, context={'request': request}).data,
        'upcoming_events': EventSerializer(upcoming, many=True, context={'request': request}).data,
        'past_events': EventSerializer(past, many=True, context={'request': request}).data,
    })


@api_view(['POST', 'DELETE'])
@permission_classes([IsAuthenticated])
def club_follow(request, club_id):
    club = get_object_or_404(Club, id=club_id, is_active=True)
    follow = ClubFollow.objects.filter(user=request.user, club=club).first()
    if request.method == 'POST':
        if not follow:
            ClubFollow.objects.create(user=request.user, club=club)
        is_following = True
    else:
        if follow:
            follow.delete()
        is_following = False
    return Response({
        'is_following': is_following,
        'follower_count': club.followers.count(),
    })


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_event(request):
    if not request.user.is_admin and not request.user.is_superuser:
        return Response(
            {'error': 'Only admin users can create events.'},
            status=status.HTTP_403_FORBIDDEN
        )

    serializer = EventSerializer(data=request.data, context={'request': request})
    if serializer.is_valid():
        event = serializer.save()
        return Response(EventSerializer(event, context={'request': request}).data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
@permission_classes([AllowAny])
def event_list(request):
    events = Event.objects.filter(is_active=True).select_related('category', 'organizer')
    return Response(EventSerializer(events, many=True, context={'request': request}).data)


@api_view(['POST', 'DELETE'])
@permission_classes([IsAuthenticated])
def event_attendance(request, event_id):
    try:
        event = Event.objects.get(id=event_id, is_active=True)
    except Event.DoesNotExist:
        return Response({'error': 'Event not found.'}, status=status.HTTP_404_NOT_FOUND)

    attendance = Attendance.objects.filter(user=request.user, event=event).first()
    if request.method == 'POST':
        if event.is_past:
            return Response({'error': 'This event has already passed.'}, status=status.HTTP_400_BAD_REQUEST)
        if not attendance or attendance.status != 'attending':
            if event.available_spots <= 0:
                return Response({'error': 'This event is full.'}, status=status.HTTP_400_BAD_REQUEST)
            Attendance.objects.update_or_create(
                user=request.user,
                event=event,
                defaults={'status': 'attending'},
            )
        is_attending = True
    else:
        if attendance:
            attendance.delete()
        is_attending = False

    return Response({
        'is_attending': is_attending,
        'attendee_count': event.attendee_count,
        'available_spots': event.available_spots,
    })


@api_view(['PUT', 'DELETE'])
@permission_classes([IsAuthenticated])
def event_detail(request, event_id):
    try:
        event = Event.objects.select_related('category', 'organizer').get(id=event_id)
    except Event.DoesNotExist:
        return Response({'error': 'Event not found.'}, status=status.HTTP_404_NOT_FOUND)

    can_manage = request.user.is_superuser or request.user.is_admin or event.organizer_id == request.user.id
    if not can_manage:
        return Response({'error': 'You do not have permission to manage this event.'}, status=status.HTTP_403_FORBIDDEN)

    if request.method == 'DELETE':
        event.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    serializer = EventSerializer(event, data=request.data, context={'request': request})
    if serializer.is_valid():
        updated_event = serializer.save()
        return Response(EventSerializer(updated_event, context={'request': request}).data)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


def can_manage_event(user, event):
    return user.is_superuser or user.is_admin or event.organizer_id == user.id


def can_use_highlights(user):
    return user.is_authenticated and not user.is_admin and not user.is_superuser


@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def event_highlights(request):
    if not can_use_highlights(request.user):
        return Response(
            {'error': 'Program highlights are available to regular users only.'},
            status=status.HTTP_403_FORBIDDEN,
        )

    if request.method == 'GET':
        highlights = EventHighlight.objects.select_related('event', 'user').all()
        event_id = request.query_params.get('event')
        if event_id:
            highlights = highlights.filter(event_id=event_id)
        return Response(EventHighlightSerializer(highlights, many=True, context={'request': request}).data)

    serializer = EventHighlightSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    highlight = serializer.save(user=request.user)
    return Response(
        EventHighlightSerializer(highlight, context={'request': request}).data,
        status=status.HTTP_201_CREATED,
    )


@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def event_highlight_detail(request, highlight_id):
    if not can_use_highlights(request.user):
        return Response(
            {'error': 'Program highlights are available to regular users only.'},
            status=status.HTTP_403_FORBIDDEN,
        )

    highlight = get_object_or_404(EventHighlight.objects.select_related('user'), id=highlight_id)
    if highlight.user_id != request.user.id:
        return Response({'error': 'You do not have permission to delete this highlight.'}, status=status.HTTP_403_FORBIDDEN)
    highlight.delete()
    return Response(status=status.HTTP_204_NO_CONTENT)


@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def event_volunteer_applications(request, event_id):
    event = get_object_or_404(Event, id=event_id, is_active=True)
    is_manager = can_manage_event(request.user, event)

    if request.method == 'GET':
        applications = VolunteerApplication.objects.filter(event=event).select_related('user', 'event')
        if not is_manager:
            applications = applications.filter(user=request.user)
        return Response(VolunteerApplicationSerializer(applications, many=True).data)

    if is_manager:
        return Response(
            {'error': 'Event managers cannot apply to volunteer for their own event.'},
            status=status.HTTP_403_FORBIDDEN,
        )
    if event.is_past:
        return Response({'error': 'This event has already passed.'}, status=status.HTTP_400_BAD_REQUEST)
    serializer = VolunteerApplicationCreateSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    application, created = VolunteerApplication.objects.get_or_create(
        event=event,
        user=request.user,
        defaults=serializer.validated_data,
    )
    if not created:
        if application.status != 'rejected':
            return Response({'error': 'You already have an application for this event.'}, status=status.HTTP_409_CONFLICT)
        for field, value in serializer.validated_data.items():
            setattr(application, field, value)
        application.status = 'pending'
        application.assigned_role = ''
        application.reporting_time = None
        application.shift_start = None
        application.shift_end = None
        application.duty_zone = ''
        application.save()
    return Response(
        VolunteerApplicationSerializer(application).data,
        status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
    )


@api_view(['GET'])
@permission_classes([AllowAny])
def my_volunteer_applications(request):
    if not request.user.is_authenticated:
        return Response([])
    applications = VolunteerApplication.objects.filter(user=request.user).select_related('user', 'event')
    return Response(VolunteerApplicationSerializer(applications, many=True).data)


@api_view(['PATCH'])
@permission_classes([IsAuthenticated])
def manage_volunteer_application(request, application_id):
    application = get_object_or_404(
        VolunteerApplication.objects.select_related('event', 'user'),
        id=application_id,
    )
    if not can_manage_event(request.user, application.event):
        return Response({'error': 'You do not have permission to manage this event.'}, status=status.HTTP_403_FORBIDDEN)

    serializer = VolunteerManagementSerializer(application, data=request.data, partial=True)
    serializer.is_valid(raise_exception=True)
    updated_fields = serializer.validated_data
    if updated_fields.get('status') == 'completed' and not application.checked_in_at:
        return Response({'error': 'A volunteer must check in before being marked completed.'}, status=status.HTTP_400_BAD_REQUEST)
    if updated_fields.get('status') == 'approved' and application.event.is_past:
        return Response({'error': 'A past event cannot accept new volunteer assignments.'}, status=status.HTTP_400_BAD_REQUEST)
    application = serializer.save()
    if application.status == 'completed' and not application.completed_at:
        application.completed_at = timezone.now()
        application.save(update_fields=['completed_at', 'updated_at'])
    elif application.status != 'completed' and application.completed_at:
        application.completed_at = None
        application.save(update_fields=['completed_at', 'updated_at'])
    return Response(VolunteerApplicationSerializer(application).data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def volunteer_duty_check_in(request, application_id):
    application = get_object_or_404(
        VolunteerApplication.objects.select_related('event', 'user'),
        id=application_id,
        user=request.user,
    )
    if application.status != 'approved':
        return Response({'error': 'Only approved volunteers can check in.'}, status=status.HTTP_400_BAD_REQUEST)
    if application.event.date != timezone.localdate():
        return Response({'error': 'Volunteer duty check-in is available on the event date only.'}, status=status.HTTP_400_BAD_REQUEST)
    if not application.checked_in_at:
        application.checked_in_at = timezone.now()
        application.save(update_fields=['checked_in_at', 'updated_at'])
    return Response(VolunteerApplicationSerializer(application).data)
