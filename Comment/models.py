"""
This module defines the models for the comments section of the blog.

fields:
    - author: ForeignKey to the User model
    - content: TextField
    - created_at: DateTimeField
    - updated_at: DateTimeField
    - post: ForeignKey to the Post model

methods:
    - __str__: returns the content of the comment
    - get_edit_comment_url: returns the url for editing the comment
"""
from django.urls import reverse
from django.db import models
from Posts.models import Post
from django.conf import settings
User = settings.AUTH_USER_MODEL

# Create your models here.
class CommentModel(models.Model):
    """
    This class defines the model for the comments section of the blog.
    """
    post = models.ForeignKey(Post, on_delete=models.CASCADE , related_name='comments')
    author = models.ForeignKey(User, on_delete=models.CASCADE)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    edited = models.BooleanField(default=False)
    is_approved = models.BooleanField(default=False , blank=False , null=False)
    # parent column use for reply feature .
    parent = models.ForeignKey(
        'self',
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name='replies'
    )

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.content
    
class CommentLike(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    comment = models.ForeignKey(CommentModel, on_delete=models.CASCADE, related_name='likes')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'comment')   # one like per user