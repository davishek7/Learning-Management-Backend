from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsOwner(BasePermission):
    def has_object_permission(self, request, view, obj):
        ALLOWED_METHODS = ["PUT", "PATCH", "DELETE"]

        if request.method in ALLOWED_METHODS:
            if hasattr(obj, "username"):
                return obj == request.user

            if hasattr(obj, "user"):
                return obj.user == request.user

            return False

        return True


class IsAdminOrReadOnly(BasePermission):
    """
    Admin users can do anything.
    Others can only read (GET, HEAD, OPTIONS)
    """

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        return request.user.is_superuser  # only admin can POST/PUT/PATCH/DELETE


class LessonPermission(IsAdminOrReadOnly):
    def has_permission(self, request, view):
        if super().has_permission(request, view):
            return True
        if view.action == "mark-complete" and request.method == "POST":
            return True
        return False
