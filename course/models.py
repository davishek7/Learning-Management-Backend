from django.db import models
from common.models import TimeStampModel
from django.conf import settings

# Create your models here.


class Tag(TimeStampModel):
    name = models.CharField(max_length=50, unique=True)

    def __str__(self):
        return self.name


class Category(TimeStampModel):
    name = models.CharField(max_length=255, unique=True)

    class Meta:
        verbose_name_plural = "categories"

    def __str__(self):
        return self.name


class Course(TimeStampModel):
    category = models.ForeignKey(Category, related_name="courses", on_delete=models.CASCADE, blank=True, null=True)
    title = models.CharField(max_length=255, blank=True, null=True)
    description = models.TextField(blank=True, null=True)
    thumbnail = models.ImageField(upload_to="course_thumbnails", blank=True, null=True)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="courses"
    )
    tags = models.ManyToManyField(Tag, related_name="courses", blank=True)

    def __str__(self):
        return f"{self.title}"


class Module(TimeStampModel):
    title = models.CharField(max_length=255, blank=True, null=True)
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="modules")
    order = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f"{self.course.title} - {self.title}"


class Lesson(TimeStampModel):
    title = models.CharField(max_length=255, blank=True, null=True)
    module = models.ForeignKey(Module, on_delete=models.CASCADE, related_name="lessons")
    content = models.TextField(blank=True, null=True)
    order = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f"{self.module.course.title} - {self.module.title} - {self.title}"
    

class Quiz(TimeStampModel):
    module = models.OneToOneField(Module, related_name="quiz", on_delete=models.CASCADE)
    title = models.CharField(max_length=255, blank=True, null=True)

    class Meta:
        verbose_name_plural = "quizzes"

    def __str__(self):
        return self.title
    

class Question(TimeStampModel):
    quiz = models.ForeignKey(Quiz, related_name="questions", on_delete=models.CASCADE)
    title = models.CharField(max_length=255, blank=True, null=True)

    def __str__(self):
        return f"{self.quiz} - {self.title}"
    

class Option(TimeStampModel):
    question = models.ForeignKey(Question, related_name="options", on_delete=models.CASCADE)
    title = models.CharField(max_length=255, blank=True, null=True)
    is_correct = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.question} - {self.title} - {self.is_correct}"
    

class QuizSubmission(TimeStampModel):
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="quiz_submissions")
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name="submissions")
    score = models.FloatField(default=0)
    passed = models.BooleanField(default=False)

    class Meta:
        unique_together = ("student", "quiz")

    def __str__(self):
        return f"{self.student}'s {self.quiz} submission"
    

class Answer(TimeStampModel):
    submission = models.ForeignKey(QuizSubmission, related_name="answers", on_delete=models.CASCADE)
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    selected_option = models.ForeignKey(Option, on_delete=models.CASCADE)

    def __str__(self):
        return f"{self.submission.quiz}'s Answers"


class Enrollment(TimeStampModel):
    course = models.ForeignKey(
        Course, on_delete=models.CASCADE, related_name="enrollments"
    )
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="enrollments"
    )

    class Meta:
        unique_together = ("course", "student")

    def __str__(self):
        return f"{self.course.title} enrollment for {self.student.username}"
    

class ModuleCompletion(TimeStampModel):
    student = models.ForeignKey(settings.AUTH_USER_MODEL, related_name="completed_modules" , on_delete=models.CASCADE)
    module = models.ForeignKey(Module, related_name="module_completions", on_delete=models.CASCADE)

    class Meta:
        unique_together = ("student", "module")


class LessonProgress(TimeStampModel):
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="completed_lessons",
    )
    lesson = models.ForeignKey(
        Lesson, on_delete=models.CASCADE, related_name="lesson_completions"
    )

    class Meta:
        unique_together = ("student", "lesson")
        verbose_name_plural = "lesson_progresses"

    def __str__(self):
        return f"{self.student}'s progress for lesson: {self.lesson}"