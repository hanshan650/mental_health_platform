from django.db import models

class DailyVisit(models.Model):
    date = models.DateField(unique=True, verbose_name="日期")
    count = models.IntegerField(default=0, verbose_name="访问次数")

    def __str__(self):
        return f"{self.date} - {self.count}"
