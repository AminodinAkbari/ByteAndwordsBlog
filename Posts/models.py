"""This model will include these fields:
- Title
- Slug: A short label for something, containing only letters, numbers, underscores or hyphens.
- Content: The main content of the post.
- Created: The date and time the post was created.
- Updated: The date and time the post was last updated(automatically set when the model updated).
- Status: The status of the post, which can be either draft or published.
- Author: A many-to-one relationship to the user model, which represents the author of the post.
- Tags: A many-to-many relationship to the tag model, which represents the tags of the post.
- Category: A many-to-one relationship to the category model, which represents the category of the post.
- Image: The image of the post.
"""
import os
import shutil
from django.db import models
from django.utils import timezone
from django.conf import settings
User = settings.AUTH_USER_MODEL
from django.utils.text import slugify
from django.urls import reverse
from Posts.queryset_method import PostQuerySet
from Utils.html_sanitizer import PostHtmlContentSanitizer
from django.contrib.postgres.search import SearchVectorField
from django.contrib.postgres.indexes import GinIndex

html_sanitizer = PostHtmlContentSanitizer()

# TODO: Maybe it's good idea if we add relation between category and tags.
class Category(models.Model):
    name = models.CharField(max_length=60)
    slug = models.SlugField(max_length=100, unique=True, blank=True)

    def __str__(self):
        return self.name

    def save(self , *args , **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super(Category , self).save(*args , **kwargs)

class Tag(models.Model):
    name = models.CharField(max_length=60)
    slug = models.SlugField(max_length=100, unique=True, blank=True)

    def __str__(self):
        return self.name

    def save(self , *args , **kwargs):
        self.slug = slugify(self.name)
        super(Tag , self).save(*args , **kwargs)

class Post(models.Model):
    STATUS_CHOICES = (
        ('draft', 'Draft'),
        ('published', 'Published'),
        ('deleted' , 'Deleted')
    )
    objects = PostQuerySet.as_manager()
    title = models.CharField(max_length=200)
    title_fa = models.CharField(max_length=200, blank=True, null=True)
    slug = models.SlugField(max_length=200, unique=True , blank=True)
    # TODO: sanitize and secure the content from malicious inputs. do it with bleech in save method (for admin and API will work)
    content = models.TextField()
    content_fa = models.TextField(blank=True, null=True)   # Persian content
    created = models.DateTimeField(default=timezone.now)
    updated = models.DateTimeField(auto_now=True)
    published = models.DateTimeField(blank=True , default=timezone.now , null=True) # if the post is published, set the published date (automatically set when the model updated)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='draft')
    author = models.ForeignKey(User, on_delete=models.CASCADE)
    tags = models.ManyToManyField(Tag, blank=True)
    category = models.ForeignKey(Category, blank=True, null=True, on_delete=models.SET_NULL, related_name='posts')
    cover_image = models.ImageField(upload_to='posts_cover/%Y/%m/%d', blank=True)
    summary = models.TextField(blank=True, null=True)
    view_count = models.PositiveIntegerField(default=0)

    search_document = SearchVectorField(null=True, editable=False)
    
    class Meta:
        indexes = [
            GinIndex(fields=["search_document"], name="post_search_gin"),
            # typo tolerance indexes:
            GinIndex(
                fields=["title"],
                name="post_title_trgm_gin",
                opclasses=["gin_trgm_ops"],
            ),
            GinIndex(
                fields=["content"],
                name="post_content_trgm_gin",
                opclasses=["gin_trgm_ops"],
            ),
        ]
        ordering = ['-published']
        
    def save(self , *args, **kwargs):
        request = kwargs.pop('request', None)
        if not self.slug:
            self.slug = slugify(self.title)
        # if the post is published, set the published date
        if self.status == 'published' and not self.published:
            self.published = timezone.now()

        # sanitize post html content
        if self.content:
            self.content = html_sanitizer.sanitize_html(self.content)
        if self.content_fa:
            self.content_fa = html_sanitizer.sanitize_html(self.content_fa)

        # current user should be the author of the post
        # TODO: can we remove this section and pass the responsability to DRF it self ?
        if request is not None and not self.author_id:
            self.author = request.user

        super(Post, self).save(*args, **kwargs)        

    # TODO: make delete of this model and next model DRY
    def delete(self ,*args ,**kwargs):
        post_images_folder_path = os.path.join(str(settings.MEDIA_ROOT) + f"/posts_images/{self.slug}")
        shutil.rmtree(post_images_folder_path , ignore_errors = True)
        super(Post, self).delete(*args , **kwargs)

    def get_absolute_url(self):
        return reverse('detail_view', args=[self.slug])

    def __str__(self):
        return self.title
    
class PostView(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='views')
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    session_key = models.CharField(max_length=40, blank=True, null=True)
    ip_address = models.GenericIPAddressField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=['post', '-created_at']),
            models.Index(fields=['ip_address', 'session_key']),
        ]

def post_article_location(self, filename):
    loc = f"posts_images/{self.uploaded_by.username}/{filename}"
    return loc

class PostImages(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE,null=True, blank=True)
    uploaded_by = models.ForeignKey(User, on_delete=models.CASCADE, null=True)
    image = models.ImageField(upload_to = post_article_location)
    alt = models.CharField(max_length = 300)
    caption = models.TextField(null=True , blank = True)

    def delete(self ,*args ,**kwargs):
        # TODO: This function maybe keep some empty folders.
        # removes the physical file from the storage (use save=False to avoid extra save)
        self.image.delete(save=False)
        # removes from database ()
        super().delete(*args, **kwargs)

