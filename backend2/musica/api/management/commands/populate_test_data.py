"""
Management command to populate test data for Musica app
Usage: python manage.py populate_test_data
"""
from django.core.management.base import BaseCommand
from django.utils import timezone
from api.models import User, Song
import random


class Command(BaseCommand):
    help = 'Populate database with test songs and users'

    def handle(self, *args, **kwargs):
        self.stdout.write('Creating test data...\n')

        # Create test user if doesn't exist
        try:
            user = User.objects.get(username='testuser')
            self.stdout.write(self.style.SUCCESS('✓ Test user already exists'))
        except User.DoesNotExist:
            user = User.objects.create_user(
                username='testuser',
                email='test@musica.com',
                password='testpass123',
                display_name='Test Artist',
                image='https://i.pravatar.cc/150?img=1'
            )
            self.stdout.write(self.style.SUCCESS('✓ Created test user'))

        # Test songs data
        test_songs = [
            {
                'id': 'song_001',
                'title': 'Summer Vibes',
                'type': 'pop',
                'audio_url': 'https://www.soundhelix.com/examples/mp3/SoundHelix-Song-1.mp3',
                'image_url': 'https://picsum.photos/400/400?random=1',
                'lyric': """[Verse 1]
Walking down the beach
Sun is shining bright
Feel the summer breeze
Everything's alright

[Chorus]
Summer vibes, feeling free
Dancing by the sea
Summer vibes, you and me
This is where we're meant to be""",
                'prompt': 'upbeat summer pop song',
            },
            {
                'id': 'song_002',
                'title': 'Midnight Dreams',
                'type': 'electronic',
                'audio_url': 'https://www.soundhelix.com/examples/mp3/SoundHelix-Song-2.mp3',
                'image_url': 'https://picsum.photos/400/400?random=2',
                'lyric': """[Verse 1]
In the darkness of the night
Chasing dreams until the light
Neon colors all around
Lost in this electric sound

[Chorus]
Midnight dreams are calling me
In this endless symphony
Midnight dreams, wild and free
This is our reality""",
                'prompt': 'electronic dance music',
            },
            {
                'id': 'song_003',
                'title': 'Acoustic Sunrise',
                'type': 'folk',
                'audio_url': 'https://www.soundhelix.com/examples/mp3/SoundHelix-Song-3.mp3',
                'image_url': 'https://picsum.photos/400/400?random=3',
                'lyric': """[Verse 1]
Guitar strings in morning light
Coffee brewing, feels so right
Simple moments that we share
Love is floating in the air

[Chorus]
Acoustic sunrise, start the day
Let the music guide our way
Acoustic sunrise, here to stay
In your arms is where I'll stay""",
                'prompt': 'acoustic folk song',
            },
            {
                'id': 'song_004',
                'title': 'City Lights',
                'type': 'rock',
                'audio_url': 'https://www.soundhelix.com/examples/mp3/SoundHelix-Song-4.mp3',
                'image_url': 'https://picsum.photos/400/400?random=4',
                'lyric': """[Verse 1]
Concrete jungle all around
Traffic making that familiar sound
Looking up at neon signs
This is where our story finds

[Chorus]
City lights are shining bright
Guiding us through the night
City lights, hold on tight
Everything will be alright""",
                'prompt': 'energetic rock song',
            },
            {
                'id': 'song_005',
                'title': 'Chill Lofi Beats',
                'type': 'lofi',
                'audio_url': 'https://www.soundhelix.com/examples/mp3/SoundHelix-Song-5.mp3',
                'image_url': 'https://picsum.photos/400/400?random=5',
                'lyric': """[Verse 1]
Rain drops on my window pane
Study music for the brain
Mellow vibes throughout the day
Let the worries drift away

[Chorus]
Lofi beats to relax
Mind and body can detach
Lofi beats, find your track
Never looking back""",
                'prompt': 'chill lofi hip hop',
            },
        ]

        # Create songs
        created_count = 0
        for song_data in test_songs:
            song, created = Song.objects.get_or_create(
                id=song_data['id'],
                defaults={
                    'user': user,
                    'title': song_data['title'],
                    'type': song_data['type'],
                    'audio_url': song_data['audio_url'],
                    'image_url': song_data['image_url'],
                    'lyric': song_data['lyric'],
                    'prompt': song_data['prompt'],
                    'public': True,  # Make songs public
                    'instrumental': False,
                    'tags': [song_data['type'], 'test'],
                    'duration': random.randint(120, 240),
                    'generate_id': 1,
                    'created_date': timezone.now(),
                    'play_num': random.randint(100, 1000),
                    'favorite_num': random.randint(10, 100),
                    'download_num': random.randint(5, 50),
                    'share_num': random.randint(1, 20),
                    'upvote_num': random.randint(20, 200),
                    'step_num': 100,
                }
            )
            if created:
                created_count += 1
                self.stdout.write(self.style.SUCCESS(f'  ✓ Created: {song.title}'))
            else:
                self.stdout.write(f'  - Already exists: {song.title}')

        self.stdout.write(self.style.SUCCESS(f'\n✅ Done! Created {created_count} new songs.'))
        self.stdout.write(self.style.SUCCESS(f'Total songs in database: {Song.objects.count()}'))
        self.stdout.write(self.style.SUCCESS(f'Public songs: {Song.objects.filter(public=True).count()}'))
        self.stdout.write('\nRefresh your frontend to see the songs!')
