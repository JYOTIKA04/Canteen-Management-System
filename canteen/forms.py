from django import forms
from django.contrib.auth.models import User
from .models import (
    UserProfile, MenuItem, Category, Order, CanteenSetting,
    FoodReview, PickupSlot
)


class StudentRegistrationForm(forms.ModelForm):
    first_name = forms.CharField(max_length=50, required=True, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Rahul'}))
    last_name = forms.CharField(max_length=50, required=True, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Sharma'}))
    email = forms.EmailField(required=True, widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'student@campus.edu'}))
    password = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Create secure password'}))
    confirm_password = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Re-enter password'}))
    student_id = forms.CharField(max_length=30, required=True, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. CS-2024-042'}))
    phone_number = forms.CharField(max_length=15, required=True, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 9876543210'}))
    hostel_or_department = forms.CharField(max_length=100, required=False, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Aryabhatta Hostel / CSE Dept'}))

    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email']
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Choose a username (e.g. rahul42)'}),
        }

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get('password')
        confirm_password = cleaned_data.get('confirm_password')

        if password and confirm_password and password != confirm_password:
            self.add_error('confirm_password', "Passwords do not match!")

        return cleaned_data


class UserProfileUpdateForm(forms.ModelForm):
    first_name = forms.CharField(max_length=50, required=True, widget=forms.TextInput(attrs={'class': 'form-control'}))
    last_name = forms.CharField(max_length=50, required=True, widget=forms.TextInput(attrs={'class': 'form-control'}))
    email = forms.EmailField(required=True, widget=forms.EmailInput(attrs={'class': 'form-control'}))
    phone_number = forms.CharField(max_length=15, required=False, widget=forms.TextInput(attrs={'class': 'form-control'}))
    student_id = forms.CharField(max_length=30, required=False, widget=forms.TextInput(attrs={'class': 'form-control'}))
    hostel_or_department = forms.CharField(max_length=100, required=False, widget=forms.TextInput(attrs={'class': 'form-control'}))

    class Meta:
        model = UserProfile
        fields = ['student_id', 'phone_number', 'hostel_or_department']

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        if user:
            self.fields['first_name'].initial = user.first_name
            self.fields['last_name'].initial = user.last_name
            self.fields['email'].initial = user.email


class MenuItemForm(forms.ModelForm):
    class Meta:
        model = MenuItem
        fields = [
            'category', 'name', 'description', 'price',
            'dietary_type', 'prep_time', 'image', 'image_url',
            'stock_quantity', 'low_stock_threshold',
            'is_available', 'is_featured', 'calories'
        ]
        widgets = {
            'category': forms.Select(attrs={'class': 'form-select'}),
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Paneer Tikka Sandwich'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Delicious grilled cottage cheese with mint chutney'}),
            'price': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.50', 'placeholder': '80.00'}),
            'dietary_type': forms.Select(attrs={'class': 'form-select'}),
            'prep_time': forms.NumberInput(attrs={'class': 'form-control', 'min': 1, 'placeholder': '15'}),
            'image': forms.FileInput(attrs={'class': 'form-control'}),
            'image_url': forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'https://images.unsplash.com/... (optional fallback)'}),
            'stock_quantity': forms.NumberInput(attrs={'class': 'form-control', 'min': 0, 'placeholder': '30'}),
            'low_stock_threshold': forms.NumberInput(attrs={'class': 'form-control', 'min': 1, 'placeholder': '5'}),
            'calories': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 320'}),
            'is_available': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'is_featured': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class FoodReviewForm(forms.ModelForm):
    class Meta:
        model = FoodReview
        fields = ['rating', 'comment']
        widgets = {
            'rating': forms.Select(attrs={'class': 'form-select'}),
            'comment': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Share your review on taste, temperature, portions...'}),
        }


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ['name', 'icon', 'description', 'order', 'is_active']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Daily Specials'}),
            'icon': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'bi-cup-hot (Bootstrap Icon class)'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'order': forms.NumberInput(attrs={'class': 'form-control'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class CanteenSettingForm(forms.ModelForm):
    class Meta:
        model = CanteenSetting
        fields = ['is_open', 'announcement', 'opening_time', 'closing_time', 'contact_phone', 'location']
        widgets = {
            'is_open': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'announcement': forms.TextInput(attrs={'class': 'form-control'}),
            'opening_time': forms.TextInput(attrs={'class': 'form-control'}),
            'closing_time': forms.TextInput(attrs={'class': 'form-control'}),
            'contact_phone': forms.TextInput(attrs={'class': 'form-control'}),
            'location': forms.TextInput(attrs={'class': 'form-control'}),
        }
