from typing import List
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from articles.models import Article

DEFAULT_BATCH_SIZE = 200

class Command(BaseCommand):
    help = "Unpin articles where pinned_until <= now (idempotent, batched, safe for parallel runs)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--batch-size",
            type=int,
            default=DEFAULT_BATCH_SIZE,
            help=f"Max items per loop (default {DEFAULT_BATCH_SIZE}).",
        )

    def handle(self, *args, **opts):
        batch_size = opts["batch_size"]
        total_unpinned = 0

        while True:
            now = timezone.now()
            with transaction.atomic():
                qs = (
                    Article.objects.select_for_update(skip_locked=True)
                    .filter(is_pinned=True, pinned_until__lte=now)
                    .order_by("pinned_until")[:batch_size]
                )
                items: List[Article] = list(qs)
                if not items:
                    break

                for art in items:
                    art.is_pinned = False
                    art.pinned_until = None
                    art.save(update_fields=["is_pinned", "pinned_until"])
                    total_unpinned += 1
                    self.stdout.write(f"✅ Unpinned: {art.title}")

        self.stdout.write(self.style.SUCCESS(f"✅ Done. Total unpinned: {total_unpinned}"))
