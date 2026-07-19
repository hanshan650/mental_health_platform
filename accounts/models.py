from django.contrib.auth.models import AbstractUser
from django.db import models

class CustomUser(AbstractUser):
    phone = models.CharField(
        max_length=20, unique=True, null=True, blank=True, verbose_name='手机号'
    )
    family_account = models.ForeignKey(
        'self',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='family_members',
        verbose_name='家庭账户关联'
    )
    age = models.PositiveIntegerField(null=True, blank=True, verbose_name='年龄')
    gender = models.CharField(
        max_length=10,
        choices=[('male', '男'), ('female', '女'), ('other', '其他')],
        default='other',
        verbose_name='性别'
    )
    anonymous_level = models.CharField(
        max_length=10,
        choices=[('none', '无匿名'), ('partial', '部分匿名'), ('full', '完全匿名')],
        default='none',
        verbose_name='匿名等级'
    )

    is_counselor = models.BooleanField(default=False, verbose_name='是否是咨询师')

    def __str__(self):
        return self.username
