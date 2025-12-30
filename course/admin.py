from django.contrib import admin
from .models import Course, Module, Lesson, Tag, Quiz, Question, Option, QuizSubmission, Answer, Enrollment, LessonProgress, Category


class ModuleInlineAdmin(admin.TabularInline):
    model = Module
    readonly_fields = ["course"]


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ["title", "category", "status", "owner__username"]
    inlines = [ModuleInlineAdmin]


class LessonAdmin(admin.TabularInline):
    model = Lesson
    readonly_fields = ["module"]


class QuizInlineAdmin(admin.TabularInline):
    model = Quiz
    readonly_fields = ["module"]


@admin.register(Module)
class ModuleAdmin(admin.ModelAdmin):
    list_display = ["title", "order", "course__title"]
    readonly_fields = ["course"]
    inlines = [LessonAdmin, QuizInlineAdmin]


admin.site.register(Tag)
admin.site.register(Enrollment)
admin.site.register(LessonProgress)
admin.site.register(QuizSubmission)
admin.site.register(Answer)
admin.site.register(Category)


class QuestionInlineAdmin(admin.TabularInline):
    model = Question
    readonly_fields = ["quiz"]


class OptionInlineAdmin(admin.TabularInline):
    model = Option
    readonly_fields = ["question"]


@admin.register(Quiz)
class QuizAdmin(admin.ModelAdmin):
    list_display = ["module", "title"]
    readonly_fields = ["module"]
    inlines = [QuestionInlineAdmin]


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ["quiz", "title"]
    readonly_fields = ["quiz"]
    inlines = [OptionInlineAdmin]
