"""
This file contains the views for the Posts app. one of the views is FBV (Function Based View) and the other one is CBV (Class Based View). this isn't have any reason I just wanted to use both of them.
"""
from django.db.models import F, Q
from django.db.models.functions import Greatest
from django.utils import timezone

from django.contrib.postgres.search import SearchQuery, SearchRank

from django.contrib.postgres.search import TrigramSimilarity

from rest_framework.response import Response
from rest_framework import permissions, status
from rest_framework.viewsets import (
    ReadOnlyModelViewSet,
    GenericViewSet,
    ModelViewSet
)
from rest_framework.decorators import action
from rest_framework.throttling import AnonRateThrottle, UserRateThrottle

from rest_framework.mixins import (
    CreateModelMixin,
    RetrieveModelMixin,
    UpdateModelMixin,
    DestroyModelMixin,
    ListModelMixin
)

from Posts.custom_mixins import PostVisibilityMixin

from Posts.models import Post,PostImages, PostView

from Posts.serializer import (
    PostSerializer,
    PostsImagesSerializer,
    PostDetailSerializer,
    TagsSerializer,
    CategorySerializer
)
from Posts.pagination import NormalResultsPagination
from Posts.models import Post, Tag, Category
from Blog import custom_permissions

# anonymous users get 100/hour, and authenticated users also get 100/hour, but the limits are tracked separately.
class ViewLogAnonThrottle(AnonRateThrottle):
    rate = '100/hour'

class ViewLogUserThrottle(UserRateThrottle):
    rate = '100/hour'

class PostsListView(PostVisibilityMixin, ReadOnlyModelViewSet):
    """
    Unified endpoint for listing, searching, and filtering posts.
    Query params:
      q         - full‑text search
      tag       - filter by one or more tags (OR logic, can repeat param)
    """
    serializer_class = PostSerializer

    def get_queryset(self):
        # Base queryset filtered by visibility (handles auth, drafts for authors etc.)
        qs = super().get_queryset()

        # Tag filtering
        tag_slugs = self.request.query_params.getlist('tag')
        if tag_slugs:
            for slug in tag_slugs:
                qs = qs.filter(tags__slug = slug)
            qs.distinct()
            
        # Category filtering
        category_slug = self.request.query_params.get('category')
        if category_slug:
            qs = qs.filter(category__slug=category_slug)
                

        # Full‑text search
        q = (self.request.query_params.get('q') or '').strip()
        if not q:
            return qs.order_by('-published')

        search_query = SearchQuery(q, config='english', search_type='websearch')
        qs = qs.annotate(
            rank=SearchRank(F('search_document'), search_query),
            similarity=Greatest(
                TrigramSimilarity('title', q),
                TrigramSimilarity('content', q),
            ),
            score=(F('rank') * 1.0) + (F('similarity') * 0.3),
        ).filter(
            Q(rank__gt=0.05) | Q(similarity__gt=0.15)
        ).order_by('-score', '-published')

        return qs.exclude(status='deleted')
        
class ALLPostsCustomMixins:
    """Custom Mixin to filter published posts."""
    def get_queryset(self):
        return Post.objects.all()
    
class SlugLookupCustomMixin:
    """Custom Mixin to use slug as lookup field."""
    lookup_field = "slug"
    
class PublishedPostBySlugMixin(ALLPostsCustomMixins, SlugLookupCustomMixin):
    """Custom mixin to retrieve a published post by slug."""
    ...

class PublishedPostViewSet(PublishedPostBySlugMixin, ReadOnlyModelViewSet):
    """ This view listing all published posts. """
    serializer_class = PostSerializer
    pagination_class = NormalResultsPagination
    lookup_field = "slug"

    def get_queryset(self):
        qs = Post.objects.filter(status='published') # exclude drafts and deleted
        # Optional filter by author username
        author_username = self.request.query_params.get('author')
        if author_username:
            qs = qs.filter(author__username=author_username)
        category_slug = self.request.query_params.get('category')
        # Optional filter by category slug
        if category_slug:
            qs = qs.filter(category__slug = category_slug)
        return qs
    
    @action(detail=True, methods=['post'], url_path='view', throttle_classes=[ViewLogAnonThrottle,ViewLogUserThrottle])
    def log_view(self, request, slug=None):
        post = self.get_object()
        ip = request.META.get('REMOTE_ADDR')
        visitor_id = request.headers.get('X-Visitor-Id', '')
        cutoff = timezone.now() - timezone.timedelta(minutes=30)

        # Use IP + visitor_id for dedup (fallback to session_key if available)
        lookup = {
            'post': post,
            'ip_address': ip,
            'created_at__gte': cutoff
        }
        if visitor_id:
            lookup['session_key'] = visitor_id    # reuse the session_key field
        else:
            # fallback for bots / curl
            lookup['session_key'] = request.session.session_key or None

        recent = PostView.objects.filter(**lookup).exists()

        if not recent:
            PostView.objects.create(
                post=post,
                user=request.user if request.user.is_authenticated else None,
                session_key=visitor_id or request.session.session_key,
                ip_address=ip
            )
            Post.objects.filter(pk=post.pk).update(
                view_count=F('view_count') + 1
            )

        return Response(status=status.HTTP_204_NO_CONTENT)

    
class CRUDPostsViewset(
    PublishedPostBySlugMixin,
    ModelViewSet
):
    """ create,read,update and delete posts models."""
    serializer_class = PostDetailSerializer
    permission_classes = [custom_permissions.IsAdminOrReadOnly]
    lookup_field = "slug"

    def perform_create(self, serializer):
        serializer.save(author=self.request.user)
        
    def perform_destroy(self, instance):
        # Soft delete: set status to 'deleted' and save
        instance.status = 'deleted'
        instance.save(update_fields=['status'])
    

class PostsImagesView(GenericViewSet, CreateModelMixin, RetrieveModelMixin,
                      UpdateModelMixin, DestroyModelMixin, ListModelMixin):
    queryset = PostImages.objects.all()
    serializer_class = PostsImagesSerializer
    permission_classes = [custom_permissions.AuthorOrReadOnly]

    def get_queryset(self):
        qs = super().get_queryset()
        # If 'mine=true' query param is passed, return only current user's images
        if self.request.query_params.get('mine') == 'true':
            return qs.filter(uploaded_by=self.request.user)
        return qs

class ListingTagsView(ReadOnlyModelViewSet):
    queryset = Tag.objects.all()
    serializer_class = TagsSerializer
    permission_classes = [permissions.AllowAny]

class CRUDTagView(
    GenericViewSet,
    CreateModelMixin, 
    RetrieveModelMixin,
    UpdateModelMixin, 
    DestroyModelMixin,
    ListModelMixin    
):
    queryset = Tag.objects.all()
    pagination_class = None
    serializer_class = TagsSerializer
    permission_classes = [custom_permissions.IsAdminOrReadOnly]
    lookup_field = "slug"

class CategoryViewSet(ReadOnlyModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer