from rest_framework.generics import CreateAPIView, ListAPIView
from rest_framework.permissions import AllowAny
from rest_framework.viewsets import ModelViewSet

from .models import Habit
from .serializers import HabitSerializer, PublicSerializer, RegistrationSerializer


class Register(CreateAPIView):
    """Регистрация. Укажите ID личного чата после запуска бота."""

    permission_classes = (AllowAny,)
    serializer_class = RegistrationSerializer


class PublicHabits(ListAPIView):
    """Публичные примеры без данных владельца и его наград."""

    queryset = Habit.objects.filter(is_public=True)
    serializer_class = PublicSerializer


class MyHabits(ModelViewSet):
    """Личные привычки. В качестве награды доступна своя приятная привычка или текст."""

    serializer_class = HabitSerializer
    queryset = Habit.objects.none()

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Habit.objects.none()
        return Habit.objects.filter(owner=self.request.user)

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)
