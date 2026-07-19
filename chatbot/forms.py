from django import forms
from .models import ChatSession, MoodDiary

class ChatSessionForm(forms.ModelForm):
    class Meta:
        model = ChatSession
        fields = ['title']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '给这次对话起个名字（可选）'})
        }

class MoodDiaryForm(forms.ModelForm):
    class Meta:
        model = MoodDiary
        fields = ['mood', 'content', 'is_public']
        widgets = {
            'content': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 5,
                'placeholder': '写下你的心情...'
            }),
            'mood': forms.Select(attrs={'class': 'form-select'}),
            'is_public': forms.CheckboxInput(attrs={'class': 'form-check-input'})
        }