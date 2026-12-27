from django.db import migrations


def seed_cultural_club(apps, schema_editor):
    Club = apps.get_model('events', 'Club')
    Club.objects.get_or_create(
        name='SMUCT Cultural Club',
        defaults={
            'category': 'Student Club',
            'description': (
                'Organizes Pahela Baishakh, Boshonto Boron, concerts, drama, '
                'dance and other cultural competitions.'
            ),
        },
    )


def remove_cultural_club(apps, schema_editor):
    Club = apps.get_model('events', 'Club')
    Club.objects.filter(name='SMUCT Cultural Club').delete()


class Migration(migrations.Migration):
    dependencies = [
        ('events', '0006_club_event_volunteer_needed_event_volunteer_roles_and_more'),
    ]

    operations = [
        migrations.RunPython(seed_cultural_club, remove_cultural_club),
    ]
