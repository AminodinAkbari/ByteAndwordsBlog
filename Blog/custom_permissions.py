from rest_framework.permissions import BasePermission, SAFE_METHODS
from Comment.models import CommentModel
from django.conf import settings
from Blog.custom_exception import Locked
from Blog.custom_exception import EditTimeLimitExceeded

from django.utils import timezone
from datetime import timedelta
from django.conf import settings

class IsAdminOrReadOnly(BasePermission):
    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        return bool(request.user and request.user.is_staff)
    
class MaxCommentCountPerPost(BasePermission):
    """
    Allow a user to comment on a post only if they haven't exceeded the maximum
    allowed number of comments for that post.
    """
    def has_permission(self, request, view):

        # Only apply to creation (POST) requests
        if request.method != 'POST':
            return True

        # Get the post slug from the URL (as you do in your view)
        post_slug = view.kwargs.get('post_slug')
        if not post_slug:
            return False

        comment_count = CommentModel.objects.filter(
            author__id=request.user.id,
            post__slug=post_slug
        ).count()
        
        if not comment_count < settings.MAXIMUM_COMMENT_COUNT_FOR_A_POST:
            raise Locked()
        return True
    
class TimeBasedEditPermission(BasePermission):
    def has_object_permission(self, request, view, obj):
        if request.method not in ('PATCH', 'PUT'):
            return True

        now = timezone.now()
        allowed_until = obj.created_at + timedelta(minutes=settings.COMMENT_EDIT_TIMEOUT_MINUTES)
        if now > allowed_until:
            raise EditTimeLimitExceeded()
        return True

class AuthorOrReadOnly(BasePermission):
    """ Use cause: Post and Comment Model.
        (only post author and comment author have permissions on their own objects.)
    """
    def has_object_permission(self, request, view, obj):
        requested_user = request.user
        if request.method in SAFE_METHODS:
            return True
        else:
            if requested_user:
                try:
                    return obj.author == requested_user
                except:
                    return obj.uploaded_by == requested_user
            return False