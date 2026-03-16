import logging
from django.db.models.signals import post_save
from django.db import transaction
from django.dispatch import receiver
from Posts.models import Post

from Posts.tasks import generate_post_summary_task
from Blog.settings import logger

# TODO: Control post size that not too big for generating summery via AI.
@receiver(post_save, sender=Post)
def generate_summary(sender, instance, created, **kwargs):
   logger.info("SIGNAL TRIGGER ...")
   if created:
       transaction.on_commit(
           lambda: generate_post_summary_task.delay(instance.slug)
       )
