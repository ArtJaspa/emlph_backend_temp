# serializers.py
from djoser.serializers import UserCreateSerializer,UserSerializer
from accounts.models import User
from rest_framework.serializers import ModelSerializer, DateTimeField, ImageField

class PrefixedImageField(ImageField):
    def to_representation(self, value):
        if not value:
            return None
        return f"api/media/{value.name}"

class UserCreateSerializer(UserCreateSerializer):
    class Meta:
        model = User
        fields = ('id', 'email', 'password', 'first_name', 'last_name', 'occupation', 'company','is_staff','is_superuser')

    def create(self, validated_data):
        occupation = validated_data.pop('occupation', None)
        company = validated_data.pop('company', None)

        user = super().create(validated_data)
        user.occupation = occupation
        user.company = company
        user.save()

        return user

class UserSerializer(UserSerializer):
    last_login = DateTimeField(
    format="%B %d, %Y %I:%M:%S %p",  # Full month name
    required=False
)
    profile_image = PrefixedImageField(read_only=True)
    class Meta:
        model = User
        fields = ('id', 'email', 'first_name', 'last_name', 'occupation', 'company','is_active','is_staff','is_superuser','last_login','profile_image')
        ref_name = 'AccountsUserSerializer'



class CurrentUserSerializer(ModelSerializer):
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email','is_superuser','is_staff']

class EditProfileSerializer(ModelSerializer):
    class Meta:
        model = User
        fields = ["profile_image","first_name","last_name", "occupation", "company"]
