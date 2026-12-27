from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from .models import Habit, User


class RegistrationSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "username", "password", "telegram_chat_id")
        extra_kwargs = {  # noqa: RUF012
            "password": {"write_only": True, "trim_whitespace": False},
            "telegram_chat_id": {"write_only": True},
        }

    def validate(self, attrs):
        validate_password(attrs["password"], User(username=attrs["username"]))
        return attrs

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)


class PublicSerializer(serializers.ModelSerializer):
    class Meta:
        model = Habit
        fields = (
            "id",
            "action",
            "place",
            "time",
            "period",
            "duration",
            "is_pleasant",
            "is_public",
        )


class HabitSerializer(PublicSerializer):
    class Meta(PublicSerializer.Meta):
        fields = PublicSerializer.Meta.fields + ("related_habit", "reward")

    def get_fields(self):
        fields = super().get_fields()
        request = self.context.get("request")
        qs = Habit.objects.none()
        if request and request.user.is_authenticated:
            qs = Habit.objects.filter(owner=request.user, is_pleasant=True)
        fields["related_habit"].queryset = qs
        return fields

    def validate(self, attrs):
        def value(field):
            return attrs.get(field, getattr(self.instance, field, None))

        related = value("related_habit")
        reward = value("reward")
        if related and reward:
            raise serializers.ValidationError("Выберите только один вид награды.")
        if value("is_pleasant") and (related or reward):
            raise serializers.ValidationError("Приятная привычка не допускает награды.")
        if self.instance and (
            related == self.instance
            or (not value("is_pleasant") and self.instance.used_by.exists())
        ):
            raise serializers.ValidationError("Нельзя менять тип связанной привычки.")
        return attrs

    def update(self, instance, validated_data):
        if any(
            validated_data.get(k, getattr(instance, k)) != getattr(instance, k)
            for k in ("time", "period")
        ):
            instance.next_due = None
        return super().update(instance, validated_data)
