# serializers.py
from djoser.serializers import UserCreateSerializer,UserSerializer
from accounts.models import User
from rest_framework.serializers import ModelSerializer

class UserCreateSerializer(UserCreateSerializer):
    class Meta:
        model = User
        fields = ('id', 'email', 'password', 'first_name', 'last_name', 'occupation', 'company')

    def create(self, validated_data):
        occupation = validated_data.pop('occupation', None)
        company = validated_data.pop('company', None)

        user = super().create(validated_data)
        user.occupation = occupation
        user.company = company
        user.save()

        return user

class UserSerializer(UserSerializer):
    class Meta:
        model = User
        fields = ('id', 'email', 'first_name', 'last_name', 'occupation', 'company','is_active')


class CurrentUserSerializer(ModelSerializer):
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email']
