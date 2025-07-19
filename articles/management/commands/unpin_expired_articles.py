from django.core.management.base import BaseCommand
from django.utils import timezone
from articles.models import Article

class Command(BaseCommand):
    help = 'Unpins articles whose pinned_until time has passed'

    def handle(self, *args, **kwargs):
        now = timezone.now()
        expired_pins = Article.objects.filter(is_pinned=True, pinned_until__lte=now)

        for article in expired_pins:
            article.is_pinned = False
            article.pinned_until = None
            article.save()
            self.stdout.write(f'✅ Unpinned: {article.title}')

        self.stdout.write(f'✅ Done. Total unpinned: {expired_pins.count()}')
