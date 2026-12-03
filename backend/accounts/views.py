from audit import services as audit_services
from audit.models import JournalAudit
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from . import services
from .serializers import (
    ChallengeSerializer,
    LoginSerializer,
    LogoutRequestSerializer,
    TokenPairSerializer,
    UserSerializer,
    VerifyOTPSerializer,
)

_ERROR_STATUS = {
    services.InvalidCredentials: status.HTTP_401_UNAUTHORIZED,
    services.AccountDisabled: status.HTTP_403_FORBIDDEN,
    services.NotEnrolled: status.HTTP_403_FORBIDDEN,
    services.ChallengeExpired: status.HTTP_400_BAD_REQUEST,
    services.InvalidOTP: status.HTTP_400_BAD_REQUEST,
    services.TooManyAttempts: status.HTTP_429_TOO_MANY_REQUESTS,
}

_ERROR_MESSAGES = {
    services.InvalidCredentials: "Identifiants invalides.",
    services.AccountDisabled: "Ce compte est désactivé.",
    services.NotEnrolled: "Un enrôlement 2FA est requis pour ce compte.",
    services.ChallengeExpired: "Défi 2FA expiré ou invalide.",
    services.InvalidOTP: "Code de vérification invalide.",
    services.TooManyAttempts: "Trop de tentatives. Réessayez plus tard.",
}


class LoginView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(request=LoginSerializer, responses={200: ChallengeSerializer})
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            challenge, expires_in = services.start_login(
                serializer.validated_data["username"],
                serializer.validated_data["password"],
                request=request,
            )
        except services.TwoFactorError as exc:
            audit_services.enregistrer(
                action=JournalAudit.Action.ECHEC_CONNEXION,
                metadonnees={
                    "username": serializer.validated_data["username"],
                    "motif": exc.__class__.__name__,
                    "canal": "api",
                },
                request=request,
            )
            return Response(
                {"detail": _ERROR_MESSAGES.get(exc.__class__, "Échec de la connexion.")},
                status=_ERROR_STATUS.get(
                    exc.__class__, status.HTTP_400_BAD_REQUEST
                ),
            )
        return Response(
            {
                "challenge": challenge,
                "expires_in": expires_in,
                "otp_required": True,
            }
        )


class VerifyOTPView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        request=VerifyOTPSerializer,
        responses={200: TokenPairSerializer},
    )
    def post(self, request):
        serializer = VerifyOTPSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            user = services.complete_login(
                serializer.validated_data["challenge"],
                serializer.validated_data["otp"],
            )
        except services.TwoFactorError as exc:
            audit_services.enregistrer(
                action=JournalAudit.Action.ECHEC_CONNEXION,
                metadonnees={
                    "motif": exc.__class__.__name__,
                    "canal": "api",
                },
                request=request,
            )
            return Response(
                {"detail": _ERROR_MESSAGES.get(exc.__class__, "Vérification échouée.")},
                status=_ERROR_STATUS.get(
                    exc.__class__, status.HTTP_400_BAD_REQUEST
                ),
            )

        audit_services.enregistrer(
            action=JournalAudit.Action.CONNEXION,
            auteur=user,
            metadonnees={"canal": "api"},
            request=request,
        )
        refresh = RefreshToken.for_user(user)
        return Response(
            {
                "access": str(refresh.access_token),
                "refresh": str(refresh),
                "user": UserSerializer(user).data,
            },
            status=status.HTTP_200_OK,
        )


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(request=LogoutRequestSerializer, responses={205: None})
    def post(self, request):
        token = request.data.get("refresh")
        if not token:
            return Response(
                {"detail": "Le jeton de renouvellement est requis."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            RefreshToken(token).blacklist()
        except TokenError:
            return Response(
                {"detail": "Jeton de renouvellement invalide."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        audit_services.enregistrer(
            action=JournalAudit.Action.DECONNEXION,
            auteur=request.user,
            metadonnees={"canal": "api"},
            request=request,
        )
        return Response(status=status.HTTP_205_RESET_CONTENT)


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(responses={200: UserSerializer})
    def get(self, request):
        return Response(UserSerializer(request.user).data)
