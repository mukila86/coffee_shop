from datetime import timedelta
from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils.http import url_has_allowed_host_and_scheme
from django.db import transaction

from .models import Coffee, Order, OrderItem


# HOME PAGE
def index(request):
    coffee = Coffee.objects.all()

    search_query = request.GET.get('search', '')
    selected_category = request.GET.get('category', '')

    if search_query:
        coffee = coffee.filter(name__icontains=search_query)

    if selected_category:
        coffee = coffee.filter(category__iexact=selected_category)

    categories = Coffee.objects.values_list(
        'category', flat=True
    ).distinct()

    return render(request, 'home.html', {
        'coffee': coffee,
        'search_query': search_query,
        'categories': categories,
        'selected_category': selected_category,
    })


# PRODUCT DETAIL
def product_detail(request, id):
    product = Coffee.objects.get(id=id)
    return render(request, 'product_detail.html', {
        'product': product
    })


# CART PAGE
def cart(request):
    cart_items = request.session.get('cart', {})
    products = []
    total = 0

    for product_id, quantity in cart_items.items():
        try:
            product = Coffee.objects.get(id=int(product_id))
            subtotal = product.price * quantity
            total += subtotal

            products.append({
                'product': product,
                'quantity': quantity,
                'subtotal': subtotal
            })

        except Coffee.DoesNotExist:
            continue

    return render(request, 'cart.html', {
        'products': products,
        'total': total
    })


# ADD TO CART
def add_to_cart(request, id):
    product = Coffee.objects.get(id=id)

    if request.method == 'POST':
        try:
            quantity = int(request.POST.get('quantity', 1))
        except (ValueError, TypeError):
            quantity = 0

        if quantity < 1 or quantity > product.quantity:
            return render(request, 'product_detail.html', {
                'product': product,
                'error': 'Invalid quantity!'
            })

        cart_items = request.session.get('cart', {})
        product_id = str(product.id)

        new_quantity = cart_items.get(product_id, 0) + quantity

        if new_quantity > product.quantity:
            return render(request, 'product_detail.html', {
                'product': product,
                'error': 'Not enough stock available!'
            })

        cart_items[product_id] = new_quantity
        request.session['cart'] = cart_items
        request.session.modified = True

        return redirect('cart')

    return redirect('product_detail', id=id)


# REMOVE FROM CART
def remove_from_cart(request, id):
    cart_items = request.session.get('cart', {})
    product_id = str(id)

    if product_id in cart_items:
        del cart_items[product_id]

    request.session['cart'] = cart_items
    return redirect('cart')


# UPDATE CART
def update_cart(request, id):
    if request.method == 'POST':
        cart_items = request.session.get('cart', {})
        product_id = str(id)

        if product_id in cart_items:
            try:
                quantity = int(request.POST.get('quantity', 1))
                product = Coffee.objects.get(id=id)

                if quantity <= 0:
                    del cart_items[product_id]

                elif quantity <= product.quantity:
                    cart_items[product_id] = quantity

                else:
                    messages.error(
                        request,
                        'Not enough stock available!'
                    )

            except (ValueError, TypeError, Coffee.DoesNotExist):
                pass

        request.session['cart'] = cart_items

    return redirect('cart')


# CHECKOUT
@login_required(login_url='login')
def checkout(request):
    cart_items = request.session.get('cart', {})
    products = []
    total = 0

    for product_id, quantity in cart_items.items():
        try:
            product = Coffee.objects.get(id=int(product_id))
            subtotal = product.price * quantity
            total += subtotal

            products.append({
                'product': product,
                'quantity': quantity,
                'subtotal': subtotal
            })

        except Coffee.DoesNotExist:
            continue

    if not products:
        return redirect('cart')

    if request.method == 'POST':
        name = request.POST.get('name')
        phone = request.POST.get('phone')
        address = request.POST.get('address')

        if name and phone and address:
            request.session['checkout_details'] = {
                'name': name,
                'phone': phone,
                'address': address
            }

            return redirect('payment')

        messages.error(request, 'Please fill all details.')

    return render(request, 'checkout.html', {
        'products': products,
        'total': total
    })


# PAYMENT
@login_required(login_url='login')
def payment(request):
    checkout_details = request.session.get('checkout_details')

    if not checkout_details:
        return redirect('checkout')

    if request.method == 'POST':
        payment_method = request.POST.get('payment_method')

        if payment_method in ['COD', 'UPI', 'CARD']:
            request.session['payment_method'] = payment_method
            return redirect('order_success')

        messages.error(request, 'Please select a valid payment method.')

    return render(request, 'payment.html', {
        'checkout_details': checkout_details
    })


# ORDER SUCCESS
@login_required(login_url='login')
def order_success(request):

    # Show success page after order has been saved
    if request.method == 'GET' and request.session.get('order_placed'):
        order_id = request.session.pop('last_order_id', None)
        request.session.pop('order_placed', None)

        return render(request, 'order_success.html', {
            'order_placed': True,
            'order_id': order_id
        })

    checkout_details = request.session.get('checkout_details')
    payment_method = request.session.get('payment_method')

    if not checkout_details or not payment_method:
        return redirect('checkout')

    cart_items = request.session.get('cart', {})
    products = []
    total = 0

    for product_id, quantity in cart_items.items():
        try:
            product = Coffee.objects.get(id=int(product_id))

            if quantity > product.quantity:
                messages.error(
                    request,
                    f'Not enough stock for {product.name}'
                )
                return redirect('cart')

            subtotal = product.price * quantity
            total += subtotal

            products.append({
                'product': product,
                'quantity': quantity,
                'subtotal': subtotal
            })

        except Coffee.DoesNotExist:
            continue

    if not products:
        return redirect('cart')

    # Save order when Confirm Order is clicked
    if request.method == 'POST':

        locked_products = []
        stock_error = None

        with transaction.atomic():

            # Check stock for all products before creating the order
            for item in products:
                product = Coffee.objects.select_for_update().get(
                    id=item['product'].id
                )

                if item['quantity'] > product.quantity:
                    stock_error = f'Not enough stock for {product.name}'
                    break

                locked_products.append((
                    product,
                    item['quantity']
                ))

            # Create order only if all products are available
            if stock_error is None:

                order = Order.objects.create(
                    user=request.user,
                    customer_name=checkout_details['name'],
                    phone=checkout_details['phone'],
                    address=checkout_details['address'],
                    total_amount=total,
                    payment_method=payment_method
                )

                for product, quantity in locked_products:

                    OrderItem.objects.create(
                        order=order,
                        coffee=product,
                        product_name=product.name,
                        quantity=quantity,
                        price=product.price
                    )

                    product.quantity -= quantity
                    product.save()

        if stock_error:
            messages.error(request, stock_error)
            return redirect('cart')

        # Clear cart and checkout details after successful order
        request.session['cart'] = {}
        request.session.pop('checkout_details', None)
        request.session.pop('payment_method', None)

        # Store order ID for the success popup
        request.session['order_placed'] = True
        request.session['last_order_id'] = order.id

        return redirect('order_success')

    return render(request, 'order_success.html', {
        'checkout_details': checkout_details,
        'payment_method': payment_method,
        'products': products,
        'total': total
    })


# ABOUT PAGE
def about(request):
    return render(request, 'about.html')


# CONTACT PAGE
def contact(request):
    return render(request, 'contact.html')


# REGISTER
def register(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')

        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists!')

        elif User.objects.filter(email=email).exists():
            messages.error(request, 'Email already exists!')

        else:
            User.objects.create_user(
                username=username,
                email=email,
                password=password
            )

            messages.success(
                request,
                'Account created successfully!'
            )
            return redirect('login')

    return render(request, 'register.html')


# LOGIN
def user_login(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:
            login(request, user)

            next_url = (
                request.POST.get('next')
                or request.GET.get('next')
            )

            if next_url and url_has_allowed_host_and_scheme(
                next_url,
                allowed_hosts={request.get_host()}
            ):
                return redirect(next_url)

            return redirect('home')

        messages.error(request, 'Invalid username or password!')

    return render(request, 'login.html', {
        'next': request.GET.get('next', '')
    })


# LOGOUT
def user_logout(request):
    if request.method == 'POST':
        logout(request)

    return redirect('home')

@login_required(login_url='login')
def my_orders(request):
    orders = Order.objects.filter(
        user=request.user
    ).order_by('-order_date').prefetch_related('items')

    return render(request, 'my_orders.html', {
        'orders': orders
    })



@staff_member_required(login_url='login')
def manage_orders(request):
    orders = Order.objects.all().order_by('-order_date')

    if request.method == 'POST':
        order_id = request.POST.get('order_id')
        new_status = request.POST.get('status')

        valid_statuses = dict(Order.STATUS_CHOICES)

        if new_status not in valid_statuses:
            messages.error(request, 'Invalid order status.')
            return redirect('manage_orders')

        try:
            order = Order.objects.get(id=order_id)
            order.status = new_status
            order.save()

            messages.success(
                request,
                f'Order #{order.id} status updated!'
            )

        except Order.DoesNotExist:
            messages.error(request, 'Order not found.')

        return redirect('manage_orders')

    return render(request, 'manage_orders.html', {
        'orders': orders,
        'status_choices': Order.STATUS_CHOICES
    })



@login_required(login_url='login')
def order_detail(request, id):
    order = get_object_or_404(
        Order,
        id=id,
        user=request.user
    )

    items = order.items.all()

    for item in items:
        item.subtotal = item.price * item.quantity

    estimated_delivery = order.order_date + timedelta(days=3)

    return render(request, 'order_detail.html', {
        'order': order,
        'items': items,
        'estimated_delivery': estimated_delivery
    })


@login_required(login_url='login')
def cancel_order(request, id):

    if request.method == 'POST':

        order = get_object_or_404(
            Order,
            id=id,
            user=request.user
        )

        if order.status in ['Pending', 'Confirmed']:

            # Restore coffee stock
            for item in order.items.select_related('coffee'):

                if item.coffee:
                    item.coffee.quantity += item.quantity
                    item.coffee.save(update_fields=['quantity'])

            # Update order status
            order.status = 'Cancelled'
            order.save()

            messages.success(
                request,
                'Your order has been cancelled and stock restored!'
            )

        else:
            messages.error(
                request,
                'This order cannot be cancelled now.'
            )

        return redirect('order_detail', id=order.id)

    return redirect('my_orders')
