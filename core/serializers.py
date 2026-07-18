from decimal import Decimal

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .models import Appointment, Bill, Doctor

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)
    password_confirm = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ('id', 'full_name', 'email', 'phone_number', 'address', 'role', 'password', 'password_confirm')
        read_only_fields = ('id', 'role')

    def validate(self, attrs):
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError({'password_confirm': 'Passwords do not match.'})
        if User.objects.filter(email=attrs['email']).exists():
            raise serializers.ValidationError({'email': 'Email must be unique.'})
        if User.objects.filter(phone_number=attrs['phone_number']).exists():
            raise serializers.ValidationError({'phone_number': 'Phone number must be unique.'})
        return attrs

    def create(self, validated_data):
        validated_data.pop('password_confirm')
        password = validated_data.pop('password')
        user = User.objects.create(**validated_data, role='patient')
        user.set_password(password)
        user.save()
        return user


class EmailTokenObtainPairSerializer(TokenObtainPairSerializer):
    username_field = 'email'

    def validate(self, attrs):
        data = super().validate(attrs)
        data['user'] = UserSerializer(self.user).data
        return data


class ProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('id', 'full_name', 'email', 'phone_number', 'address', 'role')
        read_only_fields = ('id', 'role')

    def validate_email(self, value):
        user = self.instance
        if User.objects.filter(email=value).exclude(pk=user.pk).exists():
            raise serializers.ValidationError('Email must be unique.')
        return value

    def validate_phone_number(self, value):
        user = self.instance
        if User.objects.filter(phone_number=value).exclude(pk=user.pk).exists():
            raise serializers.ValidationError('Phone number must be unique.')
        return value


class ForgotPasswordSerializer(serializers.Serializer):
    email = serializers.EmailField()

    def validate_email(self, value):
        if not User.objects.filter(email=value).exists():
            raise serializers.ValidationError('No account exists with this email.')
        return value

    def save(self):
        user = User.objects.get(email=self.validated_data['email'])
        token = User.objects.make_random_password(length=32)
        user.reset_token = token
        user.reset_token_expiry = timezone.now() + timezone.timedelta(minutes=15)
        user.save(update_fields=['reset_token', 'reset_token_expiry'])
        return token


class ResetPasswordSerializer(serializers.Serializer):
    email = serializers.EmailField()
    token = serializers.CharField()
    password = serializers.CharField(write_only=True)
    password_confirm = serializers.CharField(write_only=True)

    def validate(self, attrs):
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError({'password_confirm': 'Passwords do not match.'})

        try:
            user = User.objects.get(email=attrs['email'])
        except User.DoesNotExist:
            raise serializers.ValidationError({'email': 'No account exists with this email.'})

        if user.reset_token != attrs['token']:
            raise serializers.ValidationError({'token': 'Invalid reset token.'})
        if user.reset_token_expiry is None or timezone.now() > user.reset_token_expiry:
            raise serializers.ValidationError({'token': 'Reset token has expired.'})
        attrs['user'] = user
        return attrs

    def save(self):
        user = self.validated_data['user']
        user.set_password(self.validated_data['password'])
        user.reset_token = None
        user.reset_token_expiry = None
        user.save(update_fields=['password', 'reset_token', 'reset_token_expiry'])


class DoctorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Doctor
        fields = ('id', 'name', 'department', 'specialization', 'visiting_fee')

    def validate_visiting_fee(self, value):
        if value < 0:
            raise serializers.ValidationError('Visiting fee cannot be negative.')
        return value


class AppointmentSerializer(serializers.ModelSerializer):
    patient = serializers.PrimaryKeyRelatedField(read_only=True)
    doctor = serializers.PrimaryKeyRelatedField(queryset=Doctor.objects.all())

    class Meta:
        model = Appointment
        fields = ('id', 'patient', 'doctor', 'appointment_date', 'appointment_time', 'status', 'created_at')
        read_only_fields = ('id', 'patient', 'created_at')

    def validate_appointment_date(self, value):
        if value < timezone.now().date():
            raise serializers.ValidationError('Appointment date cannot be in the past.')
        return value

    def create(self, validated_data):
        validated_data['patient'] = self.context['request'].user
        return super().create(validated_data)


class BillSerializer(serializers.ModelSerializer):
    appointment = serializers.PrimaryKeyRelatedField(queryset=Appointment.objects.all())
    consultation_fee = serializers.DecimalField(max_digits=8, decimal_places=2, required=False, default=Decimal('0.00'))
    discount = serializers.DecimalField(max_digits=8, decimal_places=2, required=False, default=Decimal('0.00'))

    class Meta:
        model = Bill
        fields = ('id', 'patient', 'doctor', 'appointment', 'consultation_fee', 'discount', 'total_amount', 'created_at')
        read_only_fields = ('id', 'patient', 'doctor', 'total_amount', 'created_at')

    def validate(self, attrs):
        appointment = attrs.get('appointment')
        if appointment is None:
            raise serializers.ValidationError({'appointment': 'Appointment is required.'})
        if appointment.status != 'Completed':
            raise serializers.ValidationError({'appointment': 'Only completed appointments can have bills.'})
        consultation_fee = attrs.get('consultation_fee', Decimal('0.00'))
        discount = attrs.get('discount', Decimal('0.00'))
        if discount > consultation_fee:
            raise serializers.ValidationError({'discount': 'Discount cannot be greater than consultation fee.'})
        return attrs

    def create(self, validated_data):
        appointment = validated_data['appointment']
        consultation_fee = validated_data.get('consultation_fee', appointment.doctor.visiting_fee)
        discount = validated_data.get('discount', Decimal('0.00'))
        total_amount = consultation_fee - discount
        return Bill.objects.create(
            patient=appointment.patient,
            doctor=appointment.doctor,
            appointment=appointment,
            consultation_fee=consultation_fee,
            discount=discount,
            total_amount=total_amount,
        )
