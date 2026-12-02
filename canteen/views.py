import datetime
from decimal import Decimal
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.http import JsonResponse
from django.utils import timezone
from django.db import models, transaction
from django.db.models import Sum, Count, Avg, Q
from django.views.decorators.http import require_POST

from .models import (
    UserProfile, Category, MenuItem, CartItem, Order, OrderItem,
    CanteenSetting, FoodReview, PickupSlot, FavoriteItem
)
from .forms import (
    StudentRegistrationForm, UserProfileUpdateForm, MenuItemForm,
    CategoryForm, CanteenSettingForm, FoodReviewForm
)


# Helper: Check if user is staff or canteen manager
def is_canteen_staff(user):
    if not user.is_authenticated:
        return False
    if user.is_staff or user.is_superuser:
        return True
    try:
        return user.profile.role == 'staff'
    except (UserProfile.DoesNotExist, AttributeError):
        return False


# Helper: Get or initialize session key
def get_session_key(request):
    if not request.session.session_key:
        request.session.save()
    return request.session.session_key


# Helper: Get cart items for current user or session
def get_user_cart(request):
    if request.user.is_authenticated:
        return CartItem.objects.filter(user=request.user).select_related('menu_item')
    session_key = get_session_key(request)
    return CartItem.objects.filter(session_key=session_key).select_related('menu_item')


# Helper: Merge session cart into user cart after login
def merge_cart(request, user):
    session = getattr(request, 'session', None)
    if not session:
        return
    session_key = getattr(session, 'session_key', None)
    if session_key:
        session_items = CartItem.objects.filter(session_key=session_key)
        for item in session_items:
            existing = CartItem.objects.filter(user=user, menu_item=item.menu_item).first()
            if existing:
                existing.quantity += item.quantity
                existing.save()
                item.delete()
            else:
                item.user = user
                item.session_key = None
                item.save()


# -------------------------------------------------------------
# Public & Student Views
# -------------------------------------------------------------

def home(request):
    categories = Category.objects.filter(is_active=True).order_by('order', 'name')
    featured_items = MenuItem.objects.filter(is_available=True, is_featured=True).select_related('category')[:6]
    popular_items = MenuItem.objects.filter(is_available=True).select_related('category')[:8]
    
    # Active orders for logged in student
    active_orders = []
    if request.user.is_authenticated:
        active_orders = Order.objects.filter(
            user=request.user,
            status__in=['PLACED', 'CONFIRMED', 'PREPARING', 'READY']
        ).order_by('-created_at')[:3]

    # Budget shortcut counts
    budget_30_count = MenuItem.objects.filter(is_available=True, price__lte=30).count()
    budget_50_count = MenuItem.objects.filter(is_available=True, price__lte=50).count()
    budget_100_count = MenuItem.objects.filter(is_available=True, price__lte=100).count()

    # Live LED Counter Board tokens
    ready_tokens = list(Order.objects.filter(status='READY').order_by('-updated_at').values_list('order_token', flat=True)[:5])
    prep_tokens = list(Order.objects.filter(status__in=['PLACED', 'CONFIRMED', 'PREPARING']).order_by('-created_at').values_list('order_token', flat=True)[:5])
    if not ready_tokens:
        ready_tokens = ['T-104', 'T-106', 'T-108']
    if not prep_tokens:
        prep_tokens = ['T-109', 'T-111', 'T-112', 'T-115']

    context = {
        'categories': categories,
        'featured_items': featured_items,
        'popular_items': popular_items,
        'active_orders': active_orders,
        'budget_30_count': budget_30_count,
        'budget_50_count': budget_50_count,
        'budget_100_count': budget_100_count,
        'ready_tokens': ready_tokens,
        'prep_tokens': prep_tokens,
    }
    return render(request, 'home.html', context)


def menu_view(request):
    categories = Category.objects.filter(is_active=True).order_by('order', 'name')
    items = MenuItem.objects.select_related('category').all()

    # Search query
    query = request.GET.get('q', '').strip()
    if query:
        items = items.filter(
            Q(name__icontains=query) |
            Q(description__icontains=query) |
            Q(category__name__icontains=query)
        )

    # Category filter
    category_slug = request.GET.get('category', '').strip()
    selected_category = None
    if category_slug:
        selected_category = get_object_or_404(Category, slug=category_slug)
        items = items.filter(category=selected_category)

    # Dietary filter
    dietary = request.GET.get('dietary', '').strip()
    if dietary in ['VEG', 'NON_VEG', 'EGG', 'BEV']:
        items = items.filter(dietary_type=dietary)

    # Budget filter (₹30, ₹50, ₹100)
    budget = request.GET.get('budget', '').strip()
    if budget in ['30', '50', '100']:
        items = items.filter(price__lte=Decimal(budget))

    # Favourites filter
    only_favorites = request.GET.get('favorites')
    if only_favorites == '1' and request.user.is_authenticated:
        favorite_item_ids = FavoriteItem.objects.filter(user=request.user).values_list('menu_item_id', flat=True)
        items = items.filter(id__in=favorite_item_ids)

    # Availability filter
    only_available = request.GET.get('available')
    if only_available == '1':
        items = items.filter(is_available=True)

    # Sorting
    sort_by = request.GET.get('sort', 'category')
    if sort_by == 'price_asc':
        items = items.order_by('price')
    elif sort_by == 'price_desc':
        items = items.order_by('-price')
    elif sort_by == 'prep_asc':
        items = items.order_by('prep_time')
    elif sort_by == 'name':
        items = items.order_by('name')
    elif sort_by == 'rating':
        items = items.annotate(avg_r=Avg('reviews__rating')).order_by('-avg_r', 'name')
    else:
        items = items.order_by('category__order', '-is_available', 'name')

    context = {
        'categories': categories,
        'items': items,
        'selected_category': selected_category,
        'query': query,
        'dietary': dietary,
        'budget': budget,
        'sort_by': sort_by,
        'only_available': only_available,
        'only_favorites': only_favorites,
    }
    return render(request, 'menu.html', context)


def item_detail(request, slug):
    item = get_object_or_404(MenuItem.objects.select_related('category'), slug=slug)
    related_items = MenuItem.objects.filter(
        category=item.category,
        is_available=True
    ).exclude(id=item.id)[:4]

    reviews = item.reviews.select_related('user').all()
    review_form = FoodReviewForm()

    # Check if student has already reviewed
    user_review = None
    if request.user.is_authenticated:
        user_review = reviews.filter(user=request.user).first()

    context = {
        'item': item,
        'related_items': related_items,
        'reviews': reviews,
        'review_form': review_form,
        'user_review': user_review,
    }
    return render(request, 'item_detail.html', context)


@login_required
@require_POST
def add_review(request, item_id):
    item = get_object_or_404(MenuItem, id=item_id)
    form = FoodReviewForm(request.POST)
    if form.is_valid():
        review, created = FoodReview.objects.update_or_create(
            user=request.user,
            menu_item=item,
            defaults={
                'rating': form.cleaned_data['rating'],
                'comment': form.cleaned_data['comment']
            }
        )
        if created:
            messages.success(request, f"Thank you for rating {item.name}!")
        else:
            messages.success(request, f"Your review for {item.name} was updated.")
    else:
        messages.error(request, "Please provide a valid rating and review.")

    return redirect('item_detail', slug=item.slug)


@login_required
@require_POST
def toggle_favorite(request, item_id):
    item = get_object_or_404(MenuItem, id=item_id)
    favorite = FavoriteItem.objects.filter(user=request.user, menu_item=item).first()
    
    if favorite:
        favorite.delete()
        is_favorite = False
        message = f"Removed {item.name} from your favourites."
    else:
        FavoriteItem.objects.create(user=request.user, menu_item=item)
        is_favorite = True
        message = f"Added {item.name} to your favourites!"

    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        return JsonResponse({
            'status': 'success',
            'is_favorite': is_favorite,
            'item_id': item.id,
            'message': message,
        })

    messages.info(request, message)
    next_url = request.POST.get('next') or request.META.get('HTTP_REFERER') or 'menu'
    return redirect(next_url)


@login_required
def favorite_items_view(request):
    favorite_items = MenuItem.objects.filter(favorited_by__user=request.user).select_related('category')
    return render(request, 'favorites.html', {'favorite_items': favorite_items})


# -------------------------------------------------------------
# Cart Management
# -------------------------------------------------------------

def cart_view(request):
    cart_items = get_user_cart(request)
    subtotal = sum(item.subtotal for item in cart_items)
    max_prep_time = max([item.menu_item.prep_time for item in cart_items], default=15)
    
    settings = CanteenSetting.get_settings()
    tax_amount = (subtotal * settings.tax_percent) / Decimal(100)
    total_amount = subtotal + tax_amount

    context = {
        'cart_items': cart_items,
        'subtotal': subtotal,
        'tax_amount': tax_amount,
        'total_amount': total_amount,
        'max_prep_time': max_prep_time,
    }
    return render(request, 'cart.html', context)


@require_POST
def add_to_cart(request, item_id):
    menu_item = get_object_or_404(MenuItem, id=item_id)
    
    if not menu_item.is_available or menu_item.stock_quantity == 0:
        if request.headers.get('x-requested-with') == 'XMLHttpRequest':
            return JsonResponse({'status': 'error', 'message': 'This item is currently sold out!'}, status=400)
        messages.error(request, f"{menu_item.name} is currently out of stock.")
        return redirect('menu')

    try:
        qty = int(request.POST.get('quantity', 1))
        if qty < 1:
            qty = 1
    except ValueError:
        qty = 1

    # Check stock limit
    if qty > menu_item.stock_quantity:
        qty = menu_item.stock_quantity
        messages.warning(request, f"Only {menu_item.stock_quantity} portion(s) available in stock.")

    notes = request.POST.get('special_notes', '').strip()

    if request.user.is_authenticated:
        cart_item, created = CartItem.objects.get_or_create(
            user=request.user,
            menu_item=menu_item,
            defaults={'quantity': qty, 'special_notes': notes}
        )
        if not created:
            cart_item.quantity += qty
            if cart_item.quantity > menu_item.stock_quantity:
                cart_item.quantity = menu_item.stock_quantity
            if notes:
                cart_item.special_notes = notes
            cart_item.save()
        total_count = sum(item.quantity for item in CartItem.objects.filter(user=request.user))
    else:
        session_key = get_session_key(request)
        cart_item, created = CartItem.objects.get_or_create(
            session_key=session_key,
            menu_item=menu_item,
            defaults={'quantity': qty, 'special_notes': notes}
        )
        if not created:
            cart_item.quantity += qty
            if cart_item.quantity > menu_item.stock_quantity:
                cart_item.quantity = menu_item.stock_quantity
            if notes:
                cart_item.special_notes = notes
            cart_item.save()
        total_count = sum(item.quantity for item in CartItem.objects.filter(session_key=session_key))

    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        return JsonResponse({
            'status': 'success',
            'message': f"Added {menu_item.name} to cart!",
            'cart_count': total_count,
            'item_name': menu_item.name,
        })

    messages.success(request, f"Added {qty}x {menu_item.name} to your cart!")
    next_url = request.POST.get('next')
    if next_url:
        return redirect(next_url)
    return redirect('cart')


@require_POST
def update_cart_item(request, cart_item_id):
    cart_items = get_user_cart(request)
    cart_item = get_object_or_404(cart_items, id=cart_item_id)

    action = request.POST.get('action')
    if action == 'increment':
        if cart_item.quantity < cart_item.menu_item.stock_quantity:
            cart_item.quantity += 1
            cart_item.save()
        else:
            if request.headers.get('x-requested-with') == 'XMLHttpRequest':
                return JsonResponse({'status': 'warning', 'message': f'Only {cart_item.menu_item.stock_quantity} available in kitchen!'}, status=400)
    elif action == 'decrement':
        if cart_item.quantity > 1:
            cart_item.quantity -= 1
            cart_item.save()
        else:
            cart_item.delete()
    elif action == 'remove':
        cart_item.delete()
    elif action == 'set_quantity':
        try:
            qty = int(request.POST.get('quantity', 1))
            if qty > cart_item.menu_item.stock_quantity:
                qty = cart_item.menu_item.stock_quantity
            if qty > 0:
                cart_item.quantity = qty
                cart_item.save()
            else:
                cart_item.delete()
        except ValueError:
            pass

    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        updated_cart = get_user_cart(request)
        subtotal = sum(i.subtotal for i in updated_cart)
        total_count = sum(i.quantity for i in updated_cart)
        return JsonResponse({
            'status': 'success',
            'cart_count': total_count,
            'subtotal': float(subtotal),
            'item_subtotal': float(cart_item.subtotal) if cart_item.id else 0,
            'item_qty': cart_item.quantity if cart_item.id else 0,
        })

    return redirect('cart')


# -------------------------------------------------------------
# Checkout, Pickup Slot Booking & Order Placement
# -------------------------------------------------------------

@login_required
def checkout_view(request):
    # Ensure any session cart items are merged first
    merge_cart(request, request.user)

    cart_items = CartItem.objects.filter(user=request.user).select_related('menu_item')
    if not cart_items.exists():
        messages.warning(request, "Your cart is empty. Add food items before checking out!")
        return redirect('menu')

    # Verify stock availability for all items in cart
    out_of_stock_errors = []
    for item in cart_items:
        if not item.menu_item.is_available or item.menu_item.stock_quantity == 0:
            out_of_stock_errors.append(f"{item.menu_item.name} is completely sold out.")
        elif item.quantity > item.menu_item.stock_quantity:
            out_of_stock_errors.append(f"{item.menu_item.name} only has {item.menu_item.stock_quantity} left in stock (you have {item.quantity}).")

    if out_of_stock_errors:
        for err in out_of_stock_errors:
            messages.error(request, err)
        return redirect('cart')

    subtotal = sum(item.subtotal for item in cart_items)
    settings = CanteenSetting.get_settings()
    tax_amount = (subtotal * settings.tax_percent) / Decimal(100)
    total_amount = subtotal + tax_amount
    max_prep_time = max([item.menu_item.prep_time for item in cart_items], default=15)

    # 1. Fetch Configured Pickup Slots from Database
    active_slots = PickupSlot.objects.filter(is_active=True).order_by('display_order', 'slot_time')
    slots_data = []
    for s in active_slots:
        spots_left = s.spots_remaining_today()
        slots_data.append({
            'id': s.id,
            'label': s.slot_time,
            'type': s.get_slot_type_display(),
            'spots_left': spots_left,
            'is_full': spots_left <= 0,
            'value': f"Today at {s.slot_time}",
        })

    # 2. Dynamic ASAP interval slots based on current time + prep
    now = timezone.localtime(timezone.now())
    asap_time = now + datetime.timedelta(minutes=max_prep_time)
    asap_slot = {
        'label': f"ASAP (~{max_prep_time} mins) - {asap_time.strftime('%I:%M %p')}",
        'value': f"Today at {asap_time.strftime('%I:%M %p')} (ASAP)",
        'spots_left': 99,
        'is_full': False,
    }

    user_profile, _ = UserProfile.objects.get_or_create(user=request.user)

    if request.method == 'POST':
        pickup_time = request.POST.get('pickup_time', '').strip()
        custom_pickup = request.POST.get('custom_pickup_time', '').strip()
        if custom_pickup:
            pickup_time = f"Today at {custom_pickup}"

        if not pickup_time:
            pickup_time = asap_slot['value']

        payment_method = request.POST.get('payment_method', 'CASH')
        special_instructions = request.POST.get('special_instructions', '').strip()

        # Check Campus Wallet Balance
        if payment_method == 'WALLET' and user_profile.wallet_balance < total_amount:
            messages.error(request, f"Insufficient campus wallet balance! Available: ₹{user_profile.wallet_balance}. Please choose UPI or Pay at Counter.")
            return render(request, 'checkout.html', {
                'cart_items': cart_items,
                'subtotal': subtotal,
                'tax_amount': tax_amount,
                'total_amount': total_amount,
                'max_prep_time': max_prep_time,
                'asap_slot': asap_slot,
                'slots_data': slots_data,
                'user_profile': user_profile,
            })

        with transaction.atomic():
            payment_status = 'PENDING'
            if payment_method == 'WALLET':
                user_profile.wallet_balance -= total_amount
                user_profile.save()
                payment_status = 'PAID'
            elif payment_method == 'UPI':
                payment_status = 'PAID'

            # Create Order with guaranteed collision-free unique token & order number
            order = Order.objects.create(
                order_token=Order.generate_token(),
                order_number=Order.generate_order_number(),
                user=request.user,
                status='PLACED',
                total_amount=total_amount,
                pickup_time=pickup_time,
                payment_method=payment_method,
                payment_status=payment_status,
                special_instructions=special_instructions,
            )

            # Create Order Items and AUTOMATICALLY DECREMENT STOCK
            for item in cart_items:
                OrderItem.objects.create(
                    order=order,
                    menu_item=item.menu_item,
                    item_name=item.menu_item.name,
                    price=item.menu_item.price,
                    quantity=item.quantity,
                    subtotal=item.subtotal,
                    special_notes=item.special_notes,
                )

                # Decrement inventory stock
                menu_item = item.menu_item
                if menu_item.stock_quantity >= item.quantity:
                    menu_item.stock_quantity -= item.quantity
                else:
                    menu_item.stock_quantity = 0

                # Auto mark sold out if stock hits 0
                if menu_item.stock_quantity == 0:
                    menu_item.is_available = False

                menu_item.save(update_fields=['stock_quantity', 'is_available'])

            # Clear Cart
            cart_items.delete()

        messages.success(request, f"Order placed successfully! Your pickup token is {order.order_token}.")
        return redirect('order_success', order_number=order.order_number)

    context = {
        'cart_items': cart_items,
        'subtotal': subtotal,
        'tax_amount': tax_amount,
        'total_amount': total_amount,
        'max_prep_time': max_prep_time,
        'asap_slot': asap_slot,
        'slots_data': slots_data,
        'user_profile': user_profile,
    }
    return render(request, 'checkout.html', context)


@login_required
def order_success(request, order_number):
    order = get_object_or_404(Order.objects.select_related('user'), order_number=order_number, user=request.user)
    queue_info = order.get_queue_info()
    return render(request, 'order_success.html', {'order': order, 'queue_info': queue_info})


@login_required
def order_detail(request, order_number):
    if is_canteen_staff(request.user):
        order = get_object_or_404(Order.objects.select_related('user', 'user__profile'), order_number=order_number)
    else:
        order = get_object_or_404(Order.objects.select_related('user', 'user__profile'), order_number=order_number, user=request.user)

    items = order.items.select_related('menu_item').all()
    queue_info = order.get_queue_info()

    context = {
        'order': order,
        'items': items,
        'queue_info': queue_info,
        'is_staff': is_canteen_staff(request.user),
    }
    return render(request, 'order_detail.html', context)


# Live Queue Status JSON Endpoint for Auto-Polling
@login_required
def order_live_queue_api(request, order_number):
    if is_canteen_staff(request.user):
        order = get_object_or_404(Order, order_number=order_number)
    else:
        order = get_object_or_404(Order, order_number=order_number, user=request.user)

    queue_info = order.get_queue_info()
    return JsonResponse({
        'status': order.status,
        'status_display': order.get_status_display(),
        'badge_color': order.badge_color,
        'status_step': order.status_step,
        'orders_ahead': queue_info['orders_ahead'],
        'estimated_wait_mins': queue_info['estimated_wait_mins'],
        'status_label': queue_info['status_label'],
        'is_ready': order.status == 'READY',
        'is_completed': order.status == 'COMPLETED',
        'is_cancelled': order.status == 'CANCELLED',
        'can_cancel': order.can_cancel,
        'pickup_time': order.pickup_time,
    })


@login_required
def order_history(request):
    orders = Order.objects.filter(user=request.user).order_by('-created_at')
    active_orders = orders.filter(status__in=['PLACED', 'CONFIRMED', 'PREPARING', 'READY'])
    past_orders = orders.exclude(status__in=['PLACED', 'CONFIRMED', 'PREPARING', 'READY'])

    context = {
        'active_orders': active_orders,
        'past_orders': past_orders,
    }
    return render(request, 'order_history.html', context)


@login_required
@require_POST
def cancel_order(request, order_number):
    order = get_object_or_404(Order, order_number=order_number, user=request.user)
    if not order.can_cancel:
        messages.error(request, "This order cannot be cancelled because the kitchen has already started cooking!")
        return redirect('order_detail', order_number=order.order_number)

    order.status = 'CANCELLED'
    
    # 1. Restore Stock Quantities Automatically
    for item in order.items.all():
        if item.menu_item:
            item.menu_item.stock_quantity += item.quantity
            if item.menu_item.stock_quantity > 0:
                item.menu_item.is_available = True
            item.menu_item.save(update_fields=['stock_quantity', 'is_available'])

    # 2. Refund wallet if paid by wallet
    if order.payment_method == 'WALLET' and order.payment_status == 'PAID':
        profile = request.user.profile
        profile.wallet_balance += order.total_amount
        profile.save()
        order.payment_status = 'REFUNDED'
        messages.info(request, f"₹{order.total_amount} has been refunded to your Campus Wallet.")

    order.save()
    messages.success(request, f"Order {order.order_token} has been cancelled and food stock restored.")
    return redirect('order_history')


@login_required
@require_POST
def reorder_items(request, order_number):
    order = get_object_or_404(Order, order_number=order_number, user=request.user)
    count = 0
    unavailable_items = []

    for item in order.items.all():
        if item.menu_item and item.menu_item.is_available and item.menu_item.stock_quantity > 0:
            qty_to_add = min(item.quantity, item.menu_item.stock_quantity)
            cart_item, created = CartItem.objects.get_or_create(
                user=request.user,
                menu_item=item.menu_item,
                defaults={'quantity': qty_to_add, 'special_notes': item.special_notes}
            )
            if not created:
                cart_item.quantity += qty_to_add
                if cart_item.quantity > item.menu_item.stock_quantity:
                    cart_item.quantity = item.menu_item.stock_quantity
                cart_item.save()
            count += 1
        elif item.menu_item:
            unavailable_items.append(item.item_name)

    if count > 0:
        if unavailable_items:
            messages.warning(request, f"Added available dishes. Note: {', '.join(unavailable_items)} were out of stock.")
        else:
            messages.success(request, f"Re-ordered all items from Token {order.order_token} to your cart!")
        return redirect('cart')
    else:
        messages.error(request, "The dishes from this past order are currently out of stock.")
        return redirect('order_history')


# -------------------------------------------------------------
# Student Profile & Wallet
# -------------------------------------------------------------

@login_required
def profile_view(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)

    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'topup_wallet':
            try:
                amount = Decimal(request.POST.get('topup_amount', 0))
                if amount > 0:
                    profile.wallet_balance += amount
                    profile.save()
                    messages.success(request, f"Successfully credited ₹{amount} to your Campus Wallet! New balance: ₹{profile.wallet_balance}")
                else:
                    messages.error(request, "Please enter a valid top-up amount.")
            except Exception:
                messages.error(request, "Invalid top-up value.")
            return redirect('profile')
        else:
            form = UserProfileUpdateForm(request.POST, instance=profile, user=request.user)
            if form.is_valid():
                request.user.first_name = form.cleaned_data['first_name']
                request.user.last_name = form.cleaned_data['last_name']
                request.user.email = form.cleaned_data['email']
                request.user.save()
                form.save()
                messages.success(request, "Your profile details have been updated successfully.")
                return redirect('profile')
    else:
        form = UserProfileUpdateForm(instance=profile, user=request.user)

    total_orders = Order.objects.filter(user=request.user).count()
    completed_orders = Order.objects.filter(user=request.user, status='COMPLETED').count()
    favorite_count = FavoriteItem.objects.filter(user=request.user).count()

    context = {
        'form': form,
        'profile': profile,
        'total_orders': total_orders,
        'completed_orders': completed_orders,
        'favorite_count': favorite_count,
    }
    return render(request, 'auth/profile.html', context)


# -------------------------------------------------------------
# Authentication: Register, Login, Logout
# -------------------------------------------------------------

def register_view(request):
    if request.user.is_authenticated:
        return redirect('home')

    if request.method == 'POST':
        form = StudentRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.set_password(form.cleaned_data['password'])
            user.save()

            UserProfile.objects.create(
                user=user,
                role='student',
                student_id=form.cleaned_data['student_id'],
                phone_number=form.cleaned_data['phone_number'],
                hostel_or_department=form.cleaned_data['hostel_or_department'],
                wallet_balance=Decimal('500.00'),  # Welcome ₹500 campus credit!
            )

            login(request, user)
            merge_cart(request, user)
            messages.success(request, f"Welcome to Campus Canteen, {user.first_name}! A ₹500 welcome bonus has been added to your Campus Wallet.")
            return redirect('home')
    else:
        form = StudentRegistrationForm()

    return render(request, 'auth/register.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('home')

    next_url = request.GET.get('next') or request.POST.get('next') or 'home'

    if request.method == 'POST':
        # Check for demo login action
        demo_role = request.POST.get('demo_login')
        if demo_role == 'student':
            user = authenticate(request, username='student', password='student123')
            if user:
                login(request, user)
                merge_cart(request, user)
                messages.success(request, "Logged in as Demo Student (Rahul Sharma)!")
                return redirect(next_url)
        elif demo_role == 'staff':
            user = authenticate(request, username='admin', password='admin123')
            if user:
                login(request, user)
                messages.success(request, "Logged in as Canteen Manager / Staff!")
                return redirect('canteen_dashboard')

        # Normal login
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '').strip()

        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            merge_cart(request, user)
            messages.success(request, f"Welcome back, {user.first_name or user.username}!")
            if is_canteen_staff(user) and next_url == 'home':
                return redirect('canteen_dashboard')
            return redirect(next_url)
        else:
            messages.error(request, "Invalid username or password. Please try again.")

    return render(request, 'auth/login.html', {'next': next_url})


def logout_view(request):
    logout(request)
    messages.info(request, "You have been logged out safely.")
    return redirect('home')


# -------------------------------------------------------------
# Canteen Staff / Admin Portal Views
# -------------------------------------------------------------

@user_passes_test(is_canteen_staff, login_url='login')
def canteen_dashboard(request):
    status_filter = request.GET.get('status', 'ACTIVE')
    search_query = request.GET.get('q', '').strip()

    orders_qs = Order.objects.select_related('user', 'user__profile').prefetch_related('items').all()

    if search_query:
        orders_qs = orders_qs.filter(
            Q(order_token__icontains=search_query) |
            Q(order_number__icontains=search_query) |
            Q(user__username__icontains=search_query) |
            Q(user__first_name__icontains=search_query) |
            Q(user__profile__student_id__icontains=search_query)
        )

    # Today's date
    today = timezone.localdate()
    today_orders = Order.objects.filter(created_at__date=today)
    
    today_revenue = today_orders.filter(status__in=['COMPLETED', 'READY', 'PREPARING', 'CONFIRMED']).aggregate(Sum('total_amount'))['total_amount__sum'] or Decimal('0.00')
    today_count = today_orders.count()
    active_in_kitchen = Order.objects.filter(status__in=['CONFIRMED', 'PREPARING']).count()
    ready_count = Order.objects.filter(status='READY').count()
    new_orders_count = Order.objects.filter(status='PLACED').count()

    # Low Stock Items Alert
    all_menu_items = MenuItem.objects.select_related('category').all()
    low_stock_items = [item for item in all_menu_items if item.stock_quantity <= item.low_stock_threshold]

    # Top Popular Items for Dashboard Card
    top_popular_items = OrderItem.objects.values('item_name').annotate(
        total_qty=Sum('quantity'),
        total_rev=Sum('subtotal')
    ).order_by('-total_qty')[:5]

    # Filtered queryset for display
    if status_filter == 'ACTIVE':
        orders = orders_qs.filter(status__in=['PLACED', 'CONFIRMED', 'PREPARING', 'READY']).order_by('created_at')
    elif status_filter == 'ALL':
        orders = orders_qs.order_by('-created_at')[:50]
    elif status_filter in ['PLACED', 'CONFIRMED', 'PREPARING', 'READY', 'COMPLETED', 'CANCELLED']:
        orders = orders_qs.filter(status=status_filter).order_by('-created_at')
    else:
        orders = orders_qs.filter(status__in=['PLACED', 'CONFIRMED', 'PREPARING', 'READY']).order_by('created_at')

    # Grouped for Kitchen Kanban Board view
    placed_orders = orders_qs.filter(status='PLACED').order_by('created_at')
    confirmed_orders = orders_qs.filter(status='CONFIRMED').order_by('created_at')
    preparing_orders = orders_qs.filter(status='PREPARING').order_by('created_at')
    ready_orders = orders_qs.filter(status='READY').order_by('created_at')

    context = {
        'orders': orders,
        'placed_orders': placed_orders,
        'confirmed_orders': confirmed_orders,
        'preparing_orders': preparing_orders,
        'ready_orders': ready_orders,
        'status_filter': status_filter,
        'search_query': search_query,
        'today_revenue': today_revenue,
        'today_count': today_count,
        'active_in_kitchen': active_in_kitchen,
        'ready_count': ready_count,
        'new_orders_count': new_orders_count,
        'low_stock_items': low_stock_items,
        'top_popular_items': top_popular_items,
    }
    return render(request, 'canteen_admin/dashboard.html', context)


@user_passes_test(is_canteen_staff, login_url='login')
@require_POST
def update_order_status(request, order_number):
    order = get_object_or_404(Order, order_number=order_number)
    new_status = request.POST.get('new_status')
    canteen_notes = request.POST.get('canteen_notes', '').strip()

    valid_statuses = dict(Order.STATUS_CHOICES).keys()
    if new_status in valid_statuses:
        order.status = new_status
        if canteen_notes:
            order.canteen_notes = canteen_notes

        # If marked completed and was unpaid cash, mark paid at counter
        if new_status == 'COMPLETED':
            if not order.collected_at:
                order.collected_at = timezone.now()
            if order.payment_status == 'PENDING':
                order.payment_status = 'PAID'

        order.save()
        messages.success(request, f"Order {order.order_token} updated to {order.get_status_display()}!")
    else:
        messages.error(request, "Invalid status update requested.")

    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        return JsonResponse({
            'status': 'success',
            'order_token': order.order_token,
            'new_status': order.status,
            'badge_color': order.badge_color,
            'status_label': order.get_status_display(),
        })

    next_url = request.POST.get('next') or request.META.get('HTTP_REFERER') or 'canteen_dashboard'
    return redirect(next_url)


# QR Code Food Collection Scanner View
@user_passes_test(is_canteen_staff, login_url='login')
def canteen_qr_scanner(request):
    recent_collections = Order.objects.filter(status='COMPLETED', collected_at__isnull=False).order_by('-collected_at')[:8]
    return render(request, 'canteen_admin/qr_scanner.html', {'recent_collections': recent_collections})


# Verification API for QR Scan or Manual Token Handover
@user_passes_test(is_canteen_staff, login_url='login')
@require_POST
def verify_pickup_qr(request):
    scan_data = request.POST.get('scan_data', '').strip()
    
    if not scan_data:
        return JsonResponse({'status': 'error', 'message': 'No QR code or token provided.'}, status=400)

    # Decode standard QR payload format: "CANTEEN_VERIFY:ORD-xxxx:T-xxx"
    order_number = None
    order_token = None

    if scan_data.startswith('CANTEEN_VERIFY:'):
        parts = scan_data.split(':')
        if len(parts) >= 2:
            order_number = parts[1]
    elif scan_data.startswith('ORD-'):
        order_number = scan_data
    elif scan_data.startswith('T-') or scan_data.isdigit():
        order_token = scan_data if scan_data.startswith('T-') else f"T-{int(scan_data):03d}"
    else:
        order_number = scan_data

    order = None
    if order_number:
        order = Order.objects.filter(order_number__iexact=order_number).first()
    if not order and order_token:
        # Match today's token
        order = Order.objects.filter(order_token__iexact=order_token, created_at__date=timezone.localdate()).first()
    if not order:
        order = Order.objects.filter(Q(order_number__icontains=scan_data) | Q(order_token__icontains=scan_data)).first()

    if not order:
        return JsonResponse({'status': 'error', 'message': f"No order found matching '{scan_data}'."}, status=404)

    # Check status
    if order.status == 'COMPLETED':
        return JsonResponse({
            'status': 'already_collected',
            'order_token': order.order_token,
            'order_number': order.order_number,
            'student_name': order.user.get_full_name() or order.user.username,
            'student_id': order.user.profile.student_id or 'N/A',
            'message': f"Order {order.order_token} was already handed over on {order.collected_at.strftime('%I:%M %p') if order.collected_at else 'earlier today'}.",
        })

    if order.status == 'CANCELLED':
        return JsonResponse({
            'status': 'cancelled',
            'order_token': order.order_token,
            'message': f"Warning: Order {order.order_token} was cancelled by the student.",
        })

    # Handover and Mark Complete
    order.status = 'COMPLETED'
    order.collected_at = timezone.now()
    if order.payment_status == 'PENDING':
        order.payment_status = 'PAID'
    order.save()

    items_list = [f"{item.quantity}x {item.item_name}" for item in order.items.all()]

    return JsonResponse({
        'status': 'success',
        'order_token': order.order_token,
        'order_number': order.order_number,
        'student_name': order.user.get_full_name() or order.user.username,
        'student_id': order.user.profile.student_id or 'N/A',
        'total_amount': float(order.total_amount),
        'payment_method': order.get_payment_method_display(),
        'items': items_list,
        'message': f"Food verified & handed over! Token {order.order_token} marked as Completed.",
    })


# 1-Click Quick Restock API for Staff
@user_passes_test(is_canteen_staff, login_url='login')
@require_POST
def restock_item(request, item_id):
    item = get_object_or_404(MenuItem, id=item_id)
    try:
        add_stock = int(request.POST.get('add_stock', 20))
        if add_stock < 1:
            add_stock = 10
    except ValueError:
        add_stock = 10

    item.stock_quantity += add_stock
    item.is_available = True
    item.save(update_fields=['stock_quantity', 'is_available'])

    messages.success(request, f"Successfully restocked {item.name}! New stock: {item.stock_quantity} portions.")
    next_url = request.POST.get('next') or request.META.get('HTTP_REFERER') or 'canteen_menu_manage'
    return redirect(next_url)


@user_passes_test(is_canteen_staff, login_url='login')
def canteen_menu_management(request):
    categories = Category.objects.all().order_by('order', 'name')
    items = MenuItem.objects.select_related('category').all()

    category_slug = request.GET.get('category')
    if category_slug:
        items = items.filter(category__slug=category_slug)

    stock_filter = request.GET.get('stock')
    if stock_filter == 'low':
        items = [i for i in items if i.stock_quantity <= i.low_stock_threshold]
    elif stock_filter == 'out':
        items = [i for i in items if i.stock_quantity == 0 or not i.is_available]

    q = request.GET.get('q')
    if q:
        items = items.filter(Q(name__icontains=q) | Q(description__icontains=q))

    context = {
        'categories': categories,
        'items': items,
        'selected_category': category_slug,
        'stock_filter': stock_filter,
        'q': q,
    }
    return render(request, 'canteen_admin/menu_management.html', context)


@user_passes_test(is_canteen_staff, login_url='login')
@require_POST
def toggle_item_availability(request, item_id):
    item = get_object_or_404(MenuItem, id=item_id)
    item.is_available = not item.is_available
    if item.is_available and item.stock_quantity == 0:
        item.stock_quantity = 15  # Default restock on re-enabling
    item.save()

    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        return JsonResponse({
            'status': 'success',
            'is_available': item.is_available,
            'stock_quantity': item.stock_quantity,
            'item_id': item.id,
            'item_name': item.name,
        })

    messages.info(request, f"Item '{item.name}' availability changed to {'In Stock' if item.is_available else 'Out of Stock'}.")
    return redirect('canteen_menu_manage')


@user_passes_test(is_canteen_staff, login_url='login')
def add_menu_item(request):
    if request.method == 'POST':
        form = MenuItemForm(request.POST, request.FILES)
        if form.is_valid():
            item = form.save()
            messages.success(request, f"New menu item '{item.name}' created successfully!")
            return redirect('canteen_menu_manage')
    else:
        form = MenuItemForm()

    return render(request, 'canteen_admin/item_form.html', {'form': form, 'title': 'Add New Food Item'})


@user_passes_test(is_canteen_staff, login_url='login')
def edit_menu_item(request, item_id):
    item = get_object_or_404(MenuItem, id=item_id)
    if request.method == 'POST':
        form = MenuItemForm(request.POST, request.FILES, instance=item)
        if form.is_valid():
            form.save()
            messages.success(request, f"Menu item '{item.name}' updated successfully!")
            return redirect('canteen_menu_manage')
    else:
        form = MenuItemForm(instance=item)

    return render(request, 'canteen_admin/item_form.html', {'form': form, 'title': f'Edit Item: {item.name}', 'item': item})


@user_passes_test(is_canteen_staff, login_url='login')
@require_POST
def delete_menu_item(request, item_id):
    item = get_object_or_404(MenuItem, id=item_id)
    item_name = item.name
    item.delete()
    messages.success(request, f"Item '{item_name}' was removed from the menu.")
    return redirect('canteen_menu_manage')


@user_passes_test(is_canteen_staff, login_url='login')
def category_list_view(request):
    categories = Category.objects.all().order_by('order', 'name')
    if request.method == 'POST':
        form = CategoryForm(request.POST)
        if form.is_valid():
            cat = form.save()
            messages.success(request, f"Category '{cat.name}' added successfully.")
            return redirect('canteen_categories')
    else:
        form = CategoryForm()

    return render(request, 'canteen_admin/category_list.html', {'categories': categories, 'form': form})


@user_passes_test(is_canteen_staff, login_url='login')
def canteen_analytics(request):
    total_orders = Order.objects.count()
    completed_orders = Order.objects.filter(status='COMPLETED').count()
    cancelled_orders = Order.objects.filter(status='CANCELLED').count()
    total_sales = Order.objects.filter(status__in=['COMPLETED', 'READY', 'PREPARING', 'CONFIRMED']).aggregate(Sum('total_amount'))['total_amount__sum'] or Decimal('0.00')

    # Top ordered dishes
    top_items = OrderItem.objects.values('item_name').annotate(
        total_quantity=Sum('quantity'),
        total_revenue=Sum('subtotal')
    ).order_by('-total_quantity')[:8]

    # Calculate max quantity for progress bars
    max_sold_qty = max([i['total_quantity'] for i in top_items], default=1)
    for i in top_items:
        i['percentage'] = int((i['total_quantity'] / max_sold_qty) * 100)

    # Payment breakdown
    payment_stats = Order.objects.values('payment_method').annotate(
        count=Count('id'),
        amount=Sum('total_amount')
    )

    # Low stock items list
    all_menu_items = MenuItem.objects.select_related('category').all()
    low_stock_items = [i for i in all_menu_items if i.stock_quantity <= i.low_stock_threshold]

    # Recent completed orders
    recent_completed = Order.objects.filter(status='COMPLETED').order_by('-updated_at')[:10]

    context = {
        'total_orders': total_orders,
        'completed_orders': completed_orders,
        'cancelled_orders': cancelled_orders,
        'total_sales': total_sales,
        'top_items': top_items,
        'payment_stats': payment_stats,
        'low_stock_items': low_stock_items,
        'recent_completed': recent_completed,
    }
    return render(request, 'canteen_admin/analytics.html', context)


@user_passes_test(is_canteen_staff, login_url='login')
def canteen_settings_view(request):
    setting = CanteenSetting.get_settings()
    if request.method == 'POST':
        form = CanteenSettingForm(request.POST, instance=setting)
        if form.is_valid():
            form.save()
            messages.success(request, "Canteen settings updated successfully.")
            return redirect('canteen_settings')
    else:
        form = CanteenSettingForm(instance=setting)

    return render(request, 'canteen_admin/settings.html', {'form': form, 'setting': setting})
