from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.tokens import RefreshToken

from branches.models import Branch
from branches.serializers import BranchBriefSerializer

from .models import User


class UserSerializer(serializers.ModelSerializer):
    branch = BranchBriefSerializer(read_only=True)
    full_name = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "first_name",
            "last_name",
            "full_name",
            "phone",
            "role",
            "branch",
            "is_active",
            "date_joined",
        ]
        read_only_fields = fields

    def get_full_name(self, obj):
        return obj.get_full_name() or obj.email


def tokens_for(user):
    refresh = RefreshToken.for_user(user)
    return {"refresh": str(refresh), "access": str(refresh.access_token)}


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8, style={"input_type": "password"})

    class Meta:
        model = User
        fields = ["email", "password", "first_name", "last_name", "phone"]
        extra_kwargs = {"first_name": {"required": True}, "last_name": {"required": False}}

    def validate_email(self, value):
        value = value.lower()
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return value

    def validate(self, attrs):
        validate_password(attrs["password"], user=User(email=attrs["email"], first_name=attrs.get("first_name", "")))
        return attrs

    def create(self, validated_data):
        # Self-registration always creates a customer; staff and admins are promoted by an admin.
        return User.objects.create_user(role=User.Role.CUSTOMER, **validated_data)

    def to_representation(self, instance):
        return {"user": UserSerializer(instance).data, "tokens": tokens_for(instance)}


class LoginSerializer(TokenObtainPairSerializer):
    """Adds role and name as token claims and returns the user alongside the tokens."""

    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token["role"] = user.role
        token["name"] = user.get_full_name() or user.email
        return token

    def validate(self, attrs):
        data = super().validate(attrs)
        return {"user": UserSerializer(self.user).data, "tokens": {"refresh": data["refresh"], "access": data["access"]}}


class AdminUserUpdateSerializer(serializers.ModelSerializer):
    branch = serializers.PrimaryKeyRelatedField(queryset=Branch.objects.all(), allow_null=True, required=False)

    class Meta:
        model = User
        fields = ["role", "branch", "is_active"]

    def validate(self, attrs):
        role = attrs.get("role", self.instance.role)
        branch = attrs.get("branch", self.instance.branch)
        if role == User.Role.STAFF and branch is None:
            raise serializers.ValidationError({"branch": "Branch staff must be assigned to a branch."})
        if role != User.Role.STAFF:
            attrs["branch"] = None
        if self.instance.pk == self.context["request"].user.pk:
            if role != User.Role.ADMIN:
                raise serializers.ValidationError({"role": "You can't remove your own admin role."})
            if attrs.get("is_active") is False:
                raise serializers.ValidationError({"is_active": "You can't deactivate your own account."})
        return attrs

    def to_representation(self, instance):
        return UserSerializer(instance).data
