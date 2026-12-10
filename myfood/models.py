
from django.db import models


class Coffee(models.Model):
    name = models.CharField(max_length=255)
    price = models.FloatField()
    quantity = models.IntegerField()
    image = models.CharField(max_length=2003)
    category = models.CharField(max_length=100, default='Other')

    def save(self, *args, **kwargs):
        product_name = self.name.lower().strip()

        if any(word in product_name for word in ['cold', 'iced', 'frappe']):
            self.category = 'Cold Coffee'

        elif any(word in product_name for word in ['cappuccino', 'capachino']):
            self.category = 'Cappuccino'

        elif any(word in product_name for word in ['espresso', 'americano', 'american']):
            self.category = 'Espresso'

        elif 'filter coffee' in product_name:
            self.category = 'Filter Coffee'

        elif 'latte' in product_name:
            self.category = 'Latte'

        elif 'mocha' in product_name:
            self.category = 'Mocha'

        elif any(word in product_name for word in ['milk coffee', 'cup of coffee']):
            self.category = 'Milk Coffee'

        elif 'honey' in product_name:
            self.category = 'Honey Coffee'

        elif any(word in product_name for word in ['sugarcut', 'sugar free']):
            self.category = 'Sugar-Free Coffee'

        else:
            self.category = 'Other'

        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Order(models.Model):
    user = models.ForeignKey(
        'auth.User',
        on_delete=models.CASCADE
    )
    customer_name = models.CharField(max_length=255)
    phone = models.CharField(max_length=15)
    address = models.TextField()
    total_amount = models.FloatField()
    payment_method = models.CharField(max_length=50)
    order_date = models.DateTimeField(auto_now_add=True)
    
    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Confirmed', 'Confirmed'),
        ('Shipped', 'Shipped'),
        ('Delivered', 'Delivered'),
        ('Cancelled', 'Cancelled'),
    ]

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='Pending'
    )

    def __str__(self):
        return f"Order {self.id} - {self.user.username}"


class OrderItem(models.Model):
    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name='items'
    )
    coffee = models.ForeignKey(
        Coffee,
        on_delete=models.SET_NULL,
        null=True
    )
    product_name = models.CharField(max_length=255)
    quantity = models.IntegerField()
    price = models.FloatField()

    def __str__(self):
        return self.product_name
