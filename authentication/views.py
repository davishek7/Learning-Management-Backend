from django.shortcuts import get_object_or_404
from rest_framework import generics, viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.contrib.auth import get_user_model
from rest_framework.permissions import IsAuthenticated, AllowAny
from course import serializers
from .seializers import UserSerializer
from course.models import Course
from course.serializers import CourseListSerializer
from common.permissions import IsOwner


User = get_user_model()


class RegisterView(generics.CreateAPIView):
    serializer_class = UserSerializer
    permission_classes = [AllowAny]


class ProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user


class UserViewSets(viewsets.ModelViewSet):
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.is_superuser:
            return User.objects.all()
        return User.objects.filter(id=user.id)

    @action(detail=True, methods=["get"])
    def courses(self, request, pk=None):
        user = get_object_or_404(User, pk=pk)
        courses = Course.objects.select_related("owner").filter(
            enrollments__student=user
        )
        if user.is_superuser:
            courses = Course.objects.select_related("owner").filter(owner=user)
        serializer = CourseListSerializer(courses, many=True, context={"request": request})
        return Response(serializer.data, status=status.HTTP_200_OK)
