from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

# forms: creating class for password - name - email
class UserCreationForm(forms.ModelForm):
    username = forms.CharField(label='Username')
    email = forms.EmailField(label='Email')
    password1 = forms.CharField(label='Password', widget=forms.PasswordInput)
    password2 = forms.CharField(label='Confirm Password', widget=forms.PasswordInput)

    class Meta:
        model = User
        fields = ('username','email')

        # checking the paswords match
        
    def clean_password1(self):
    #         Validate that the password meets all validator requirements.
    
        password1 = self.cleaned_data['password1']
        validate_password(password1, self.instance)
        return password1
            
    
    def clean_password2(self):
            password1 = self.cleaned_data.get("password1")
            password2 = self.cleaned_data.get("password2")

            if password1 and password2 and password1 != password2:
                raise ValidationError('Passwords do not match!')
            return password2

    def save (self, commit=True):
            # hashinga nd saving the password
            user = super().save(commit=False)
            user.set_password(self.cleaned_data['password1'])
            
            if commit:
                user.save()
            return user