# Posts/serializers.py

from rest_framework import serializers
from Posts.models import Post, Tag, Category,PostImages
from Comment.serializer import CommentSerializer
from PIL import Image, UnidentifiedImageError

# TODO: both of these serializers is like each other. we can make them one or make them inherits.
class TagsSerializer(serializers.ModelSerializer):
    """
    Serializer for Tag mode.
    """
    class Meta:
        model = Tag
        exclude = ['id']

class CategorySerializer(TagsSerializer):
    """
    Serializer for Tag mode.
    """
    class Meta:
        model = Category
        exclude = ['id']

class PostSerializer(serializers.ModelSerializer):
    """
    Serializer for the Post model.
    """
    author_username = serializers.CharField(source='author.username', read_only=True)
    category = serializers.StringRelatedField(read_only=True)
    tags = serializers.SlugRelatedField(
        many=True,
        read_only=True,
        slug_field='name'
    )
    published_data = serializers.DateTimeField(source='published', read_only=True)
    view_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Post
        fields = [
            'title',
            'slug',
            'content',
            'content_fa',
            'published_data',
            'status',
            'tags',
            'author_username',
            'category',
            # TODO: When I add an image , in API result I see 404 in final link. fix it.
            'cover_image',
            'summary',
            'view_count'
        ]
        read_only_fields = ['author_username']

class PostDetailSerializer(serializers.ModelSerializer):
    author_username = serializers.CharField(source='author.username', read_only=True)
    comments = CommentSerializer(many=True, read_only=True)
    tags = TagsSerializer(many=True, read_only=True)
    category = CategorySerializer(read_only=True)
    
    clear_cover = serializers.BooleanField(write_only=True, required=False)

    # Write‑only fields
    tags_input = serializers.ListField(child=serializers.CharField(), write_only=True, required=False)
    category_input = serializers.SlugRelatedField(
        slug_field='slug',
        queryset=Category.objects.all(),
        write_only=True,
        required=False
    )
    view_count = serializers.IntegerField(read_only=True)


    class Meta:
        model = Post
        fields = [
            'id', 'title','title_fa' ,'content','content_fa', 'slug', 'published', 'status',
            'tags', 'author_username', 'category', 'cover_image','clear_cover', 'comments',
            'tags_input', 'category_input', 'view_count',
        ]
        read_only_fields = ['author_username']

    def create(self, validated_data):
        tag_names = validated_data.pop('tags_input', [])
        category = validated_data.pop('category_input', None)   # single object or None
        validated_data.pop('clear_cover')
        post = super().create(validated_data)
        post.category = category   # set the foreign key directly
        post.save()
        self._assign_tags(post, tag_names)
        return post

    def update(self, instance, validated_data):
        tag_names = validated_data.pop('tags_input', None)
        category = validated_data.pop('category_input', None)
        clear_cover = validated_data.pop('clear_cover', False)
        
        new_cover = validated_data.get("cover_image", None)
        old_cover = instance.cover_image if instance.cover_image else None
        
        if (clear_cover or new_cover) and old_cover:
            old_cover.delete()
        
        if clear_cover:
            instance.cover_image = None
        
        instance = super().update(instance, validated_data)
        if category is not None:
            instance.category = category
            instance.save()
        if tag_names is not None:
            self._assign_tags(instance, tag_names)
        return instance

    def _assign_tags(self, post, tag_names):
        # Tags – always get or create (unchanged)
        if tag_names:
            tags = []
            for name in tag_names:
                tag, _ = Tag.objects.get_or_create(name=name.strip())
                tags.append(tag)
            post.tags.set(tags)
            
    def validate_cover_image(self, file):
        validator = BaseImageUploaderSerializer()
        return validator.validate_image(file)

class BaseImageUploaderSerializer(serializers.Serializer):
    image = serializers.ImageField(required=True)

    MAX_IMAGE_MB = 5242880 # Default is 5 MB, it's in kilobyte format (5 * 1024 * 1024)
    ALLOWED_FORMATS = {"JPEG", "JPG", "PNG", "WEBP"}

    def validate_image(self, file):
        # 1) size check
        if file.size > self.MAX_IMAGE_MB:
            raise serializers.ValidationError(f"Image must be ≤ {self.MAX_IMAGE_MB / 1024 / 1024} MB.")

        # 2) real image check + allowed formats
        # rewind is important because DRF may have already read the file pointer
        pos = file.tell()
        try:
            img = Image.open(file)
            img.verify()  # quick integrity check
        except UnidentifiedImageError:
            raise serializers.ValidationError("Upload must be a valid image.")
        finally:
            file.seek(pos)

        # reopen to read format (some storages require reopen)
        file.seek(0)
        try:
            img = Image.open(file)
            fmt = (img.format or "").upper()
        finally:
            file.seek(0)

        if fmt not in self.ALLOWED_FORMATS:
            allowed = ", ".join(sorted(self.ALLOWED_FORMATS))
            raise serializers.ValidationError(f"Allowed formats: {allowed}.")

        return file

class AvatarUploadSerializer(BaseImageUploaderSerializer):
    MAX_IMAGE_MB = 2097152 # 2 MB
    # ALLOWED_FORMATS same as parent

class CoverImageUploadSerializer(BaseImageUploaderSerializer):
    ...

class PostInilineImageUploadSerializer(BaseImageUploaderSerializer):
    MAX_IMAGE_MB = 8388608 # 8 MB
    # ALLOWED_FORMATS same as parent

class PostsImagesSerializer(serializers.ModelSerializer):
    image = serializers.ImageField(required=False, allow_null=True)

    class Meta:
        model = PostImages
        fields = '__all__'
        read_only_fields = ['uploaded_by']

    def create(self, validated_data):
        validated_data['uploaded_by'] = self.context['request'].user
        return super().create(validated_data)

    def validate_image(self, file):
        if file is None:
            return None
        validator = PostInilineImageUploadSerializer()
        return validator.validate_image(file)
