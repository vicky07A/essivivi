from rest_framework import serializers

from .models import Agent, Client, User


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(
        style={"input_type": "password"},
        trim_whitespace=False,
    )


class VerifyOTPSerializer(serializers.Serializer):
    challenge = serializers.CharField()
    otp = serializers.CharField()


class ChallengeSerializer(serializers.Serializer):
    challenge = serializers.CharField()
    expires_in = serializers.IntegerField()
    otp_required = serializers.BooleanField()


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "first_name",
            "last_name",
            "email",
            "role",
            "is_active",
        ]
        read_only_fields = fields


class TokenPairSerializer(serializers.Serializer):
    access = serializers.CharField()
    refresh = serializers.CharField()
    user = UserSerializer()


class LogoutRequestSerializer(serializers.Serializer):
    refresh = serializers.CharField()


class ClientSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)

    class Meta:
        model = Client
        fields = ["id", "user", "raison_sociale", "telephone", "adresse"]


class AgentSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)

    class Meta:
        model = Agent
        fields = ["id", "user", "matricule"]
