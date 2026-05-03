# Comment/serializers.py
from rest_framework import serializers
from Comment.models import CommentModel
from Authorization.models import CustomAuthenticationUser
from Posts.models import Post

class CommentSerializer(serializers.ModelSerializer):
    # Display the author's username instead of their ID (also displaying post slug instead post id).
    author_username = serializers.CharField(source='author.username', read_only=True)
    post_slug = serializers.CharField(source = 'post.slug' , read_only = True)
    approved = serializers.BooleanField(source='is_approved' , read_only = True)

    class Meta:
        model = CommentModel
        fields = [
            'id',
            'content',
            'author_username',
            'created_at',
            'updated_at',
            'post_slug',
            'approved',
            'edited'
        ]

    def create(self, validated_data):
        """
        Create and return a new `CommentModel` instance, given the validated data.
        """
        validated_data['post'] = Post.objects.get(slug=validated_data['post'])
        validated_data['author'] = CustomAuthenticationUser.objects.get(id=validated_data['author'])
        return CommentModel.objects.create(**validated_data)
        
class UpdateCommentSerializer(serializers.ModelSerializer):
    class Meta:
        model = CommentModel
        fields = ['content']
        
    def update(self, instance, validated_data):
        instance.content = validated_data['content']
        instance.edited = True   # ← this marks the comment as genuinely edited
        instance.save()
        return instance