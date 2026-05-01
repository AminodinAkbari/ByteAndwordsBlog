from django.db import models
from django.contrib.auth import get_user_model

User = get_user_model()

class PostQuerySet(models.QuerySet):
    """
    Return posts that `user` is allowed to see.
    Admins see everything; authors can see their own drafts; others see only published.
    """
    def visible_to(self, user):
        if not user.is_authenticated:
            return self.filter(status='published')

        if user.is_staff or user.is_superuser:
            return self.all()

        return self.filter(
            models.Q(status='published') |
            models.Q(status='draft', author=user)
        )