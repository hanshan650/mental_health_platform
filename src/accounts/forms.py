from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm, PasswordChangeForm
from .models import CustomUser

class UserRegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)
    phone = forms.CharField(required=False)

    class Meta:
        model = CustomUser
        fields = ['username', 'email', 'phone', 'password1', 'password2', 'anonymous_level']

class UserLoginForm(AuthenticationForm):
    username = forms.CharField(label='用户名/邮箱/手机号')

class CustomPasswordChangeForm(PasswordChangeForm):
    # 继承即可，前端可调整样式
    pass

class FamilyAccountForm(forms.Form):
    family_username = forms.CharField(label='家庭成员用户名', max_length=150)
