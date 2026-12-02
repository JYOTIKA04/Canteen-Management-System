from decimal import Decimal
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User
from .models import (
    Category, MenuItem, CartItem, Order, OrderItem,
    UserProfile, CanteenSetting, PickupSlot, FoodReview, FavoriteItem
)


class CanteenSystemTests(TestCase):
    def setUp(self):
        self.client = Client()

        # Create Canteen Setting
        self.settings = CanteenSetting.get_settings()
        self.settings.is_open = True
        self.settings.save()

        # Create Student User
        self.student_user = User.objects.create_user(
            username='teststudent',
            password='password123',
            first_name='Aman',
            last_name='Verma',
            email='aman@campus.edu'
        )
        self.student_profile = UserProfile.objects.create(
            user=self.student_user,
            role='student',
            student_id='CS-2024-099',
            wallet_balance=Decimal('400.00')
        )

        # Create Staff User
        self.staff_user = User.objects.create_user(
            username='canteenstaff',
            password='password123',
            is_staff=True
        )
        self.staff_profile = UserProfile.objects.create(
            user=self.staff_user,
            role='staff'
        )

        # Create Category
        self.category = Category.objects.create(
            name='Quick Snacks',
            icon='bi-fire',
            order=1
        )

        # Create Menu Item with Stock
        self.item1 = MenuItem.objects.create(
            category=self.category,
            name='Crispy Samosa',
            description='Hot spiced potato samosa',
            price=Decimal('25.00'),
            dietary_type='VEG',
            prep_time=5,
            stock_quantity=20,
            low_stock_threshold=5,
            is_available=True,
            is_featured=True
        )

        self.item2 = MenuItem.objects.create(
            category=self.category,
            name='Cold Coffee',
            description='Chilled rich blend',
            price=Decimal('50.00'),
            dietary_type='BEV',
            prep_time=5,
            stock_quantity=15,
            low_stock_threshold=5,
            is_available=True
        )

        self.item3 = MenuItem.objects.create(
            category=self.category,
            name='Deluxe Thali',
            description='Wholesome meal',
            price=Decimal('120.00'),
            dietary_type='VEG',
            prep_time=15,
            stock_quantity=10,
            low_stock_threshold=5,
            is_available=True
        )

        # Create Pickup Slot
        self.slot = PickupSlot.objects.create(
            slot_time='12:30 PM - 12:45 PM',
            slot_type='LUNCH',
            max_capacity=5,
            is_active=True
        )

    def test_home_page_loads(self):
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Campus Canteen')
        self.assertContains(response, 'Crispy Samosa')

    def test_menu_page_and_budget_filtering(self):
        # Under ₹30 should return item1 (₹25), not item2 (₹50) or item3 (₹120)
        response_30 = self.client.get(reverse('menu'), {'budget': '30'})
        self.assertContains(response_30, 'Crispy Samosa')
        self.assertNotContains(response_30, 'Cold Coffee')
        self.assertNotContains(response_30, 'Deluxe Thali')

        # Under ₹50 should return item1 (₹25) and item2 (₹50), but not item3 (₹120)
        response_50 = self.client.get(reverse('menu'), {'budget': '50'})
        self.assertContains(response_50, 'Crispy Samosa')
        self.assertContains(response_50, 'Cold Coffee')
        self.assertNotContains(response_50, 'Deluxe Thali')

    def test_item_detail_and_review_submission(self):
        self.client.login(username='teststudent', password='password123')
        
        # Detail page
        response = self.client.get(reverse('item_detail', args=[self.item1.slug]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Crispy Samosa')

        # Submit review
        review_data = {'rating': 5, 'comment': 'Crispy and delicious!'}
        post_review = self.client.post(reverse('add_review', args=[self.item1.id]), review_data)
        self.assertEqual(post_review.status_code, 302)

        # Verify review created and rating calculated
        self.item1.refresh_from_db()
        self.assertEqual(self.item1.review_count, 1)
        self.assertEqual(self.item1.average_rating, 5.0)

    def test_favorite_toggle_and_favorites_page(self):
        self.client.login(username='teststudent', password='password123')

        # Add to favorites
        fav_response = self.client.post(reverse('toggle_favorite', args=[self.item1.id]))
        self.assertEqual(fav_response.status_code, 302)
        self.assertTrue(FavoriteItem.objects.filter(user=self.student_user, menu_item=self.item1).exists())

        # Favorites page
        response_page = self.client.get(reverse('favorite_items'))
        self.assertEqual(response_page.status_code, 200)
        self.assertContains(response_page, 'Crispy Samosa')

        # Remove from favorites
        self.client.post(reverse('toggle_favorite', args=[self.item1.id]))
        self.assertFalse(FavoriteItem.objects.filter(user=self.student_user, menu_item=self.item1).exists())

    def test_add_to_cart_and_cart_view(self):
        self.client.login(username='teststudent', password='password123')
        
        post_data = {'quantity': 2, 'special_notes': 'Crispy please'}
        response = self.client.post(reverse('add_to_cart', args=[self.item1.id]), post_data)
        self.assertEqual(response.status_code, 302)

        cart_item = CartItem.objects.filter(user=self.student_user, menu_item=self.item1).first()
        self.assertIsNotNone(cart_item)
        self.assertEqual(cart_item.quantity, 2)
        self.assertEqual(cart_item.subtotal, Decimal('50.00'))

    def test_checkout_auto_stock_decrement_and_qr_generation(self):
        self.client.login(username='teststudent', password='password123')

        # Cart with 3 samosas
        CartItem.objects.create(
            user=self.student_user,
            menu_item=self.item1,
            quantity=3
        )

        initial_stock = self.item1.stock_quantity
        initial_balance = self.student_profile.wallet_balance

        checkout_data = {
            'pickup_time': 'Today at 12:30 PM - 12:45 PM',
            'payment_method': 'WALLET',
            'special_instructions': 'Extra spicy dip',
        }
        response = self.client.post(reverse('checkout'), checkout_data)
        self.assertEqual(response.status_code, 302)

        order = Order.objects.filter(user=self.student_user).first()
        self.assertIsNotNone(order)
        self.assertEqual(order.total_amount, Decimal('75.00'))

        # Check stock automatically decremented
        self.item1.refresh_from_db()
        self.assertEqual(self.item1.stock_quantity, initial_stock - 3)

        # Check wallet decremented
        self.student_profile.refresh_from_db()
        self.assertEqual(self.student_profile.wallet_balance, initial_balance - Decimal('75.00'))

        # Check unique QR code generation
        qr_base64 = order.get_qr_code_base64()
        self.assertTrue(qr_base64.startswith('data:image/png;base64,'))

    def test_order_cancellation_auto_stock_restoration(self):
        self.client.login(username='teststudent', password='password123')

        order = Order.objects.create(
            order_token="T-999",
            order_number="ORD-TEST-999",
            user=self.student_user,
            status='PLACED',
            total_amount=Decimal('50.00'),
            pickup_time="Today at 03:00 PM",
            payment_method='WALLET',
            payment_status='PAID'
        )
        OrderItem.objects.create(
            order=order,
            menu_item=self.item1,
            item_name=self.item1.name,
            price=self.item1.price,
            quantity=2,
            subtotal=Decimal('50.00')
        )

        # Deduct initial stock
        self.item1.stock_quantity -= 2
        self.item1.save()
        stock_before_cancel = self.item1.stock_quantity

        # Cancel order
        response = self.client.post(reverse('cancel_order', args=[order.order_number]))
        self.assertEqual(response.status_code, 302)

        # Stock should be automatically restored
        self.item1.refresh_from_db()
        self.assertEqual(self.item1.stock_quantity, stock_before_cancel + 2)

    def test_live_queue_api(self):
        self.client.login(username='teststudent', password='password123')

        order = Order.objects.create(
            order_token="T-888",
            order_number="ORD-TEST-888",
            user=self.student_user,
            status='PREPARING',
            total_amount=Decimal('50.00'),
            pickup_time="Today at 01:15 PM"
        )
        OrderItem.objects.create(
            order=order,
            menu_item=self.item1,
            item_name=self.item1.name,
            price=self.item1.price,
            quantity=2,
            subtotal=Decimal('50.00')
        )

        response = self.client.get(reverse('order_live_queue_api', args=[order.order_number]))
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['status'], 'PREPARING')
        self.assertIn('orders_ahead', data)
        self.assertIn('estimated_wait_mins', data)

    def test_qr_scanner_pickup_handover(self):
        order = Order.objects.create(
            order_token="T-555",
            order_number="ORD-TEST-555",
            user=self.student_user,
            status='READY',
            total_amount=Decimal('50.00'),
            pickup_time="Today at 01:00 PM",
            payment_method='CASH',
            payment_status='PENDING'
        )
        OrderItem.objects.create(
            order=order,
            menu_item=self.item1,
            item_name=self.item1.name,
            price=self.item1.price,
            quantity=2,
            subtotal=Decimal('50.00')
        )

        self.client.login(username='canteenstaff', password='password123')

        # Verify pickup via scanned QR payload
        scan_payload = f"CANTEEN_VERIFY:{order.order_number}:{order.order_token}"
        response = self.client.post(reverse('verify_pickup_qr'), {'scan_data': scan_payload})
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['status'], 'success')

        order.refresh_from_db()
        self.assertEqual(order.status, 'COMPLETED')
        self.assertEqual(order.payment_status, 'PAID')
        self.assertIsNotNone(order.collected_at)

    def test_staff_restock_item(self):
        self.client.login(username='canteenstaff', password='password123')
        initial_stock = self.item1.stock_quantity

        response = self.client.post(reverse('canteen_restock_item', args=[self.item1.id]), {'add_stock': 25})
        self.assertEqual(response.status_code, 302)

        self.item1.refresh_from_db()
        self.assertEqual(self.item1.stock_quantity, initial_stock + 25)
        self.assertTrue(self.item1.is_available)
