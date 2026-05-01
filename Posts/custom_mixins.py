from Posts.models import Post

class PostVisibilityMixin:
    """
    Mixin for any view that lists Post objects.
    Ensures the queryset respects admin / published visibility.
    """
    def get_queryset(self):
        # Apply visibility filter
        qs = Post.objects.visible_to(self.request.user)
        return qs