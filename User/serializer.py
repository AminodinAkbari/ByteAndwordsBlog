from Authorization.models import CustomAuthenticationUser
from rest_framework import serializers
from django.contrib.auth.password_validation import validate_password


class UsersListingSerializer(serializers.ModelSerializer):
    """
    This serializer using when we want list all users.
    """
    # avatar_url = serializers.CharField(source='avatar')
    class Meta:
        model = CustomAuthenticationUser
        fields = [
           'id',
           'username',
           'avatar',
           'bio',
           'is_staff',
           'is_active',
           'last_login',
           'date_joined'
        ]
        read_only_fields = ['id' , 'date_joined' , 'last_login' , 'is_staff' , 'is_active' , 'email']

class UserRegistrationSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(required=True)
    password = serializers.CharField(write_only=True, required=True, validators=[validate_password])
    password2 = serializers.CharField(write_only=True, required=True)

    class Meta:
        model = CustomAuthenticationUser
        fields = ('username', 'email', 'password', 'password2')

    def validate_email(self, value):
        if CustomAuthenticationUser.objects.filter(email=value).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return value

    def validate(self, data):
        if data['password'] != data['password2']:
            raise serializers.ValidationError({"password": "Passwords do not match."})
        return data

    def create(self, validated_data):
        validated_data.pop('password2')
        user = CustomAuthenticationUser.objects.create_user(**validated_data)
        return user

class PublicUserSerializer(serializers.ModelSerializer):
    comments_count = serializers.SerializerMethodField()

    class Meta:
        model = CustomAuthenticationUser
        fields = ['username', 'avatar', 'bio', 'date_joined', 'comments_count']
        read_only_fields = fields
        
    def get_comments_count(self, obj):
        return obj.commentmodel_set.filter(is_approved=True).count()