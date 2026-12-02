from django.urls import path
from . import views

urlpatterns = [
    # Public & Student routes
    path('', views.home, name='home'),
    path('menu/', views.menu_view, name='menu'),
    path('item/<slug:slug>/', views.item_detail, name='item_detail'),
    path('item/<int:item_id>/review/', views.add_review, name='add_review'),
    path('item/<int:item_id>/favorite/', views.toggle_favorite, name='toggle_favorite'),
    path('favorites/', views.favorite_items_view, name='favorite_items'),
    path('cart/', views.cart_view, name='cart'),
    path('cart/add/<int:item_id>/', views.add_to_cart, name='add_to_cart'),
    path('cart/update/<int:cart_item_id>/', views.update_cart_item, name='update_cart_item'),
    path('checkout/', views.checkout_view, name='checkout'),
    path('order/success/<str:order_number>/', views.order_success, name='order_success'),
    path('order/<str:order_number>/', views.order_detail, name='order_detail'),
    path('order/<str:order_number>/live-queue/', views.order_live_queue_api, name='order_live_queue_api'),
    path('orders/', views.order_history, name='order_history'),
    path('order/<str:order_number>/cancel/', views.cancel_order, name='cancel_order'),
    path('order/<str:order_number>/reorder/', views.reorder_items, name='reorder_items'),
    path('profile/', views.profile_view, name='profile'),
    
    # Auth routes
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),

    # Canteen Staff / Admin Portal
    path('canteen/', views.canteen_dashboard, name='canteen_dashboard'),
    path('canteen/scanner/', views.canteen_qr_scanner, name='canteen_qr_scanner'),
    path('canteen/verify-pickup-qr/', views.verify_pickup_qr, name='verify_pickup_qr'),
    path('canteen/order/<str:order_number>/update-status/', views.update_order_status, name='canteen_update_status'),
    path('canteen/menu/', views.canteen_menu_management, name='canteen_menu_manage'),
    path('canteen/menu/restock/<int:item_id>/', views.restock_item, name='canteen_restock_item'),
    path('canteen/menu/add/', views.add_menu_item, name='canteen_add_item'),
    path('canteen/menu/edit/<int:item_id>/', views.edit_menu_item, name='canteen_edit_item'),
    path('canteen/menu/delete/<int:item_id>/', views.delete_menu_item, name='canteen_delete_item'),
    path('canteen/menu/toggle/<int:item_id>/', views.toggle_item_availability, name='canteen_toggle_item'),
    path('canteen/categories/', views.category_list_view, name='canteen_categories'),
    path('canteen/analytics/', views.canteen_analytics, name='canteen_analytics'),
    path('canteen/settings/', views.canteen_settings_view, name='canteen_settings'),
]
