from django import forms
from django.utils import timezone


class PeriodForm(forms.Form):
    start = forms.DateTimeField(
        label="Начало", widget=forms.DateTimeInput(
            format="%Y-%m-%dT%H:%M", attrs={"type": "datetime-local"}
        )
    )
    end = forms.DateTimeField(
        label="Окончание", widget=forms.DateTimeInput(
            format="%Y-%m-%dT%H:%M", attrs={"type": "datetime-local"}
        )
    )

    def clean(self):
        data = super().clean()
        start, end = data.get("start"), data.get("end")
        if start and start < timezone.now():
            self.add_error("start", "Выберите время в будущем.")
        if start and end and end <= start:
            self.add_error("end", "Окончание должно быть позже начала.")
        return data
