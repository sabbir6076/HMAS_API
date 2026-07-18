from django.contrib.auth import get_user_model
from rest_framework import filters, generics, status, viewsets
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from .models import Appointment, Bill, Doctor
from .permissions import IsAdmin, IsOwnerOrAdmin, IsPatient
from .serializers import (
    AppointmentSerializer,
    BillSerializer,
    DoctorSerializer,
    EmailTokenObtainPairSerializer,
    ForgotPasswordSerializer,
    ProfileSerializer,
    ResetPasswordSerializer,
    UserSerializer,
)

User = get_user_model()


class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [AllowAny]


class LoginView(TokenObtainPairView):
    serializer_class = EmailTokenObtainPairSerializer


class RefreshTokenView(TokenRefreshView):
    pass


class ForgotPasswordView(generics.GenericAPIView):
    serializer_class = ForgotPasswordSerializer
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({'detail': 'Password reset token generated.'}, status=status.HTTP_200_OK)


class ResetPasswordView(generics.GenericAPIView):
    serializer_class = ResetPasswordSerializer
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({'detail': 'Password reset successful.'}, status=status.HTTP_200_OK)


class ProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = ProfileSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user


class DoctorViewSet(viewsets.ModelViewSet):
    queryset = Doctor.objects.all()
    serializer_class = DoctorSerializer
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['name', 'department', 'specialization']
    ordering_fields = ['visiting_fee', 'name']
    ordering = ['name']

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            permission_classes = [IsAdmin]
        else:
            permission_classes = [AllowAny]
        return [permission() for permission in permission_classes]

    def filter_queryset(self, queryset):
        queryset = super().filter_queryset(queryset)
        department = self.request.query_params.get('department')
        if department:
            queryset = queryset.filter(department__iexact=department)
        return queryset


class AppointmentViewSet(viewsets.ModelViewSet):
    queryset = Appointment.objects.select_related('patient', 'doctor').all()
    serializer_class = AppointmentSerializer
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['patient__full_name', 'doctor__name']
    ordering_fields = ['appointment_date', 'appointment_time', 'status']
    ordering = ['appointment_date']

    def get_queryset(self):
        user = self.request.user
        if not user.is_authenticated:
            return Appointment.objects.none()
        if user.role == 'admin':
            return self.queryset
        if user.role == 'doctor':
            return self.queryset.filter(doctor__id=user.id)
        return self.queryset.filter(patient=user)

    def get_permissions(self):
        if self.action in ['create']:
            permission_classes = [IsAuthenticated, IsPatient]
        elif self.action in ['list', 'retrieve']:
            permission_classes = [IsAuthenticated]
        else:
            permission_classes = [IsAuthenticated, IsOwnerOrAdmin]
        return [permission() for permission in permission_classes]

    def filter_queryset(self, queryset):
        queryset = super().filter_queryset(queryset)
        status_filter = self.request.query_params.get('status')
        doctor_filter = self.request.query_params.get('doctor')
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        if doctor_filter:
            queryset = queryset.filter(doctor_id=doctor_filter)
        return queryset


class BillViewSet(viewsets.ModelViewSet):
    queryset = Bill.objects.select_related('patient', 'doctor', 'appointment').all()
    serializer_class = BillSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if not user.is_authenticated:
            return Bill.objects.none()
        if user.role == 'admin':
            return self.queryset
        return self.queryset.filter(patient=user)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def dashboard_summary(request):
    total_patients = User.objects.filter(role='patient').count()
    total_doctors = Doctor.objects.count()
    total_appointments = Appointment.objects.count()
    pending_appointments = Appointment.objects.filter(status='Pending').count()
    completed_appointments = Appointment.objects.filter(status='Completed').count()
    return Response({
        'total_patients': total_patients,
        'total_doctors': total_doctors,
        'total_appointments': total_appointments,
        'pending_appointments': pending_appointments,
        'completed_appointments': completed_appointments,
    })
