from django.shortcuts import get_object_or_404
from django.db.models import Count
from rest_framework import viewsets, status, generics
from rest_framework.response import Response
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated, AllowAny, IsAdminUser
from .models import Category, Course, Module, Lesson, Enrollment, LessonProgress, Quiz
from .serializers import (
    CourseListSerializer,
    CourseDetailSerializer,
    ModuleSerializer,
    LessonSerializer,
    CategorySerializer,
    EnrollmentSerializer,
    QuizSerializer,
    QuizSubmissionSerializer,
    QuizSubmissionResultSerializer
)
from common.permissions import IsAdminOrReadOnly, LessonPermission
from django.contrib.auth import get_user_model
from authentication.seializers import UserSerializer


User = get_user_model()

"""
ViewSets and actions for Courses
"""


class CourseViewSets(viewsets.ModelViewSet):
    queryset = (
        Course.objects.select_related("owner")
        .prefetch_related("enrollments__student")
        .filter(status=True).order_by("-created_at")
    )

    def get_permissions(self):
        if self.action in ["list", "retrieve", "featured", "by_category", "by_tags", "students"]:
            permission_classes = [AllowAny]         # public
        elif self.action in ["create", "update", "partial_update", "destroy",]:
            permission_classes = [IsAdminUser]      # admin-only
        elif self.action in ["enroll", "unenroll"]:
            permission_classes = [IsAuthenticated]  # must be logged in
        else:
            permission_classes = [IsAuthenticated]  # fallback
        return [permission() for permission in permission_classes]

    def get_serializer_class(self):
        if self.action in ["list", "featured", "by_category", "by_tags"] :
            return CourseListSerializer
        return CourseDetailSerializer

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)

    @action(detail=True, methods=["post"])
    def enroll(self, request, pk=None):
        course = self.get_object()
        enrollment, created = Enrollment.objects.get_or_create(
            course=course, student=request.user
        )
        if not created:
            return Response({"message": "Already enrolled"}, status=status.HTTP_200_OK)
        serializer = EnrollmentSerializer(enrollment)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def unenroll(self, request, pk=None):
        course = self.get_object()
        deleted, _ = Enrollment.objects.filter(
            student=request.user, course=course
        ).delete()
        if deleted:
            return Response(
                {"message": "Unenrolled successfully"}, status=status.HTTP_200_OK
            )
        return Response({"message": "Not enrolled"}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=["get"])
    def students(self, request, pk=None):
        if not request.user.is_superuser:
            return Response(
                {"detail": "Not authorized"}, status=status.HTTP_403_FORBIDDEN
            )

        course = get_object_or_404(Course, pk=pk)
        students = User.objects.filter(enrollments__course=course)
        serializers = UserSerializer(students, many=True)
        return Response(serializers.data, status=status.HTTP_200_OK)
    
    @action(detail=False, methods=["get"], url_path="by-category")
    def by_category(self, request):
        category = request.query_params.get("category")
        courses = self.get_queryset()
        categorized_courses = courses.filter(category__name__iexact = category)
        serializer = self.get_serializer(categorized_courses, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @action(
        detail=False, methods=["get"], url_path="by-tags"
    )
    def by_tags(self, request):
        tags = request.query_params.get("tags")
        if not tags:
            return Response({"error": "tags query parameter is required"}, status=400)

        # Split tags by comma
        tag_list = [t.strip() for t in tags.split(",") if t.strip()]

        if not tag_list:
            return Response({"error": "No valid tags provided"}, status=400)

        # Filter: course must have *all* tags
        courses = self.get_queryset()
        for tag in tag_list:
            courses = courses.filter(tags__name__iexact=tag)

        serializer = self.get_serializer(courses.distinct(), many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)
    
    @action(detail=False, methods=["get"])
    def featured(self, request):
        featured_courses = (
        Course.objects.annotate(enroll_count=Count("enrollments"))
        .order_by("-enroll_count")[:6]
        )
        serializer = self.get_serializer(featured_courses, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


"""
ViewSets for Modules
"""


class ModuleViewSets(viewsets.ModelViewSet):
    serializer_class = ModuleSerializer

    def get_permissions(self):
        if self.action in ["list", "retrieve"]:
            permission_classes = [AllowAny]         # public
        elif self.action in ["create", "update", "partial_update", "destroy"]:
            permission_classes = [IsAdminUser]      # admin-only
        else:
            permission_classes = [IsAuthenticated]  # fallback
        return [permission() for permission in permission_classes]

    def get_queryset(self):
        return Module.objects.filter(
            course_id=self.kwargs["course_pk"], status=True
        ).order_by("order")

    def perform_create(self, serializer):
        return serializer.save(course_id=self.kwargs["course_pk"])


"""
ViewSets for Lessons
"""


class LessonViewSets(viewsets.ModelViewSet):
    serializer_class = LessonSerializer

    def get_permissions(self):
        if self.action in ["list", "retrieve"]:
            permission_classes = [AllowAny]         # public
        elif self.action in ["create", "update", "partial_update", "destroy"]:
            permission_classes = [IsAdminUser]      # admin-only
        else:
            permission_classes = [IsAuthenticated]  # fallback
        return [permission() for permission in permission_classes]

    def get_queryset(self):
        return Lesson.objects.filter(
            module_id=self.kwargs["module_pk"], status=True
        ).order_by("order")

    def perform_create(self, serializer):
        return serializer.save(module_id=self.kwargs["module_pk"])
    
    @action(detail=True, methods=["post"], url_path="mark-complete")
    def mark_complete(self, request):
        lesson = self.get_object()
        user = request.user

        _, created = LessonProgress.objects.get_or_create(student=user, lesson=lesson)
        
        if created:
            return Response({"message": "Lesson marked as complete"}, status=status.HTTP_201_CREATED)
        return Response({"message": "Already completed"}, status=status.HTTP_200_OK)
    

class QuizViewSets(viewsets.ModelViewSet):
    serializer_class = QuizSerializer
    
    def get_permissions(self):
        if self.action in ["list", "retrieve"]:
            permission_classes = [AllowAny]         # public
        elif self.action in ["create", "update", "partial_update", "destroy"]:
            permission_classes = [IsAdminUser]      # admin-only
        else:
            permission_classes = [IsAuthenticated]  # fallback
        return [permission() for permission in permission_classes]

    def get_queryset(self):
        return Quiz.objects.filter(module_id=self.kwargs["module_pk"], status=True).prefetch_related("questions__options")


class QuizSubmitView(generics.GenericAPIView):
    serializer_class = QuizSubmissionSerializer
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        quiz = Quiz.objects.get(pk=pk)
        serializer = self.get_serializer(data=request.data, context={"request": request, "quiz": quiz})
        serializer.is_valid(raise_exception=True)
        submission = serializer.save()
        return Response(
            QuizSubmissionResultSerializer(submission).data,
            status=status.HTTP_201_CREATED
        )
    

class CategoryViewSets(viewsets.ModelViewSet):
    serializer_class = CategorySerializer

    def get_permissions(self):
        if self.action in ["list", "retrieve"]:
            permission_classes = [AllowAny]         # public
        elif self.action in ["create", "update", "partial_update", "destroy"]:
            permission_classes = [IsAdminUser]      # admin-only
        else:
            permission_classes = [IsAuthenticated]  # fallback
        return [permission() for permission in permission_classes]

    def get_queryset(self):
        return Category.objects.filter(status=True)