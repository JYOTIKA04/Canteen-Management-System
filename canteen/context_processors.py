from .models import (
    CartItem, Category, CanteenSetting, Order, UserProfile,
    MenuItem, FavoriteItem
)

def canteen_context(request):
    cart_count = 0
    student_active_orders_count = 0
    staff_pending_orders_count = 0
    staff_low_stock_count = 0
    user_profile = None
    user_favorite_ids = set()

    if request.user.is_authenticated:
        # User profile
        try:
            user_profile = request.user.profile
        except (UserProfile.DoesNotExist, AttributeError):
            user_profile = UserProfile.objects.create(user=request.user)

        # Cart count for authenticated user
        cart_count = sum(item.quantity for item in CartItem.objects.filter(user=request.user))
        
        # Student active orders
        student_active_orders_count = Order.objects.filter(
            user=request.user,
            status__in=['PLACED', 'CONFIRMED', 'PREPARING', 'READY']
        ).count()

        # User's favorited item IDs
        user_favorite_ids = set(
            FavoriteItem.objects.filter(user=request.user).values_list('menu_item_id', flat=True)
        )

        # Staff alerts
        if request.user.is_staff or (user_profile and user_profile.role == 'staff'):
            staff_pending_orders_count = Order.objects.filter(
                status__in=['PLACED', 'CONFIRMED', 'PREPARING']
            ).count()
            
            # Count items that are low stock or zero stock
            all_items = MenuItem.objects.all()
            staff_low_stock_count = sum(1 for item in all_items if item.stock_quantity <= item.low_stock_threshold)
    else:
        # Cart for anonymous session
        if request.session.session_key:
            cart_count = sum(item.quantity for item in CartItem.objects.filter(session_key=request.session.session_key))

    return {
        'canteen_settings': CanteenSetting.get_settings(),
        'user_profile': user_profile,
        'cart_count': cart_count,
        'student_active_orders_count': student_active_orders_count,
        'staff_pending_orders_count': staff_pending_orders_count,
        'staff_low_stock_count': staff_low_stock_count,
        'user_favorite_ids': user_favorite_ids,
        'nav_categories': Category.objects.filter(is_active=True).order_by('order', 'name')[:8],
    }
