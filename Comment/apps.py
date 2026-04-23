from django.apps import AppConfig


class CommentConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'Comment'

    def ready(self):
        from Comment.signals import comment_counter_signal