from rest_framework import generics
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny
from rest_framework_simplejwt.views import TokenObtainPairView

from .models import User
from .permissions import IsAdmin
from .serializers import AdminUserUpdateSerializer, LoginSerializer, RegisterSerializer, UserSerializer


class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]
    authentication_classes = []


class LoginView(TokenObtainPairView):
    serializer_class = LoginSerializer


class MeView(generics.RetrieveAPIView):
    serializer_class = UserSerializer

    def get_object(self):
        return self.request.user


class UserPagination(PageNumberPagination):
    page_size = 25
    page_size_query_param = "page_size"
    max_page_size = 100


class UserListView(generics.ListAPIView):
    serializer_class = UserSerializer
    permission_classes = [IsAdmin]
    pagination_class = UserPagination

    def get_queryset(self):
        queryset = User.objects.select_related("branch").order_by("role", "email")
        role = self.request.query_params.get("role")
        if role:
            queryset = queryset.filter(role=role.upper())
        search = self.request.query_params.get("search")
        if search:
            queryset = queryset.filter(email__icontains=search.strip())
        return queryset


class UserUpdateView(generics.UpdateAPIView):
    queryset = User.objects.select_related("branch")
    serializer_class = AdminUserUpdateSerializer
    permission_classes = [IsAdmin]
    http_method_names = ["patch"]
