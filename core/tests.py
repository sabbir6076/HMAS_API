from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Doctor, User


class AuthApiTests(APITestCase):
    def test_register_patient_creates_user(self):
        response = self.client.post(
            reverse('register'),
            {
                'full_name': 'John Doe',
                'email': 'john@example.com',
                'phone_number': '01700000000',
                'address': 'Dhaka',
                'password': 'StrongPass123',
                'password_confirm': 'StrongPass123',
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(User.objects.count(), 1)
        self.assertEqual(User.objects.get().role, 'patient')

    def test_doctor_list_is_public(self):
        response = self.client.get(reverse('doctor-list'))
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_doctor_list_can_be_filtered_by_department(self):
        Doctor.objects.create(name='Dr. Rahman', department='Cardiology', specialization='Heart', visiting_fee=1000)
        Doctor.objects.create(name='Dr. Karim', department='Neurology', specialization='Brain', visiting_fee=1500)

        response = self.client.get(reverse('doctor-list'), {'department': 'Cardiology'})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['results'][0]['department'], 'Cardiology')
