from rest_framework.permissions import BasePermission, SAFE_METHODS
from Utils.user_map_updater import userCommentMapUpdaterManager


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

        # Use your existing manager
        user_manager = userCommentMapUpdaterManager()
        return user_manager.can_user_comment_again(request.user.id, post_slug)
    
class AuthorOrReadOnly(BasePermission):
    """ Use cause: Post and Comment Model.
        (only post author and comment author have permissions on their own objects.)
    """
    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        else:
            if request.user:
                return obj.author == request.user
            return False