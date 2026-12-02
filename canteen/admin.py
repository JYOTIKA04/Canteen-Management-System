from django.contrib import admin
from .models import (
    UserProfile, Category, MenuItem, CartItem, Order, OrderItem,
    CanteenSetting, FoodReview, PickupSlot, FavoriteItem
)


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'role', 'student_id', 'phone_number', 'wallet_balance')
    list_filter = ('role',)
    search_fields = ('user__username', 'user__first_name', 'user__last_name', 'student_id', 'phone_number')


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'order', 'is_active', 'active_items_count')
    list_editable = ('order', 'is_active')
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ('name',)


@admin.register(MenuItem)
class MenuItemAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'price', 'stock_quantity', 'low_stock_threshold', 'dietary_type', 'is_available', 'is_featured')
    list_filter = ('category', 'dietary_type', 'is_available', 'is_featured')
    list_editable = ('price', 'stock_quantity', 'is_available', 'is_featured')
    search_fields = ('name', 'description')
    prepopulated_fields = {'slug': ('name',)}


@admin.register(PickupSlot)
class PickupSlotAdmin(admin.ModelAdmin):
    list_display = ('slot_time', 'slot_type', 'max_capacity', 'is_active', 'display_order')
    list_editable = ('is_active', 'display_order', 'max_capacity')
    list_filter = ('slot_type', 'is_active')


@admin.register(FoodReview)
class FoodReviewAdmin(admin.ModelAdmin):
    list_display = ('menu_item', 'user', 'rating', 'created_at')
    list_filter = ('rating', 'created_at')
    search_fields = ('menu_item__name', 'user__username', 'comment')


@admin.register(FavoriteItem)
class FavoriteItemAdmin(admin.ModelAdmin):
    list_display = ('user', 'menu_item', 'created_at')
    search_fields = ('user__username', 'menu_item__name')


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ('item_name', 'price', 'quantity', 'subtotal', 'special_notes')


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('order_token', 'user', 'status', 'total_amount', 'payment_method', 'payment_status', 'pickup_time', 'created_at')
    list_filter = ('status', 'payment_method', 'payment_status', 'created_at')
    search_fields = ('order_token', 'order_number', 'user__username', 'user__first_name', 'user__last_name')
    inlines = [OrderItemInline]
    actions = ['mark_confirmed', 'mark_preparing', 'mark_ready', 'mark_completed']

    @admin.action(description="Mark selected orders as Confirmed")
    def mark_confirmed(self, request, queryset):
        queryset.update(status='CONFIRMED')

    @admin.action(description="Mark selected orders as Preparing")
    def mark_preparing(self, request, queryset):
        queryset.update(status='PREPARING')

    @admin.action(description="Mark selected orders as Ready for Pickup")
    def mark_ready(self, request, queryset):
        queryset.update(status='READY')

    @admin.action(description="Mark selected orders as Completed")
    def mark_completed(self, request, queryset):
        queryset.update(status='COMPLETED')


@admin.register(CanteenSetting)
class CanteenSettingAdmin(admin.ModelAdmin):
    list_display = ('__str__', 'opening_time', 'closing_time', 'contact_phone')
