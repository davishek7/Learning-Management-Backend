from rest_framework import serializers
from .models import Category, Course, LessonProgress, Module, Lesson, Tag, Enrollment, Quiz, Question, Option, QuizSubmission, Answer, ModuleCompletion


class TagSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tag
        fields = ["id", "name"]


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name"]


class OptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Option
        fields = ["id", "title"]


class QuestionSerializer(serializers.ModelSerializer):
    options = OptionSerializer(many=True, read_only=True)

    class Meta:
        model = Question
        fields = ["id", "title", "options"]


class QuizSerializer(serializers.ModelSerializer):
    questions = QuestionSerializer(many=True, read_only=True)
    is_completed = serializers.SerializerMethodField()

    class Meta:
        model = Quiz
        fields = ["id", "title", "questions", "is_completed"]

    def get_is_completed(self, obj):
        user = self.context["request"].user
        if user.is_authenticated:
            return obj.submissions.filter(student=user).exists()
        return False


class LessonSerializer(serializers.ModelSerializer):
    is_completed = serializers.SerializerMethodField()
    next_lesson = serializers.SerializerMethodField()
    prev_lesson = serializers.SerializerMethodField()
    next_quiz = serializers.SerializerMethodField()

    class Meta:
        model = Lesson
        fields = ["id", "title", "content", "order", "module", "is_completed", "next_lesson", "prev_lesson", "next_quiz"]
        read_only_fields = ["module"]

    def get_next_lesson(self, obj):
        next_lesson = Lesson.objects.order_by("order").filter(module=obj.module, order__gt=obj.order, status=True).first()
        return next_lesson.id if next_lesson else None
    
    def get_prev_lesson(self, obj):
        prev_lesson = Lesson.objects.order_by("order").filter(module=obj.module, order__lt=obj.order, status=True).last()
        return prev_lesson.id if prev_lesson else None
    
    def get_next_quiz(self, obj):
        has_next_lesson = Lesson.objects.filter(module=obj.module, order__gt = obj.order).exists()
        if not has_next_lesson:
            quiz = Quiz.objects.filter(module = obj.module, status=True).first()
            return quiz.id if quiz else None
        return None

    def get_is_completed(self, obj):
        user = self.context["request"].user
        if user.is_authenticated:
            return obj.lesson_completions.filter(student=user).exists()
        return False
    
    def to_representation(self, instance):
        data = super().to_representation(instance)
        user = self.context["request"].user
        if user.is_superuser:
            data.pop("is_completed", None)
        return data


class ModuleSerializer(serializers.ModelSerializer):
    lessons = LessonSerializer(many=True, read_only=True)
    quiz = QuizSerializer()
    is_completed = serializers.SerializerMethodField()
    next_module = serializers.SerializerMethodField()
    prev_module = serializers.SerializerMethodField()

    class Meta:
        model = Module
        fields = ["id", "title", "order", "course", "lessons", "quiz", "is_completed", "next_module", "prev_module"]
        read_only_fields = ["course"]

    def get_next_module(self, obj):
        next_module = Module.objects.filter(course = obj.course, order__gt = obj.order, status=True).first()
        return next_module.id if next_module else None
    
    def get_prev_module(self, obj):
        prev_module = Module.objects.filter(course = obj.course, order__lt = obj.order, status=True).last()
        return prev_module.id if prev_module else None

    def get_is_completed(self, obj):
        user = self.context["request"].user
        if not user.is_authenticated:
            return False
        total_lesssons = obj.lessons.filter(status=True).count()
        completed_lessons = obj.lessons.filter(lesson_completions__student = user, status=True).distinct().count()
        return total_lesssons > 0 and completed_lessons == total_lesssons
    
    def to_representation(self, instance):
        data = super().to_representation(instance)
        user = self.context["request"].user
        if user.is_superuser:
            data.pop("is_completed", None)
        return data


class CourseListSerializer(serializers.ModelSerializer):
    owner = serializers.ReadOnlyField(source="owner.username")
    category = serializers.PrimaryKeyRelatedField(
        queryset=Category.objects.all(),
        write_only=True
    )
    category_detail = CategorySerializer(source='category', read_only=True)
    tags = serializers.PrimaryKeyRelatedField(
        queryset=Tag.objects.all(),
        many=True,
        write_only=True
    )
    tags_detail = TagSerializer(source='tags', many=True, read_only=True)
    progress_percent = serializers.SerializerMethodField()
    is_enrolled = serializers.SerializerMethodField()

    class Meta:
        model = Course
        fields = ["id", "title", "category", "category_detail", "description", "thumbnail", "owner", "tags", "tags_detail", "progress_percent", "is_enrolled"]

    def get_is_enrolled(self, obj):
        user = self.context["request"].user
        if user.is_authenticated:
            return Enrollment.objects.filter(student=user, course=obj).exists()
        return False
    
    def to_representation(self, instance):
        data = super().to_representation(instance)
        user = self.context["request"].user
        if user.is_superuser:
            data.pop("is_enrolled", None)
            data.pop("progress_percent", None)
        return data

    def get_progress_percent(self, obj):
        user = self.context["request"].user
        if not user.is_authenticated:
            return 0

        total_lessons = Lesson.objects.filter(module__course=obj, status=True).count()
        completed_lessons = Lesson.objects.filter(
            module__course=obj,
            status=True,
            lesson_completions__student=user
        ).distinct().count()

        return int((completed_lessons / total_lessons) * 100) if total_lessons else 0


class CourseDetailSerializer(serializers.ModelSerializer):
    owner = serializers.ReadOnlyField(source="owner.username")
    category = serializers.PrimaryKeyRelatedField(
        queryset=Category.objects.all(),
        write_only=True
    )
    category_detail = CategorySerializer(source='category', read_only=True)
    modules = ModuleSerializer(many=True, read_only=True)
    total_enrollments = serializers.SerializerMethodField()
    tags = serializers.PrimaryKeyRelatedField(
        queryset=Tag.objects.all(),
        many=True,
        write_only=True
    )
    tags_detail = TagSerializer(source='tags', many=True, read_only=True)
    progress_percent = serializers.SerializerMethodField()

    class Meta:
        model = Course
        fields = [
            "id",
            "title",
            "category",
            "category_detail",
            "description",
            "thumbnail",
            "owner",
            "modules",
            "total_enrollments",
            "tags",
            "tags_detail",
            "progress_percent"
        ]

    def get_total_enrollments(self, obj):
        return obj.enrollments.filter(status=True).count()
    
    def get_progress_percent(self, obj):
        user = self.context["request"].user
        if not user.is_authenticated:
            return 0

        total_lessons = Lesson.objects.filter(module__course=obj, status=True).count()
        completed_lessons = Lesson.objects.filter(
            module__course=obj,
            status=True,
            lesson_completions__student=user
        ).distinct().count()

        return int((completed_lessons / total_lessons) * 100) if total_lessons else 0


class EnrollmentSerializer(serializers.ModelSerializer):
    course = CourseListSerializer()

    class Meta:
        model = Enrollment
        fields = ["id", "course", "student"]
        read_only_fields = ["course", "student"]


class AnswerSubmissionSerializer(serializers.Serializer):
    question = serializers.UUIDField()
    selected_option = serializers.UUIDField()


class QuizSubmissionSerializer(serializers.Serializer):
    answers = AnswerSubmissionSerializer(many=True)

    def create(self, validated_data):
        user = self.context["request"].user
        quiz = self.context["quiz"]

        # Create submission
        submission, created = QuizSubmission.objects.get_or_create(
            student=user, quiz=quiz
        )
        submission.answers.all().delete()  # overwrite old answers if re-attempt

        # Save answers
        answers_data = validated_data["answers"]
        for ans in answers_data:
            Answer.objects.create(
                submission=submission,
                question_id=ans["question"],
                selected_option_id=ans["selected_option"],
            )

        # Evaluate score
        correct = 0
        total = submission.answers.count()
        for ans in submission.answers.select_related("selected_option"):
            if ans.selected_option.is_correct:
                correct += 1

        submission.score = round((correct / total) * 100, 2) if total > 0 else 0
        submission.passed = submission.score >= 70  # threshold
        submission.save()

        # Mark module complete if passed
        if submission.passed:
            ModuleCompletion.objects.get_or_create(
                student=user, module=quiz.module
            )

        return submission


class QuizSubmissionResultSerializer(serializers.ModelSerializer):
    class Meta:
        model = QuizSubmission
        fields = ["id", "score", "passed"]

