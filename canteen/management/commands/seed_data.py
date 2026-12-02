import datetime
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.utils import timezone
from canteen.models import (
    UserProfile, Category, MenuItem, Order, OrderItem,
    CanteenSetting, PickupSlot, FoodReview, FavoriteItem
)


class Command(BaseCommand):
    help = "Seeds database with categories, items, stock quantities, pickup slots, reviews, demo users & orders"

    def handle(self, *args, **kwargs):
        self.stdout.write("Seeding Campus Canteen database with enhanced features...")

        # 1. Canteen Settings
        settings, _ = CanteenSetting.objects.get_or_create(id=1)
        settings.is_open = True
        settings.announcement = "⚡ Today's Special: Peri-Peri Paneer Roll & Chilled Cold Coffee combo at just ₹110!"
        settings.opening_time = "08:00 AM"
        settings.closing_time = "09:30 PM"
        settings.contact_phone = "+91 98765 43210"
        settings.location = "Student Center, Ground Floor Food Court"
        settings.tax_percent = Decimal('0.00')
        settings.save()
        self.stdout.write(self.style.SUCCESS("✓ Canteen settings initialized"))

        # 2. Demo Users
        admin_user, created = User.objects.get_or_create(username='admin')
        if created:
            admin_user.set_password('admin123')
            admin_user.first_name = "Chef"
            admin_user.last_name = "Vikram"
            admin_user.email = "canteen.admin@campus.edu"
            admin_user.is_staff = True
            admin_user.is_superuser = True
            admin_user.save()
        profile_admin, _ = UserProfile.objects.get_or_create(user=admin_user)
        profile_admin.role = 'staff'
        profile_admin.phone_number = '9876500001'
        profile_admin.save()

        student_user, created = User.objects.get_or_create(username='student')
        if created:
            student_user.set_password('student123')
            student_user.first_name = "Rahul"
            student_user.last_name = "Sharma"
            student_user.email = "rahul.s@campus.edu"
            student_user.save()
        profile_student, _ = UserProfile.objects.get_or_create(user=student_user)
        profile_student.role = 'student'
        profile_student.student_id = "CS-2024-042"
        profile_student.phone_number = "9876500042"
        profile_student.hostel_or_department = "B-Block Hostel / CSE 3rd Year"
        profile_student.wallet_balance = Decimal('650.00')
        profile_student.save()

        self.stdout.write(self.style.SUCCESS("✓ Demo accounts initialized (admin/admin123 & student/student123)"))

        # 3. Categories
        cat_data = [
            {
                'name': 'Breakfast & Morning Bites',
                'slug': 'breakfast',
                'icon': 'bi-sun',
                'description': 'Freshly prepared morning classics, dosas, poha and stuffed parathas.',
                'order': 1,
            },
            {
                'name': 'Value Combos & Thalis',
                'slug': 'combos-thalis',
                'icon': 'bi-grid-fill',
                'description': 'Wholesome student budget lunch combos and deluxe thalis.',
                'order': 2,
            },
            {
                'name': 'Burgers, Rolls & Wraps',
                'slug': 'burgers-rolls',
                'icon': 'bi-badge-ad',
                'description': 'Crispy toasted burgers, kathi rolls, and grilled sandwiches.',
                'order': 3,
            },
            {
                'name': 'Quick Snacks & Street Bites',
                'slug': 'snacks',
                'icon': 'bi-fire',
                'description': 'Hot samosas, crispy fries, noodles, and chaat favorites.',
                'order': 4,
            },
            {
                'name': 'Hot & Chilled Beverages',
                'slug': 'beverages',
                'icon': 'bi-cup-hot',
                'description': 'Filter coffee, masala chai, thick cold coffee, and fresh coolers.',
                'order': 5,
            },
            {
                'name': 'Desserts & Bakery Treats',
                'slug': 'desserts',
                'icon': 'bi-cake2',
                'description': 'Choco lava cakes, warm brownies, ice cream, and muffins.',
                'order': 6,
            },
        ]

        categories = {}
        for c in cat_data:
            cat, _ = Category.objects.update_or_create(
                slug=c['slug'],
                defaults=c
            )
            categories[c['slug']] = cat

        # 4. Pickup Slots
        slots = [
            {'slot_time': '09:00 AM - 09:15 AM', 'slot_type': 'MORNING', 'max_capacity': 12, 'display_order': 1},
            {'slot_time': '12:30 PM - 12:45 PM', 'slot_type': 'LUNCH', 'max_capacity': 10, 'display_order': 2},
            {'slot_time': '12:45 PM - 01:00 PM', 'slot_type': 'LUNCH', 'max_capacity': 10, 'display_order': 3},
            {'slot_time': '01:00 PM - 01:15 PM', 'slot_type': 'LUNCH', 'max_capacity': 8, 'display_order': 4},
            {'slot_time': '01:15 PM - 01:30 PM', 'slot_type': 'LUNCH', 'max_capacity': 10, 'display_order': 5},
            {'slot_time': '04:30 PM - 04:45 PM', 'slot_type': 'EVENING', 'max_capacity': 15, 'display_order': 6},
            {'slot_time': '05:00 PM - 05:15 PM', 'slot_type': 'EVENING', 'max_capacity': 15, 'display_order': 7},
        ]
        for s in slots:
            PickupSlot.objects.update_or_create(slot_time=s['slot_time'], defaults=s)

        self.stdout.write(self.style.SUCCESS("✓ Pickup slots initialized"))

        # 5. Menu Items with Stock Quantities & Low-Stock Alerts
        items_data = [
            # Breakfast
            {
                'category': categories['breakfast'],
                'name': 'Crispy Masala Dosa',
                'description': 'Golden crisp rice crepe filled with spiced potato masala, served with coconut chutney and hot sambar.',
                'price': Decimal('60.00'),
                'dietary_type': 'VEG',
                'prep_time': 12,
                'image_url': 'https://images.unsplash.com/photo-1589301760014-d929f3979dbc?w=600&auto=format&fit=crop&q=80',
                'is_featured': True,
                'stock_quantity': 25,
                'low_stock_threshold': 5,
                'calories': 320,
            },
            {
                'category': categories['breakfast'],
                'name': 'Indori Poha with Sev',
                'description': 'Steamed flattened rice tossed with mustard seeds, turmeric, roasted peanuts, topped with crunchy Ratlami sev and lemon.',
                'price': Decimal('35.00'),
                'dietary_type': 'VEG',
                'prep_time': 8,
                'image_url': 'https://images.unsplash.com/photo-1626777552726-4a6b54c97e46?w=600&auto=format&fit=crop&q=80',
                'is_featured': False,
                'stock_quantity': 35,
                'low_stock_threshold': 6,
                'calories': 240,
            },
            {
                'category': categories['breakfast'],
                'name': 'Aloo Paratha with Curd & Butter',
                'description': '2 whole-wheat griddled flatbreads stuffed with spiced potato filling, served with fresh curd, pickle and butter.',
                'price': Decimal('70.00'),
                'dietary_type': 'VEG',
                'prep_time': 15,
                'image_url': 'https://images.unsplash.com/photo-1606471191009-63994c53433b?w=600&auto=format&fit=crop&q=80',
                'is_featured': True,
                'stock_quantity': 20,
                'low_stock_threshold': 5,
                'calories': 410,
            },
            {
                'category': categories['breakfast'],
                'name': 'Cheese Omelette with Butter Toast',
                'description': 'Fluffy two-egg omelette melted with cheddar cheese, served with two slices of golden buttered toast.',
                'price': Decimal('65.00'),
                'dietary_type': 'EGG',
                'prep_time': 10,
                'image_url': 'https://images.unsplash.com/photo-1525351484163-7529414344d8?w=600&auto=format&fit=crop&q=80',
                'is_featured': False,
                'stock_quantity': 18,
                'low_stock_threshold': 5,
                'calories': 380,
            },

            # Combos & Thalis
            {
                'category': categories['combos-thalis'],
                'name': 'Special Campus Mini Thali',
                'description': 'Dal Tadka, Paneer Butter Masala, 3 Butter Rotis, fragrant Jeera Rice, Salad, Pickle, and Sweet Gulab Jamun.',
                'price': Decimal('120.00'),
                'dietary_type': 'VEG',
                'prep_time': 15,
                'image_url': 'https://images.unsplash.com/photo-1626777552726-4a6b54c97e46?w=600&auto=format&fit=crop&q=80',
                'is_featured': True,
                'stock_quantity': 4, # Low stock on purpose to test alerts!
                'low_stock_threshold': 5,
                'calories': 680,
            },
            {
                'category': categories['combos-thalis'],
                'name': 'Chole Bhature (2 Pcs)',
                'description': 'Fluffy golden bhaturas served with robust spicy Punjabi chole, sliced onions, pickled chilies, and tangy mint dip.',
                'price': Decimal('90.00'),
                'dietary_type': 'VEG',
                'prep_time': 12,
                'image_url': 'https://images.unsplash.com/photo-1626132647523-66f5bf380027?w=600&auto=format&fit=crop&q=80',
                'is_featured': True,
                'stock_quantity': 22,
                'low_stock_threshold': 5,
                'calories': 550,
            },
            {
                'category': categories['combos-thalis'],
                'name': 'Rajma Chawal Bowl',
                'description': 'Comfort food classic: slow-cooked Jammu Rajma in rich spiced gravy served over steaming basmati rice with crispy papad.',
                'price': Decimal('85.00'),
                'dietary_type': 'VEG',
                'prep_time': 10,
                'image_url': 'https://images.unsplash.com/photo-1546833999-b9f581a1996d?w=600&auto=format&fit=crop&q=80',
                'is_featured': False,
                'stock_quantity': 28,
                'low_stock_threshold': 5,
                'calories': 480,
            },
            {
                'category': categories['combos-thalis'],
                'name': 'Chicken Biryani Combo',
                'description': 'Aromatic Hyderabadi dum chicken biryani layered with fragrant basmati rice, served with creamy mirchi ka salan and onion raita.',
                'price': Decimal('140.00'),
                'dietary_type': 'NON_VEG',
                'prep_time': 15,
                'image_url': 'https://images.unsplash.com/photo-1563379091339-03b21ab4a4f8?w=600&auto=format&fit=crop&q=80',
                'is_featured': True,
                'stock_quantity': 15,
                'low_stock_threshold': 5,
                'calories': 720,
            },

            # Burgers & Rolls
            {
                'category': categories['burgers-rolls'],
                'name': 'Crispy Veg Supreme Burger',
                'description': 'Crunchy potato-herb patty topped with melted cheese slice, crisp iceberg lettuce, fresh tomatoes, and spicy chipotle mayo.',
                'price': Decimal('75.00'),
                'dietary_type': 'VEG',
                'prep_time': 12,
                'image_url': 'https://images.unsplash.com/photo-1568901346375-23c9450c58cd?w=600&auto=format&fit=crop&q=80',
                'is_featured': True,
                'stock_quantity': 30,
                'low_stock_threshold': 5,
                'calories': 430,
            },
            {
                'category': categories['burgers-rolls'],
                'name': 'Paneer Tikka Kathi Roll',
                'description': 'Tandoor-charred marinated cottage cheese cubes tossed with bell peppers and tangy mint chutney wrapped in a flaky paratha.',
                'price': Decimal('85.00'),
                'dietary_type': 'VEG',
                'prep_time': 12,
                'image_url': 'https://images.unsplash.com/photo-1626777553635-be31e338c205?w=600&auto=format&fit=crop&q=80',
                'is_featured': True,
                'stock_quantity': 25,
                'low_stock_threshold': 5,
                'calories': 390,
            },
            {
                'category': categories['burgers-rolls'],
                'name': 'Double Egg Chicken Roll',
                'description': 'Flaky paratha coated with two griddled eggs, loaded with seasoned grilled chicken chunks, onion rings, and spicy roll sauce.',
                'price': Decimal('110.00'),
                'dietary_type': 'NON_VEG',
                'prep_time': 15,
                'image_url': 'https://images.unsplash.com/photo-1589302168068-964664d93dc0?w=600&auto=format&fit=crop&q=80',
                'is_featured': False,
                'stock_quantity': 16,
                'low_stock_threshold': 5,
                'calories': 520,
            },
            {
                'category': categories['burgers-rolls'],
                'name': 'Bombay Grilled Cheese Sandwich',
                'description': 'Triple-decker sandwich layered with cucumber, potatoes, beetroots, bell peppers, mozzarella cheese, and spicy coriander chutney.',
                'price': Decimal('70.00'),
                'dietary_type': 'VEG',
                'prep_time': 10,
                'image_url': 'https://images.unsplash.com/photo-1528735602780-2552fd46c7af?w=600&auto=format&fit=crop&q=80',
                'is_featured': False,
                'stock_quantity': 20,
                'low_stock_threshold': 5,
                'calories': 360,
            },

            # Snacks & Chaat
            {
                'category': categories['snacks'],
                'name': 'Punjabi Samosa with Chutney (2 Pcs)',
                'description': 'Crispy deep-fried pastry triangles packed with spiced potatoes and green peas, served with sweet tamarind and spicy mint chutneys.',
                'price': Decimal('30.00'),
                'dietary_type': 'VEG',
                'prep_time': 5,
                'image_url': 'https://images.unsplash.com/photo-1601050690597-df0568f70950?w=600&auto=format&fit=crop&q=80',
                'is_featured': False,
                'stock_quantity': 40,
                'low_stock_threshold': 10,
                'calories': 280,
            },
            {
                'category': categories['snacks'],
                'name': 'Peri-Peri French Fries',
                'description': 'Golden crisp potato fries tossed in fiery African peri-peri spice mix, served with garlic mayo dip.',
                'price': Decimal('60.00'),
                'dietary_type': 'VEG',
                'prep_time': 8,
                'image_url': 'https://images.unsplash.com/photo-1576107232684-1279f3908594?w=600&auto=format&fit=crop&q=80',
                'is_featured': True,
                'stock_quantity': 2, # Low stock to trigger alert!
                'low_stock_threshold': 5,
                'calories': 310,
            },
            {
                'category': categories['snacks'],
                'name': 'Veg Hakka Noodles',
                'description': 'Wok-tossed noodles with shredded cabbage, carrots, bell peppers, and spring onions seasoned with Indo-Chinese sauces.',
                'price': Decimal('75.00'),
                'dietary_type': 'VEG',
                'prep_time': 12,
                'image_url': 'https://images.unsplash.com/photo-1612927601601-6638404737ce?w=600&auto=format&fit=crop&q=80',
                'is_featured': False,
                'stock_quantity': 18,
                'low_stock_threshold': 5,
                'calories': 420,
            },
            {
                'category': categories['snacks'],
                'name': 'Steamed Veg Momos (6 Pcs)',
                'description': 'Tibetan-style thin-skinned steamed dumplings filled with finely minced garden vegetables, served with fire spicy red momo sauce.',
                'price': Decimal('65.00'),
                'dietary_type': 'VEG',
                'prep_time': 10,
                'image_url': 'https://images.unsplash.com/photo-1534422298391-e4f8c172dddb?w=600&auto=format&fit=crop&q=80',
                'is_featured': False,
                'stock_quantity': 25,
                'low_stock_threshold': 5,
                'calories': 260,
            },

            # Beverages
            {
                'category': categories['beverages'],
                'name': 'Thick Chilled Cold Coffee',
                'description': 'Rich blended espresso with chilled milk and chocolate drizzle, topped with cocoa powder.',
                'price': Decimal('50.00'),
                'dietary_type': 'BEV',
                'prep_time': 5,
                'image_url': 'https://images.unsplash.com/photo-1517701550927-30cf4ba1dba5?w=600&auto=format&fit=crop&q=80',
                'is_featured': True,
                'stock_quantity': 50,
                'low_stock_threshold': 10,
                'calories': 210,
            },
            {
                'category': categories['beverages'],
                'name': 'Desi Masala Cutting Chai',
                'description': 'Strong Indian tea brewed with crushed ginger, cardamom, cloves, and whole milk.',
                'price': Decimal('20.00'),
                'dietary_type': 'BEV',
                'prep_time': 5,
                'image_url': 'https://images.unsplash.com/photo-1544787219-7f47ccb76574?w=600&auto=format&fit=crop&q=80',
                'is_featured': False,
                'stock_quantity': 60,
                'low_stock_threshold': 10,
                'calories': 90,
            },
            {
                'category': categories['beverages'],
                'name': 'Fresh Lemon Iced Tea',
                'description': 'Refreshing cold black tea infused with natural fresh lemon juice and fresh mint sprigs.',
                'price': Decimal('40.00'),
                'dietary_type': 'BEV',
                'prep_time': 4,
                'image_url': 'https://images.unsplash.com/photo-1556679343-c7306c1976bc?w=600&auto=format&fit=crop&q=80',
                'is_featured': False,
                'stock_quantity': 30,
                'low_stock_threshold': 8,
                'calories': 110,
            },
            {
                'category': categories['beverages'],
                'name': 'Oreo KitKat Thick Shake',
                'description': 'Decadent shake blended with crushed Oreos, crunchy KitKat bars, vanilla cream, and chocolate syrup.',
                'price': Decimal('80.00'),
                'dietary_type': 'BEV',
                'prep_time': 7,
                'image_url': 'https://images.unsplash.com/photo-1572490122747-3968b75cc699?w=600&auto=format&fit=crop&q=80',
                'is_featured': True,
                'stock_quantity': 24,
                'low_stock_threshold': 5,
                'calories': 460,
            },

            # Desserts
            {
                'category': categories['desserts'],
                'name': 'Warm Sizzling Choco Brownie',
                'description': 'Rich dark chocolate fudge brownie served hot with a scoop of vanilla ice cream and hot chocolate sauce.',
                'price': Decimal('75.00'),
                'dietary_type': 'VEG',
                'prep_time': 6,
                'image_url': 'https://images.unsplash.com/photo-1606313564200-e75d5e30476c?w=600&auto=format&fit=crop&q=80',
                'is_featured': True,
                'stock_quantity': 15,
                'low_stock_threshold': 5,
                'calories': 380,
            },
            {
                'category': categories['desserts'],
                'name': 'Hot Gulab Jamun (2 Pcs)',
                'description': 'Soft khoya milk dumplings fried to golden brown and soaked in fragrant rose-cardamom sugar syrup.',
                'price': Decimal('40.00'),
                'dietary_type': 'VEG',
                'prep_time': 3,
                'image_url': 'https://images.unsplash.com/photo-1589301760014-d929f3979dbc?w=600&auto=format&fit=crop&q=80',
                'is_featured': False,
                'stock_quantity': 35,
                'low_stock_threshold': 8,
                'calories': 290,
            },
        ]

        saved_items = {}
        for item_data in items_data:
            item, _ = MenuItem.objects.update_or_create(
                name=item_data['name'],
                defaults=item_data
            )
            saved_items[item.name] = item

        self.stdout.write(self.style.SUCCESS(f"✓ {len(items_data)} menu items with stock tracking initialized"))

        # 6. Student Food Reviews & Ratings
        review_samples = [
            (saved_items['Crispy Masala Dosa'], 5, "Crispy, authentic, and piping hot sambar! Best breakfast on campus."),
            (saved_items['Thick Chilled Cold Coffee'], 5, "Super rich and thick! Perfect after a 3-hour lab."),
            (saved_items['Peri-Peri French Fries'], 5, "Extra crispy and peri-peri seasoning was spot-on!"),
            (saved_items['Special Campus Mini Thali'], 4, "Great portion size for ₹120, paneer was soft and fresh."),
            (saved_items['Paneer Tikka Kathi Roll'], 5, "Flaky paratha and smoky paneer filling. Must try!"),
            (saved_items['Punjabi Samosa with Chutney (2 Pcs)'], 4, "Budget-friendly at ₹30 and always fresh."),
        ]
        for item, rating, comment in review_samples:
            FoodReview.objects.update_or_create(
                user=student_user,
                menu_item=item,
                defaults={'rating': rating, 'comment': comment}
            )
        self.stdout.write(self.style.SUCCESS("✓ Sample student reviews & ratings populated"))

        # 7. Student Favourites
        for fav_name in ['Thick Chilled Cold Coffee', 'Crispy Veg Supreme Burger', 'Paneer Tikka Kathi Roll']:
            if fav_name in saved_items:
                FavoriteItem.objects.get_or_create(user=student_user, menu_item=saved_items[fav_name])
        self.stdout.write(self.style.SUCCESS("✓ Demo favorites populated"))

        # 8. Sample Orders
        Order.objects.filter(user=student_user).delete()

        # Order 1: Ready for pickup (with unique QR code ready)
        order1 = Order.objects.create(
            order_token="T-101",
            order_number="ORD-20261122-1001",
            user=student_user,
            status="READY",
            total_amount=Decimal('125.00'),
            pickup_time="Today at 12:45 PM - 01:00 PM",
            payment_method="WALLET",
            payment_status="PAID",
            special_instructions="Extra mint chutney for the sandwich please!",
            canteen_notes="Packed in bag #3. Ready at counter 2.",
        )
        s_item = saved_items['Bombay Grilled Cheese Sandwich']
        c_item = saved_items['Thick Chilled Cold Coffee']
        OrderItem.objects.create(order=order1, menu_item=s_item, item_name=s_item.name, price=s_item.price, quantity=1, subtotal=s_item.price)
        OrderItem.objects.create(order=order1, menu_item=c_item, item_name=c_item.name, price=c_item.price, quantity=1, subtotal=c_item.price)

        # Order 2: In Kitchen Preparing (for live queue tracking)
        order2 = Order.objects.create(
            order_token="T-102",
            order_number="ORD-20261122-1002",
            user=student_user,
            status="PREPARING",
            total_amount=Decimal('135.00'),
            pickup_time="Today at 01:15 PM - 01:30 PM",
            payment_method="UPI",
            payment_status="PAID",
            special_instructions="Make fries extra spicy with peri-peri.",
        )
        b_item = saved_items['Crispy Veg Supreme Burger']
        f_item = saved_items['Peri-Peri French Fries']
        OrderItem.objects.create(order=order2, menu_item=b_item, item_name=b_item.name, price=b_item.price, quantity=1, subtotal=b_item.price)
        OrderItem.objects.create(order=order2, menu_item=f_item, item_name=f_item.name, price=f_item.price, quantity=1, subtotal=f_item.price, special_notes="Extra spicy")

        # Order 3: Completed past order
        order3 = Order.objects.create(
            order_token="T-098",
            order_number="ORD-20261122-0998",
            user=student_user,
            status="COMPLETED",
            total_amount=Decimal('90.00'),
            pickup_time="Today at 11:30 AM",
            payment_method="CASH",
            payment_status="PAID",
            collected_at=timezone.now() - datetime.timedelta(hours=2)
        )
        ch_item = saved_items['Chole Bhature (2 Pcs)']
        OrderItem.objects.create(order=order3, menu_item=ch_item, item_name=ch_item.name, price=ch_item.price, quantity=1, subtotal=ch_item.price)

        self.stdout.write(self.style.SUCCESS("✓ Sample demo orders created"))
        self.stdout.write(self.style.SUCCESS("All upgraded features successfully seeded!"))
