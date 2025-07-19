from django import forms

class ArticleSearchForm(forms.Form):
    query = forms.CharField(label='Search', max_length=100, required=False)

from .models import Subscriber

class EmailSubscriptionForm(forms.ModelForm):
    class Meta:
        model = Subscriber
        fields = ['email_address']
        widgets = {
            'email_address': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Email address'})
        }

