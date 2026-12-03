from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from .models import Profile, Order, ServiceRequest, CITY_CHOICES, phone_validator


class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)
    full_name = forms.CharField(max_length=180, label="ФИО")
    city = forms.ChoiceField(choices=[("", "Выберите город")] + CITY_CHOICES)
    phone = forms.CharField(validators=[phone_validator], max_length=12)

    class Meta:
        model = User
        fields = [
            "username",
            "email",
            "full_name",
            "city",
            "phone",
            "password1",
            "password2",
        ]

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Email уже используется")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        user.is_active = False
        if commit:
            user.save()
            Profile.objects.create(
                user=user,
                full_name=self.cleaned_data["full_name"],
                city=self.cleaned_data["city"],
                phone=self.cleaned_data["phone"],
            )
        return user


class ProfileForm(forms.ModelForm):
    email = forms.EmailField(disabled=True, required=False)

    class Meta:
        model = Profile
        fields = ["full_name", "city", "phone", "avatar"]


class CheckoutForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ["full_name", "phone", "city", "delivery_method", "address", "comment"]
        widgets = {"comment": forms.Textarea(attrs={"rows": 3})}

    def clean(self):
        d = super().clean()
        if d.get("delivery_method") == "delivery" and not d.get("address", "").strip():
            self.add_error("address", "Укажите адрес доставки")
        return d


class ServiceForm(forms.ModelForm):
    class Meta:
        model = ServiceRequest
        fields = ["name", "phone", "service", "details"]
        widgets = {"details": forms.Textarea(attrs={"rows": 4})}
