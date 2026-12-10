from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        CITIZEN = "citizen", "Гражданин"
        AGENCY = "agency", "Ведомство"
        ADMIN = "admin", "Администратор"

    role = models.CharField(max_length=20, choices=Role.choices, default=Role.CITIZEN)
    phone = models.CharField(max_length=32, blank=True, db_index=True)
    trust_score = models.IntegerField(default=0)
    is_verified = models.BooleanField(default=False)
    agency = models.ForeignKey(
        "agencies.Agency",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="operators",
    )

    @property
    def is_privileged(self) -> bool:
        return self.role in {self.Role.AGENCY, self.Role.ADMIN} or self.is_superuser
