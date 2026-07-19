from django import forms

class AssessmentForm(forms.Form):
    def __init__(self, *args, **kwargs):
        questions = kwargs.pop('questions')
        super().__init__(*args, **kwargs)
        for q in questions:
            self.fields[f"question_{q.id}"] = forms.ChoiceField(
                label=q.content,
                choices=[(c, c) for c in q.choices],
                widget=forms.RadioSelect
            )