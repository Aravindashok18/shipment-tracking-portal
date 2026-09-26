from rest_framework import generics

from accounts.permissions import IsAdmin, IsAdminOrReadOnly

from .models import Branch
from .serializers import BranchSerializer


class BranchListCreateView(generics.ListCreateAPIView):
    """GET: any signed-in user (needed for the booking form). POST: admins only."""

    serializer_class = BranchSerializer
    permission_classes = [IsAdminOrReadOnly]
    pagination_class = None

    def get_queryset(self):
        queryset = Branch.objects.all()
        if not self.request.user.is_admin:
            queryset = queryset.filter(is_active=True)
        return queryset


class BranchUpdateView(generics.UpdateAPIView):
    queryset = Branch.objects.all()
    serializer_class = BranchSerializer
    permission_classes = [IsAdmin]
    http_method_names = ["patch"]
