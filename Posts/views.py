"""
This file contains the views for the Posts app. one of the views is FBV (Function Based View) and the other one is CBV (Class Based View). this isn't have any reason I just wanted to use both of them.
"""
from django.db.models import F, Q
from django.db.models.functions import Greatest

from django.contrib.postgres.search import SearchQuery, SearchRank

from django.contrib.postgres.search import TrigramSimilarity

from rest_framework import permissions
from rest_framework.viewsets import (
    ReadOnlyModelViewSet,
    GenericViewSet,
    ModelViewSet
)

from rest_framework.mixins import (
    CreateModelMixin,
    RetrieveModelMixin,
    UpdateModelMixin,
    DestroyModelMixin,
    ListModelMixin
)

from Posts.custom_mixins import PostVisibilityMixin

from Posts.models import Post,PostImages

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
        return qs

    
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