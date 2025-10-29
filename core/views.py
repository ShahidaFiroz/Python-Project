from django.shortcuts import render, redirect, get_object_or_404
from django.db.models import Sum, F
from .models import Product, Category, SubCategory, Vendor, Sale, Purchase, Payment
from .forms import ProductForm, VendorForm, PurchaseForm, SaleForm, PaymentForm


# 🏠 Dashboard View



# def dashboard(request):
#     total_sales = sum(s.total_price for s in Sale.objects.all())
#     total_purchase = sum(p.total_price for p in Purchase.objects.all())
#     profit = total_sales - total_purchase
#     low_stock = Product.objects.filter(stock__lte=5)

#     vendors = Vendor.objects.all()

#     context = {
#         'total_sales': total_sales,
#         'total_purchase': total_purchase,
#         'profit': profit,
#         'low_stock': low_stock,
#         'vendors': vendors,
#     }
#     return render(request, 'dashboard.html', context)
def dashboard(request):
    total_sales = sum(s.total_price for s in Sale.objects.all())
    total_purchase = sum(p.total_price for p in Purchase.objects.all())
    profit = total_sales - total_purchase
    low_stock = Product.objects.filter(stock__lte=5)

    # Calculate pending per vendor
    vendors = Vendor.objects.all()
    for vendor in vendors:
        total_purchase_amount = Purchase.objects.filter(vendor=vendor).aggregate(total=Sum('total_price'))['total'] or 0
        total_paid = Payment.objects.filter(vendor=vendor).aggregate(total=Sum('amount'))['total'] or 0
        vendor.pending_total = total_purchase_amount - total_paid

    context = {
        'total_sales': total_sales,
        'total_purchase': total_purchase,
        'profit': profit,
        'low_stock': low_stock,
        'vendors': vendors,
    }
    return render(request, 'core/dashboard.html', context)




def products(request):
    products = Product.objects.select_related('subcategory', 'subcategory__category')
    categories = Category.objects.all()
    subcategories = SubCategory.objects.all()

    selected_category = request.GET.get('category')
    selected_subcategory = request.GET.get('subcategory')

    # 🔍 Apply filters
    if selected_category:
        products = products.filter(subcategory__category_id=selected_category)
    if selected_subcategory:
        products = products.filter(subcategory_id=selected_subcategory)

    # ✅ Add new product form
    form = ProductForm(request.POST or None, request.FILES or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        return redirect('products')

    # ✅ Create a separate edit form for each product
    edit_forms = {p.id: ProductForm(instance=p) for p in products}

    context = {
        'products': products,
        'form': form,
        'edit_forms': edit_forms,
        'categories': categories,
        'subcategories': subcategories,
        'selected_category': selected_category,
        'selected_subcategory': selected_subcategory,
    }
    return render(request, 'core/products.html', context)


# Add Product
def add_product(request):
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            return redirect('products')
    else:
        form = ProductForm()
    return render(request, 'core/products.html', {'form': form, 'products': Product.objects.all()})

# ✏️ Edit Product
def edit_product(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES, instance=product)
        if form.is_valid():
            form.save()
            return redirect('products')
    else:
        form = ProductForm(instance=product)
    return render(request, 'core/edit_product.html', {'form': form, 'product': product})


# ❌ Delete Product
def delete_product(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == "POST":
        product.delete()
    return redirect('products')


# 🧾 Vendors List
def vendors(request, edit_vendor_id=None):
    """
    List all vendors, add a new vendor, and edit an existing vendor in one page.
    """
    # Determine if we are editing
    if edit_vendor_id:
        vendor_instance = get_object_or_404(Vendor, id=edit_vendor_id)
        editing = True
    else:
        vendor_instance = None
        editing = False

    # Handle form submission
    if request.method == "POST":
        form = VendorForm(request.POST, instance=vendor_instance)
        if form.is_valid():
            form.save()
            return redirect('vendors')  # reload page after saving
    else:
        form = VendorForm(instance=vendor_instance)

    # Get all vendors
    all_vendors = Vendor.objects.all()

    context = {
        'form': form,
        'vendors': all_vendors,
        'editing': editing,
        'edit_vendor_id': edit_vendor_id,
    }
    return render(request, 'core/vendors.html', context)


# 💸 Payments List
def payments(request):
    payments = Payment.objects.select_related('vendor')
    form = PaymentForm()

    if request.method == 'POST':
        form = PaymentForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('payments')

    return render(request, 'core/payments.html', {'payments': payments, 'form': form})


# 📥 Purchases
def purchases(request):
    purchases = Purchase.objects.select_related('vendor', 'product')

    # Pre-calculate total_price
    for p in purchases:
        p.total_price = p.quantity * p.price

    # Form for adding new purchase
    form = PurchaseForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        purchase = form.save()
        # Update stock
        purchase.product.stock += purchase.quantity
        purchase.product.save()
        return redirect('purchases')

    # ✅ Prepare edit forms as a list of tuples
    edit_forms_list = [(p, PurchaseForm(instance=p)) for p in purchases]

    context = {
        'purchases': purchases,
        'form': form,
        'edit_forms_list': edit_forms_list,  # Use this in template
        'vendors': Vendor.objects.all(),
        'products': Product.objects.all(),
    }
    return render(request, 'core/purchases.html', context)









def purchase_detail(request, purchase_id):
    purchase = Purchase.objects.get(id=purchase_id)
    context = {
        'purchase': purchase,
        'pending_amount': purchase.pending_amount()
    }
    return render(request, 'purchase_detail.html', context)



# 💰 Sales
def sales(request):
    sales = Sale.objects.select_related('product')
    form = SaleForm()

    if request.method == 'POST':
        form = SaleForm(request.POST)
        if form.is_valid():
            sale = form.save()

            # Reduce stock automatically
            product = sale.product
            product.stock -= sale.quantity
            product.save()

            return redirect('sales')

    return render(request, 'core/sales.html', {'sales': sales, 'form': form})
# Vendor Views
def add_vendor(request):
    form = VendorForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        return redirect('vendors')
    return render(request, 'core/vendors.html', {'form': form, 'vendors': Vendor.objects.all()})


def edit_vendor(request, pk):
    vendor = get_object_or_404(Vendor, pk=pk)
    form = VendorForm(request.POST or None, instance=vendor)
    if request.method == 'POST' and form.is_valid():
        form.save()
        return redirect('vendors')
    return render(request, 'core/edit_vendor.html', {'form': form, 'vendor': vendor})


def delete_vendor(request, pk):
    vendor = get_object_or_404(Vendor, pk=pk)
    vendor.delete()
    return redirect('vendors')


# Purchase Views
def add_purchase(request):
    form = PurchaseForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        purchase = form.save()
        # Update stock
        product = purchase.product
        product.stock += purchase.quantity
        product.save()
        return redirect('purchases')
    return render(request, 'core/purchases.html', {'form': form, 'purchases': Purchase.objects.all()})


def edit_purchase(request, pk):
    purchase = get_object_or_404(Purchase, pk=pk)
    form = PurchaseForm(request.POST or None, instance=purchase)
    if request.method == 'POST' and form.is_valid():
        form.save()
        # Recalculate stock
        purchase.product.stock = sum(Purchase.objects.filter(product=purchase.product).values_list('quantity', flat=True))
        purchase.product.save()
        return redirect('purchases')
    return render(request, 'core/edit_purchase.html', {'form': form, 'purchase': purchase})


def delete_purchase(request, pk):
    purchase = get_object_or_404(Purchase, pk=pk)
    purchase.delete()
    return redirect('purchases')


# Sale Views
def add_sale(request):
    form = SaleForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        sale = form.save()
        sale.product.stock -= sale.quantity
        sale.product.save()
        return redirect('sales')
    return render(request, 'core/sales.html', {'form': form, 'sales': Sale.objects.all()})


def edit_sale(request, pk):
    sale = get_object_or_404(Sale, pk=pk)
    form = SaleForm(request.POST or None, instance=sale)
    if request.method == 'POST' and form.is_valid():
        form.save()
        return redirect('sales')
    return render(request, 'core/edit_sale.html', {'form': form, 'sale': sale})


def delete_sale(request, pk):
    sale = get_object_or_404(Sale, pk=pk)
    sale.product.stock += sale.quantity  # Restore stock
    sale.product.save()
    sale.delete()
    return redirect('sales')


# Payment Views
def add_payment(request):
    form = PaymentForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        return redirect('payments')
    return render(request, 'core/payments.html', {'form': form, 'payments': Payment.objects.all()})


def edit_payment(request, pk):
    payment = get_object_or_404(Payment, pk=pk)
    form = PaymentForm(request.POST or None, instance=payment)
    if request.method == 'POST' and form.is_valid():
        form.save()
        return redirect('payments')
    return render(request, 'core/edit_payment.html', {'form': form, 'payment': payment})


def delete_payment(request, pk):
    payment = get_object_or_404(Payment, pk=pk)
    payment.delete()
    return redirect('payments')
