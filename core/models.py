from django.db import models
from django.utils import timezone

class Category(models.Model):
    name = models.CharField(max_length=100)

    def __str__(self):
        return self.name


class SubCategory(models.Model):
    category = models.ForeignKey(Category, on_delete=models.CASCADE)
    name = models.CharField(max_length=100)

    def __str__(self):
        return f"{self.category.name} - {self.name}"


class Product(models.Model):
    subcategory = models.ForeignKey(SubCategory, on_delete=models.CASCADE)
    name = models.CharField(max_length=150)
    image = models.ImageField(upload_to='products/', null=True, blank=True)
    stock = models.IntegerField(default=0)
    purchase_price = models.FloatField()
    sale_price = models.FloatField()

    def __str__(self):
        return self.name


# class Vendor(models.Model):
#     name = models.CharField(max_length=150)
#     phone = models.CharField(max_length=15, blank=True)
#     balance = models.FloatField(default=0.0)

#     def __str__(self):
#         return self.name

class Vendor(models.Model):
    name = models.CharField(max_length=150)
    phone = models.CharField(max_length=15, blank=True)
    balance = models.FloatField(default=0.0)

    def __str__(self):
        return self.name

    def pending_total(self):
        total_pending = sum(p.total_price - sum(pay.amount for pay in p.vendor.payments.all()) 
                            for p in self.purchases.all())
        return total_pending


# class Purchase(models.Model):
#     vendor = models.ForeignKey(Vendor, on_delete=models.CASCADE)
#     product = models.ForeignKey(Product, on_delete=models.CASCADE)
#     quantity = models.IntegerField()
#     price = models.FloatField()
#     total_price = models.FloatField(blank=True, null=True)
#     date = models.DateField(default=timezone.now)

#     def __str__(self):
#         return f"Purchase {self.id} - {self.vendor.name}"

class Purchase(models.Model):
    vendor = models.ForeignKey(Vendor, on_delete=models.CASCADE, related_name='purchases')
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.IntegerField()
    price = models.FloatField()
    total_price = models.FloatField(blank=True, null=True)
    date = models.DateField(default=timezone.now)

    def save(self, *args, **kwargs):
        self.total_price = self.quantity * self.price
        super().save(*args, **kwargs)

    def pending_amount(self):
        paid = sum(p.amount for p in self.vendor.payments.all())
        return self.total_price - paid




# class Payment(models.Model):
#     vendor = models.ForeignKey(Vendor, on_delete=models.CASCADE)
#     amount = models.FloatField()
#     date = models.DateField(default=timezone.now)

#     def __str__(self):
#         return f"Payment {self.vendor.name} - {self.amount}"

class Payment(models.Model):
    vendor = models.ForeignKey(Vendor, on_delete=models.CASCADE, related_name='payments')
    purchase = models.ForeignKey(Purchase, on_delete=models.CASCADE, null=True, blank=True, related_name='payments')
    amount = models.FloatField()
    date = models.DateField(default=timezone.now)

    def __str__(self):
        return f"Payment {self.vendor.name} - {self.amount}"



class Sale(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.IntegerField()
    total_price = models.FloatField()
    date = models.DateField(default=timezone.now)

    def __str__(self):
        return f"Sale {self.id} - {self.product.name}"
