from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='home'),
    path('product/<int:id>/', views.product_detail, name='product_detail'),
    path('cart/', views.cart, name='cart'),
    path('add-to-cart/<int:id>/', views.add_to_cart, name='add_to_cart'),

path('remove-from-cart/<int:id>/', views.remove_from_cart, name='remove_from_cart'),

path('update-cart/<int:id>/', views.update_cart, name='update_cart'),

path('checkout/', views.checkout, name='checkout'),


path('payment/', views.payment, name='payment'),
path('order-success/', views.order_success, name='order_success'),

path('about/', views.about, name='about'),
path('contact/', views.contact, name='contact'),

path('register/', views.register, name='register'),
path('login/', views.user_login, name='login'),
path('logout/', views.user_logout, name='logout'),

path('my-orders/', views.my_orders, name='my_orders'),

path('manage-orders/', views.manage_orders, name='manage_orders'),

path('order-detail/<int:id>/', views.order_detail, name='order_detail'),

path('cancel-order/<int:id>/', views.cancel_order, name='cancel_order'),

]