import io
import base64
import random
import string
import qrcode
from decimal import Decimal
from django.db import models
from django.contrib.auth.models import User
from django.utils.text import slugify
from django.utils import timezone


class UserProfile(models.Model):
    ROLE_CHOICES = (
        ('student', 'Student'),
        ('staff', 'Canteen Staff / Admin'),
    )
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='student')
    student_id = models.CharField(max_length=30, blank=True, null=True, help_text="College Roll Number / Student ID")
    phone_number = models.CharField(max_length=15, blank=True)
    hostel_or_department = models.CharField(max_length=100, blank=True, help_text="e.g. Hostels / Dept")
    wallet_balance = models.DecimalField(max_digits=8, decimal_places=2, default=500.00, help_text="Campus Pre-paid Wallet")

    def __str__(self):
        return f"{self.user.get_full_name() or self.user.username} ({self.get_role_display()})"

    @property
    def is_canteen_staff(self):
        return self.role == 'staff' or self.user.is_staff or self.user.is_superuser


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True, blank=True)
    icon = models.CharField(max_length=50, default="bi-egg-fried", help_text="Bootstrap icon name (e.g. bi-cup-hot)")
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name_plural = "Categories"
        ordering = ['order', 'name']

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

    @property
    def active_items_count(self):
        return self.items.filter(is_available=True).count()


class MenuItem(models.Model):
    DIETARY_CHOICES = (
        ('VEG', 'Pure Veg'),
        ('NON_VEG', 'Non-Veg'),
        ('EGG', 'Contains Egg'),
        ('BEV', 'Beverage / Drink'),
    )

    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='items')
    name = models.CharField(max_length=150)
    slug = models.SlugField(max_length=160, unique=True, blank=True)
    description = models.TextField()
    price = models.DecimalField(max_digits=7, decimal_places=2)
    dietary_type = models.CharField(max_length=10, choices=DIETARY_CHOICES, default='VEG')
    prep_time = models.PositiveIntegerField(default=15, help_text="Estimated preparation time in minutes")
    image = models.ImageField(upload_to='menu_items/', blank=True, null=True)
    image_url = models.URLField(max_length=600, blank=True, help_text="Fallback photo URL")
    is_available = models.BooleanField(default=True, help_text="Turn off if item is sold out / out of stock")
    is_featured = models.BooleanField(default=False, help_text="Show in today's chef specials")
    calories = models.PositiveIntegerField(null=True, blank=True, help_text="Approx calories (optional)")
    
    # Automatic Stock Management
    stock_quantity = models.PositiveIntegerField(default=30, help_text="Current kitchen stock portions available")
    low_stock_threshold = models.PositiveIntegerField(default=5, help_text="Threshold to alert staff about low inventory")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['category__order', 'name']

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.name)
            slug = base_slug
            counter = 1
            while MenuItem.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug

        # Automatic availability sync with stock
        if self.stock_quantity == 0 and self.is_available:
            self.is_available = False

        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} - ₹{self.price} (Stock: {self.stock_quantity})"

    @property
    def get_photo(self):
        if self.image:
            return self.image.url
        if self.image_url:
            return self.image_url
        return "https://images.unsplash.com/photo-1546069901-ba9599a7e63c?w=500&auto=format&fit=crop&q=60"

    @property
    def dietary_badge(self):
        mapping = {
            'VEG': {'text': 'Veg', 'color': 'success', 'icon': 'bi-circle-fill'},
            'NON_VEG': {'text': 'Non-Veg', 'color': 'danger', 'icon': 'bi-triangle-fill'},
            'EGG': {'text': 'Egg', 'color': 'warning', 'icon': 'bi-egg'},
            'BEV': {'text': 'Drink', 'color': 'info', 'icon': 'bi-cup-straw'},
        }
        return mapping.get(self.dietary_type, {'text': self.dietary_type, 'color': 'secondary', 'icon': 'bi-dot'})

    @property
    def is_low_stock(self):
        return 0 < self.stock_quantity <= self.low_stock_threshold

    @property
    def is_out_of_stock(self):
        return self.stock_quantity == 0 or not self.is_available

    @property
    def average_rating(self):
        avg = self.reviews.aggregate(models.Avg('rating'))['rating__avg']
        return round(float(avg), 1) if avg else 0.0

    @property
    def review_count(self):
        return self.reviews.count()

    @property
    def get_video_reel(self):
        """Returns a high-definition culinary prep video reel for interactive preview"""
        cat_name = (self.category.name if self.category else '').lower()
        if self.dietary_type == 'BEV' or 'drink' in cat_name or 'beverage' in cat_name or 'coffee' in self.name.lower():
            return "https://assets.mixkit.co/videos/preview/mixkit-hands-of-a-barista-making-a-latte-40673-large.mp4"
        elif 'bakery' in cat_name or 'dessert' in cat_name or 'cake' in self.name.lower():
            return "https://assets.mixkit.co/videos/preview/mixkit-baking-chocolate-muffins-in-an-oven-43095-large.mp4"
        elif 'snack' in cat_name or 'fast food' in cat_name or 'roll' in self.name.lower() or 'burger' in self.name.lower() or 'fries' in self.name.lower():
            return "https://assets.mixkit.co/videos/preview/mixkit-frying-diced-vegetables-in-a-pan-43092-large.mp4"
        else:
            return "https://assets.mixkit.co/videos/preview/mixkit-chef-cooking-food-in-a-pan-43093-large.mp4"



class PickupSlot(models.Model):
    SLOT_TYPE_CHOICES = (
        ('MORNING', 'Morning Breakfast'),
        ('LUNCH', 'Lunch Peak'),
        ('EVENING', 'Evening Snacks'),
        ('DINNER', 'Dinner'),
    )

    slot_time = models.CharField(max_length=60, help_text="e.g. 12:30 PM - 12:45 PM")
    slot_type = models.CharField(max_length=20, choices=SLOT_TYPE_CHOICES, default='LUNCH')
    max_capacity = models.PositiveIntegerField(default=10, help_text="Max pre-orders accepted for this interval")
    is_active = models.BooleanField(default=True)
    display_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['display_order', 'slot_time']

    def __str__(self):
        return f"{self.slot_time} ({self.get_slot_type_display()})"

    def booked_count_today(self):
        return Order.objects.filter(
            pickup_time__contains=self.slot_time,
            created_at__date=timezone.localdate()
        ).exclude(status='CANCELLED').count()

    def spots_remaining_today(self):
        return max(0, self.max_capacity - self.booked_count_today())

    def is_full_today(self):
        return self.spots_remaining_today() <= 0


class CartItem(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True, related_name='cart_items')
    session_key = models.CharField(max_length=40, null=True, blank=True)
    menu_item = models.ForeignKey(MenuItem, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)
    special_notes = models.CharField(max_length=200, blank=True, help_text="e.g. Extra spicy, less ice")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.quantity}x {self.menu_item.name}"

    @property
    def subtotal(self):
        return self.menu_item.price * self.quantity


class Order(models.Model):
    STATUS_CHOICES = (
        ('PLACED', 'Order Placed'),
        ('CONFIRMED', 'Order Confirmed'),
        ('PREPARING', 'Preparing in Kitchen'),
        ('READY', 'Ready for Pickup'),
        ('COMPLETED', 'Picked Up / Completed'),
        ('CANCELLED', 'Cancelled'),
    )

    PAYMENT_METHOD_CHOICES = (
        ('CASH', 'Pay at Canteen Counter'),
        ('UPI', 'UPI / QR Code Scan'),
        ('WALLET', 'Campus Student Card / Wallet'),
    )

    PAYMENT_STATUS_CHOICES = (
        ('PENDING', 'Payment Pending'),
        ('PAID', 'Payment Received'),
        ('REFUNDED', 'Refunded'),
    )

    order_token = models.CharField(max_length=15, unique=True, help_text="Short counter calling token (e.g. T-104)")
    order_number = models.CharField(max_length=32, unique=True, help_text="Full tracking number")
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='orders')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PLACED')
    total_amount = models.DecimalField(max_digits=8, decimal_places=2)
    pickup_time = models.CharField(max_length=100, help_text="Selected pickup schedule (e.g. Today at 01:15 PM)")
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES, default='CASH')
    payment_status = models.CharField(max_length=20, choices=PAYMENT_STATUS_CHOICES, default='PENDING')
    special_instructions = models.TextField(blank=True, help_text="Student instructions")
    canteen_notes = models.TextField(blank=True, help_text="Staff remarks")
    
    # Handover verification metadata
    collected_at = models.DateTimeField(null=True, blank=True, help_text="Timestamp when food was handed over via QR scan")
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Token #{self.order_token} ({self.user.username}) - ₹{self.total_amount}"

    @classmethod
    def generate_token(cls):
        """Generates a guaranteed unique sequential token (e.g. T-101, T-102...)"""
        all_tokens = cls.objects.values_list('order_token', flat=True)
        max_num = 100
        for t in all_tokens:
            if t and t.startswith('T-'):
                try:
                    num_part = int(t.split('-')[1])
                    if num_part > max_num:
                        max_num = num_part
                except (IndexError, ValueError):
                    pass
        candidate_num = max_num + 1
        candidate = f"T-{candidate_num:03d}"
        while cls.objects.filter(order_token=candidate).exists():
            candidate_num += 1
            candidate = f"T-{candidate_num:03d}"
        return candidate

    @classmethod
    def generate_order_number(cls):
        """Generates a guaranteed unique tracking order reference"""
        date_str = timezone.now().strftime('%Y%m%d')
        while True:
            random_suffix = ''.join(random.choices(string.digits, k=5))
            candidate = f"ORD-{date_str}-{random_suffix}"
            if not cls.objects.filter(order_number=candidate).exists():
                return candidate

    @property
    def can_cancel(self):
        return self.status in ['PLACED', 'CONFIRMED']

    @property
    def status_step(self):
        mapping = {
            'PLACED': 1,
            'CONFIRMED': 2,
            'PREPARING': 3,
            'READY': 4,
            'COMPLETED': 5,
            'CANCELLED': 0,
        }
        return mapping.get(self.status, 1)

    @property
    def badge_color(self):
        mapping = {
            'PLACED': 'primary',
            'CONFIRMED': 'info',
            'PREPARING': 'warning',
            'READY': 'success',
            'COMPLETED': 'secondary',
            'CANCELLED': 'danger',
        }
        return mapping.get(self.status, 'secondary')

    def get_qr_code_base64(self):
        """Generates unique verification QR code as inline Base64 PNG"""
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_M,
            box_size=6,
            border=2,
        )
        payload = f"CANTEEN_VERIFY:{self.order_number}:{self.order_token}"
        qr.add_data(payload)
        qr.make(fit=True)
        img = qr.make_image(fill_color="#0d2b45", back_color="white")
        
        buffer = io.BytesIO()
        img.save(buffer, format="PNG")
        encoded = base64.b64encode(buffer.getvalue()).decode('utf-8')
        return f"data:image/png;base64,{encoded}"

    def get_queue_info(self):
        """Calculates orders ahead and dynamic estimated waiting time"""
        if self.status in ['COMPLETED', 'CANCELLED']:
            return {'orders_ahead': 0, 'estimated_wait_mins': 0, 'status_label': self.get_status_display()}
        
        if self.status == 'READY':
            return {'orders_ahead': 0, 'estimated_wait_mins': 0, 'status_label': 'Ready for Pickup Now!'}

        # Count active orders placed before this one that are still in queue
        orders_ahead = Order.objects.filter(
            status__in=['PLACED', 'CONFIRMED', 'PREPARING'],
            created_at__lt=self.created_at
        ).count()

        # Item prep time
        prep_times = [item.menu_item.prep_time for item in self.items.all() if item.menu_item]
        base_prep = max(prep_times, default=12)
        
        # 2.5 minutes per order ahead + remaining prep time
        est_mins = max(5, int(orders_ahead * 2.5) + base_prep)
        if self.status == 'PREPARING':
            est_mins = max(4, int(est_mins * 0.6))

        return {
            'orders_ahead': orders_ahead,
            'estimated_wait_mins': est_mins,
            'status_label': self.get_status_display(),
        }


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    menu_item = models.ForeignKey(MenuItem, on_delete=models.SET_NULL, null=True, blank=True)
    item_name = models.CharField(max_length=150)
    price = models.DecimalField(max_digits=7, decimal_places=2)
    quantity = models.PositiveIntegerField(default=1)
    subtotal = models.DecimalField(max_digits=8, decimal_places=2)
    special_notes = models.CharField(max_length=200, blank=True)

    def __str__(self):
        return f"{self.quantity}x {self.item_name} for {self.order.order_token}"


class FavoriteItem(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='favorites')
    menu_item = models.ForeignKey(MenuItem, on_delete=models.CASCADE, related_name='favorited_by')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'menu_item')
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} ♥ {self.menu_item.name}"


class FoodReview(models.Model):
    RATING_CHOICES = (
        (5, '★★★★★ (5/5) - Excellent'),
        (4, '★★★★☆ (4/5) - Very Good'),
        (3, '★★★☆☆ (3/5) - Average'),
        (2, '★★☆☆☆ (2/5) - Below Average'),
        (1, '★☆☆☆☆ (1/5) - Poor'),
    )

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reviews')
    menu_item = models.ForeignKey(MenuItem, on_delete=models.CASCADE, related_name='reviews')
    order = models.ForeignKey(Order, on_delete=models.SET_NULL, null=True, blank=True, related_name='reviews')
    rating = models.PositiveSmallIntegerField(choices=RATING_CHOICES, default=5)
    comment = models.TextField(blank=True, help_text="Student's feedback regarding taste, temperature, portions")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} - {self.menu_item.name} ({self.rating}★)"


class CanteenSetting(models.Model):
    is_open = models.BooleanField(default=True, help_text="Canteen currently accepting orders")
    announcement = models.CharField(max_length=255, default="Welcome to Campus Canteen! Pre-order now to skip the counter queue.", blank=True)
    opening_time = models.CharField(max_length=20, default="08:00 AM")
    closing_time = models.CharField(max_length=20, default="09:00 PM")
    contact_phone = models.CharField(max_length=20, default="+91 98765 43210")
    location = models.CharField(max_length=150, default="Ground Floor, Student Activities Center")
    tax_percent = models.DecimalField(max_digits=4, decimal_places=2, default=0.00, help_text="Campus tax (0% for student subsidized)")

    def __str__(self):
        return f"Canteen Status: {'OPEN' if self.is_open else 'CLOSED'}"

    @classmethod
    def get_settings(cls):
        obj, _ = cls.objects.get_or_create(id=1)
        return obj
