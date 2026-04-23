from django.db.models.signals import post_save
from django.db import transaction
from django.dispatch import receiver
from Comment.models import CommentModel
from Utils.user_map_updater import userCommentMapUpdaterManager
commentMapUpdater = userCommentMapUpdaterManager()

from Blog.settings import logger

@receiver(post_save, sender=CommentModel)
def comment_counter_signal(sender, instance, created, **kwargs):
   logger.info("SIGNAL TRIGGER ...")
   if created:
       logger.info("COMMENT CREATE")
       transaction.on_commit(
           lambda: commentMapUpdater.update_map_on_each_comment(instance.id)
       )
