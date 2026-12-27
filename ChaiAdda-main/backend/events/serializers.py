from rest_framework import serializers
from rest_framework.exceptions import ValidationError
from django.contrib.auth import authenticate
from .models import User, Event, Category, Attendance, VolunteerApplication, Club, ClubFollow, EventHighlight

class UserRegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    password_confirm = serializers.CharField(write_only=True)
    
    class Meta:
        model = User
        fields = ('email', 'username', 'first_name', 'last_name', 'university', 'password', 'password_confirm')
    
    def validate(self, attrs):
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError("Passwords don't match")
        return attrs
    
    def create(self, validated_data):
        validated_data.pop('password_confirm')
        password = validated_data.pop('password')
        user = User.objects.create_user(**validated_data)
        user.set_password(password)
        user.save()
        return user

class UserLoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField()
    
    def validate(self, attrs):
        email = attrs.get('email')
        password = attrs.get('password')
        
        if email and password:
            user = authenticate(username=email, password=password)
            if not user:
                raise serializers.ValidationError('Invalid email or password')
            if not user.is_active:
                raise serializers.ValidationError('User account is disabled')
            attrs['user'] = user
            return attrs
        else:
            raise serializers.ValidationError('Must include email and password')

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('id', 'email', 'username', 'first_name', 'last_name', 'university', 'bio', 'is_admin', 'is_superuser', 'created_at')
        read_only_fields = ('id', 'created_at')

class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ('id', 'name', 'description', 'color')


class ClubSerializer(serializers.ModelSerializer):
    follower_count = serializers.SerializerMethodField()
    is_following = serializers.SerializerMethodField()

    class Meta:
        model = Club
        fields = (
            'id', 'name', 'category', 'description', 'logo', 'cover_image',
            'contact_name', 'contact_email', 'is_active', 'follower_count',
            'is_following', 'created_at', 'updated_at',
        )
        read_only_fields = ('id', 'is_active', 'created_at', 'updated_at')

    def get_follower_count(self, club):
        return club.followers.count()

    def get_is_following(self, club):
        request = self.context.get('request')
        return bool(request and request.user.is_authenticated and club.followers.filter(user=request.user).exists())


class EventSerializer(serializers.ModelSerializer):
    organizer = UserSerializer(read_only=True)
    category = CategorySerializer(read_only=True)
    club = ClubSerializer(read_only=True)
    category_id = serializers.IntegerField(write_only=True)
    club_id = serializers.IntegerField(write_only=True, required=False, allow_null=True)
    attendee_count = serializers.ReadOnlyField()
    available_spots = serializers.ReadOnlyField()
    is_past = serializers.ReadOnlyField()
    is_attending = serializers.SerializerMethodField()
    image = serializers.ImageField(required=False, allow_null=True)
    
    class Meta:
        model = Event
        fields = (
            'id', 'title', 'description', 'category', 'category_id', 
            'organizer', 'club', 'club_id', 'date', 'time', 'location', 'capacity', 'image',
            'volunteer_needed', 'volunteer_roles',
            'is_active', 'requires_registration', 'attendee_count',
            'available_spots', 'is_past', 'is_attending', 'created_at', 'updated_at'
        )
        read_only_fields = ('id', 'organizer', 'is_active', 'created_at', 'updated_at')
    
    def create(self, validated_data):
        request = self.context['request']
        club_id = validated_data.pop('club_id', None)
        if club_id:
            validated_data['club'] = Club.objects.filter(id=club_id, is_active=True).first()
        if request.user.is_authenticated:
            validated_data['organizer'] = request.user
        else:
            # For testing purposes, use the first user if no auth
            from .models import User
            validated_data['organizer'] = User.objects.first()
        return super().create(validated_data)

    def update(self, instance, validated_data):
        club_id = validated_data.pop('club_id', serializers.empty)
        if club_id is not serializers.empty:
            instance.club = Club.objects.filter(id=club_id, is_active=True).first() if club_id else None
        return super().update(instance, validated_data)

    def get_is_attending(self, event):
        request = self.context.get('request')
        return bool(
            request
            and request.user.is_authenticated
            and event.attendances.filter(user=request.user, status='attending').exists()
        )


class EventHighlightSerializer(serializers.ModelSerializer):
    event_title = serializers.CharField(source='event.title', read_only=True)
    event_date = serializers.DateField(source='event.date', read_only=True)
    uploader_name = serializers.SerializerMethodField()
    uploader_id = serializers.IntegerField(source='user.id', read_only=True)

    class Meta:
        model = EventHighlight
        fields = (
            'id', 'event', 'event_title', 'event_date', 'image', 'caption',
            'uploader_name', 'uploader_id', 'created_at',
        )
        read_only_fields = ('id', 'created_at')
        extra_kwargs = {
            'event': {'required': False, 'allow_null': True},
        }

    def validate_event(self, event):
        if event and not event.is_past:
            raise serializers.ValidationError('Highlights can only be added after an event is completed.')
        return event

    def get_uploader_name(self, highlight):
        name = f'{highlight.user.first_name} {highlight.user.last_name}'.strip()
        return name or highlight.user.username


class AttendanceSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    event = EventSerializer(read_only=True)
    
    class Meta:
        model = Attendance
        fields = ('id', 'user', 'event', 'status', 'created_at', 'updated_at')
        read_only_fields = ('id', 'user', 'event', 'created_at', 'updated_at')

class CreateAttendanceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Attendance
        fields = ('event', 'status')
    
    def create(self, validated_data):
        request = self.context['request']
        if request.user.is_authenticated:
            validated_data['user'] = request.user
            return super().create(validated_data)
        else:
            raise ValidationError('Authentication required to create attendance')


class VolunteerApplicationSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    event_title = serializers.CharField(source='event.title', read_only=True)
    event_date = serializers.DateField(source='event.date', read_only=True)
    event_time = serializers.TimeField(source='event.time', read_only=True)
    event_location = serializers.CharField(source='event.location', read_only=True)

    class Meta:
        model = VolunteerApplication
        fields = (
            'id', 'event', 'event_title', 'event_date', 'event_time', 'event_location',
            'user', 'requested_role', 'skills', 'status', 'assigned_role',
            'reporting_time', 'shift_start', 'shift_end', 'duty_zone',
            'checked_in_at', 'completed_at', 'certificate_note', 'created_at', 'updated_at',
        )
        read_only_fields = ('id', 'event', 'user', 'status', 'checked_in_at', 'completed_at', 'created_at', 'updated_at')


class VolunteerApplicationCreateSerializer(serializers.Serializer):
    requested_role = serializers.CharField(max_length=100)
    skills = serializers.CharField(required=False, allow_blank=True, max_length=2000)


class VolunteerManagementSerializer(serializers.ModelSerializer):
    class Meta:
        model = VolunteerApplication
        fields = ('status', 'assigned_role', 'reporting_time', 'shift_start', 'shift_end', 'duty_zone', 'certificate_note')
        extra_kwargs = {
            'status': {'required': False},
            'assigned_role': {'required': False},
            'reporting_time': {'required': False},
            'shift_start': {'required': False},
            'shift_end': {'required': False},
            'duty_zone': {'required': False},
            'certificate_note': {'required': False},
        }

