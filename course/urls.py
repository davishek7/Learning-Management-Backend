from django.urls import path
from rest_framework_nested import routers
from rest_framework.routers import SimpleRouter
from .views import CourseViewSets, ModuleViewSets, LessonViewSets, QuizViewSets, QuizSubmitView, CategoryViewSets

app_name = "course"

router = routers.SimpleRouter()
router.register(r"", CourseViewSets, basename="course")

course_router = routers.NestedSimpleRouter(router, r"", lookup="course")
course_router.register(r"modules", ModuleViewSets, basename="course-modules")

module_router = routers.NestedSimpleRouter(course_router, r"modules", lookup="module")
module_router.register(r"lessons", LessonViewSets, basename="module-lessons")
module_router.register(r"quiz", QuizViewSets, basename="module-quiz")

category_router = SimpleRouter()
category_router.register(r"categories", CategoryViewSets, basename="category")

urlpatterns = [
    path("quiz/<uuid:pk>/submit", QuizSubmitView.as_view(), name="quiz-submit")
] + category_router.urls

urlpatterns += router.urls + course_router.urls + module_router.urls 