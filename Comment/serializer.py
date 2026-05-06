# Comment/serializers.py
from rest_framework import serializers
from Comment.models import CommentModel
from Authorization.models import CustomAuthenticationUser
from Posts.models import Post

class ReplySerializer(serializers.ModelSerializer):
    author_username = serializers.CharField(source='author.username', read_only=True)
    edited = serializers.BooleanField(read_only=True)
    approved = serializers.BooleanField(source='is_approved', read_only=True)
    post_slug = serializers.CharField(source = 'post.slug' , read_only = True)

    class Meta:
        model = CommentModel
        fields = [
            'id', 'content', 'author_username', 'created_at', 'updated_at',
            'edited', 'approved', 'post_slug'
        ]

class CommentSerializer(serializers.ModelSerializer):
    author_username = serializers.CharField(source='author.username', read_only=True)
    post_slug = serializers.CharField(source='post.slug', read_only=True)
    approved = serializers.BooleanField(source='is_approved', read_only=True)
    edited = serializers.BooleanField(read_only=True)
    parent_id = serializers.IntegerField(write_only=True, required=False)
    likes_count = serializers.SerializerMethodField()
    is_liked = serializers.SerializerMethodField()

    replies = serializers.SerializerMethodField()

    class Meta:
        model = CommentModel
        fields = [
            'id', 'content', 'author_username', 'created_at', 'updated_at',
            'post_slug', 'approved', 'edited', 'parent_id', 'replies','likes_count', 'is_liked'
        ]

    def get_replies(self, obj):
        # Only include approved replies
        qs = obj.replies.filter(is_approved=True)
        # Use the same serializer class – this makes it recursive
        return CommentSerializer(qs, many=True, context=self.context).data

    def create(self, validated_data):
        parent_id = validated_data.pop('parent_id', None)
        validated_data['post'] = Post.objects.get(slug=validated_data['post'])
        validated_data['author'] = CustomAuthenticationUser.objects.get(id=validated_data['author'])
        if parent_id:
            validated_data['parent'] = CommentModel.objects.get(pk=parent_id)
        return CommentModel.objects.create(**validated_data)

    def get_likes_count(self, obj):
        return obj.likes.count()

    def get_is_liked(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return obj.likes.filter(user=request.user).exists()
        return False
        
class UpdateCommentSerializer(serializers.ModelSerializer):
    class Meta:
        model = CommentModel
        fields = ['content']
        
    def update(self, instance, validated_data):
        instance.content = validated_data['content']
        instance.edited = True   # ← this marks the comment as genuinely edited
        instance.save()
        return instance