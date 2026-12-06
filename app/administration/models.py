from datetime import date

from django.db import models


class MaintenanceStatus(models.TextChoices):
    OPEN = "OPEN", "Open"
    IN_PROGRESS = "IN_PROGRESS", "In progress"
    DONE = "DONE", "Done"


class MaintenanceLog(models.Model):
    court = models.ForeignKey("booking.Court", on_delete=models.CASCADE, related_name="maintenance_logs")
    recorded_by = models.ForeignKey("accounts.Administrator", on_delete=models.PROTECT, related_name="logs")
    description = models.CharField(max_length=200)
    date = models.DateField(default=date.today)
    status = models.CharField(max_length=12, choices=MaintenanceStatus.choices, default=MaintenanceStatus.OPEN)

    class Meta:
        ordering = ["-date", "-id"]
