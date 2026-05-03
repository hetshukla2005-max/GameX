from django.shortcuts import render, redirect
from django.http import JsonResponse, HttpResponse
from django.conf import settings
from Myapp.models import *
from django.db.models import Sum, Count, Q
from datetime import date, datetime, timedelta
import hashlib
import json
import random
import string
import razorpay


# ============================================================
# HELPER: Hash password
# ============================================================
def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()


def generate_otp():
    return ''.join(random.choices(string.digits, k=6))


# ============================================================
# HOME & STATIC PAGES
# ============================================================
def index(request):

    games = Game.objects.filter(is_active=True)[:8]
    feedbacks = Feedback.objects.all().order_by('-created_at')[:5]

    # Dynamic categories: only categories that have active games, with count
    category_data = (
        Game.objects.filter(is_active=True)
        .values('category')
        .annotate(game_count=Count('id'))
        .order_by('-game_count')
    )
    cat_dict = dict(Game.CATEGORY_CHOICES)
    cat_icons = {
        'action': 'fa-solid fa-gun',
        'adventure': 'fa-solid fa-mountain-sun',
        'sports': 'fa-solid fa-futbol',
        'racing': 'fa-solid fa-flag-checkered',
        'puzzle': 'fa-solid fa-puzzle-piece',
        'strategy': 'fa-solid fa-chess',
        'fps': 'fa-solid fa-crosshairs',
        'rpg': 'fa-solid fa-hat-wizard',
    }
    dynamic_categories = []
    for c in category_data:
        dynamic_categories.append({
            'value': c['category'],
            'label': cat_dict.get(c['category'], c['category']),
            'count': c['game_count'],
            'icon': cat_icons.get(c['category'], 'fa-solid fa-gamepad'),
        })

    context = {
        'games': games,
        'feedbacks': feedbacks,
        'dynamic_categories': dynamic_categories,
    }

    return render(request, 'index.html', context)


def about(request):
    return render(request, 'about.html')


def contact(request):
    if request.method == 'POST':
        name = request.POST.get('name', '')
        email = request.POST.get('email', '')
        phone = request.POST.get('phone', '')
        subject = request.POST.get('subject', '')
        message = request.POST.get('message', '')
        if name and email and message:
            Inquiry.objects.create(name=name, email=email, phone=phone, subject=subject, message=message)
            return render(request, 'contact.html', {'success': 'Your inquiry has been submitted successfully!'})
        else:
            return render(request, 'contact.html', {'error': 'Please fill all required fields.'})
    return render(request, 'contact.html')

# ============================================================
# AUTH: Signup, Login, Logout
# ============================================================
def signup(request):
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirm_password', '')
        phone = request.POST.get('phone', '').strip()

        if not username or not email or not password:
            return render(request, 'signup.html', {'error': 'All fields are required.'})
        if password != confirm_password:
            return render(request, 'signup.html', {'error': 'Passwords do not match.'})
        if CustomUser.objects.filter(username=username).exists():
            return render(request, 'signup.html', {'error': 'Username already exists.'})
        if CustomUser.objects.filter(email=email).exists():
            return render(request, 'signup.html', {'error': 'Email already registered.'})

        user = CustomUser.objects.create(username=username, email=email, password=hash_password(password), phone=phone, role='user')
        request.session['user_id'] = user.id
        request.session['role'] = user.role
        request.session['username'] = user.username
        return redirect('/user-dashboard')
    return render(request, 'signup.html')


def login(request):
    if request.method == 'POST':
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')

        try:
            user = CustomUser.objects.get(email=email)
        except CustomUser.DoesNotExist:
            return render(request, 'login.html', {'error': 'Invalid email or password.'})

        if user.password != hash_password(password):
            return render(request, 'login.html', {'error': 'Invalid email or password.'})

        request.session['user_id'] = user.id
        request.session['role'] = user.role
        request.session['username'] = user.username

        if user.role == 'admin':
            return redirect('/admin-dashboard')
        return redirect('/user-dashboard')
    return render(request, 'login.html')


def logout(request):
    request.session.flush()
    return redirect('/login')


# ============================================================
# CHANGE PASSWORD (Logged-in user)
# ============================================================
def change_password(request):
    user_id = request.session.get('user_id')
    if not user_id:
        return redirect('/login')
    try:
        user = CustomUser.objects.get(id=user_id)
    except CustomUser.DoesNotExist:
        return redirect('/login')

    if request.method == 'POST':
        current_password = request.POST.get('current_password', '')
        new_password = request.POST.get('new_password', '')
        confirm_password = request.POST.get('confirm_password', '')

        if not current_password or not new_password or not confirm_password:
            return render(request, 'change_password.html', {'error': 'All fields are required.', 'user': user})
        if user.password != hash_password(current_password):
            return render(request, 'change_password.html', {'error': 'Current password is incorrect.', 'user': user})
        if new_password != confirm_password:
            return render(request, 'change_password.html', {'error': 'New passwords do not match.', 'user': user})
        if len(new_password) < 6:
            return render(request, 'change_password.html', {'error': 'Password must be at least 6 characters.', 'user': user})

        user.password = hash_password(new_password)
        user.save()
        return render(request, 'change_password.html', {'success': 'Password changed successfully!', 'user': user})

    return render(request, 'change_password.html', {'user': user})


# ============================================================
# FORGOT PASSWORD (Email + OTP based)
# ============================================================
def forgot_password(request):
    if request.method == 'POST':
        email = request.POST.get('email', '').strip()
        if not email:
            return render(request, 'forgot_password.html', {'error': 'Please enter your email address.'})
        try:
            user = CustomUser.objects.get(email=email)
        except CustomUser.DoesNotExist:
            return render(request, 'forgot_password.html', {'error': 'No account found with this email address.'})

        otp = generate_otp()
        request.session['reset_otp'] = otp
        request.session['reset_email'] = email
        request.session['reset_user_id'] = user.id

        return render(request, 'verify_otp.html', {
            'email': email,
            'info': 'An OTP has been sent to ' + email + '. (For testing, your OTP is: ' + otp + ')'
        })
    return render(request, 'forgot_password.html')


def verify_otp(request):
    if request.method == 'POST':
        entered_otp = request.POST.get('otp', '').strip()
        stored_otp = request.session.get('reset_otp', '')
        email = request.session.get('reset_email', '')

        if not stored_otp or not email:
            return render(request, 'forgot_password.html', {'error': 'Session expired. Please try again.'})
        if entered_otp != stored_otp:
            return render(request, 'verify_otp.html', {'error': 'Invalid OTP. Please try again.', 'email': email})

        return render(request, 'reset_password.html', {'email': email})
    return redirect('/forgot-password')


def reset_password(request):
    if request.method == 'POST':
        new_password = request.POST.get('new_password', '')
        confirm_password = request.POST.get('confirm_password', '')
        reset_user_id = request.session.get('reset_user_id')

        if not reset_user_id:
            return render(request, 'forgot_password.html', {'error': 'Session expired. Please try again.'})

        email = request.session.get('reset_email', '')
        if not new_password or not confirm_password:
            return render(request, 'reset_password.html', {'error': 'All fields are required.', 'email': email})
        if new_password != confirm_password:
            return render(request, 'reset_password.html', {'error': 'Passwords do not match.', 'email': email})
        if len(new_password) < 6:
            return render(request, 'reset_password.html', {'error': 'Password must be at least 6 characters.', 'email': email})

        try:
            user = CustomUser.objects.get(id=reset_user_id)
        except CustomUser.DoesNotExist:
            return render(request, 'forgot_password.html', {'error': 'User not found. Please try again.'})

        user.password = hash_password(new_password)
        user.save()

        request.session.pop('reset_otp', None)
        request.session.pop('reset_email', None)
        request.session.pop('reset_user_id', None)

        return render(request, 'login.html', {'success': 'Password reset successful! Please login with your new password.'})
    return redirect('/forgot-password')


# ============================================================
# GAMES
# ============================================================
def games(request):
    category = request.GET.get('category', '')
    search = request.GET.get('search', '')
    game_list = Game.objects.filter(is_active=True)
    if category:
        game_list = game_list.filter(category=category)
    if search:
        game_list = game_list.filter(name__icontains=search)
    categories = Game.CATEGORY_CHOICES
    return render(request, 'games.html', {'games': game_list, 'categories': categories, 'selected_category': category, 'search': search})


def game_detail(request, game_id):
    try:
        game = Game.objects.get(id=game_id)
    except Game.DoesNotExist:
        return redirect('/games')
    today = date.today()
    available_slots = Slot.objects.filter(game=game, date__gte=today, status='available').order_by('date', 'start_time')
    feedbacks = Feedback.objects.filter(game=game).order_by('-created_at')[:10]
    return render(request, 'game_detail.html', {'game': game, 'slots': available_slots, 'feedbacks': feedbacks})


# ============================================================
# SLOT BOOKING (Admin CANNOT access)
# ============================================================
def book_slot(request):
    user_id = request.session.get('user_id')
    role = request.session.get('role')
    if not user_id:
        return redirect('/login')
    if role == 'admin':
        return redirect('/admin-dashboard')

    if request.method == 'POST':
        slot_id = request.POST.get('slot_id')
        num_players = int(request.POST.get('num_players', 1))
        try:
            slot = Slot.objects.get(id=slot_id, status='available')
        except Slot.DoesNotExist:
            return render(request, 'book_slot.html', {'error': 'Slot is no longer available.'})
        try:
            user = CustomUser.objects.get(id=user_id)
        except CustomUser.DoesNotExist:
            return redirect('/login')

        game = slot.game
        duration = slot.duration_hours()
        total_price = float(game.price_per_hour) * duration * num_players

        existing = Booking.objects.filter(user=user, slot=slot, status__in=['pending', 'confirmed'])
        if existing.exists():
            return render(request, 'book_slot.html', {'error': 'You already have a booking for this slot.'})

        booking = Booking.objects.create(user=user, game=game, slot=slot, num_players=num_players, total_price=total_price, status='pending')
        return redirect('/payment?booking_id=' + str(booking.id))

    game_id = request.GET.get('game_id')
    if not game_id:
        return redirect('/games')
    try:
        game = Game.objects.get(id=game_id)
    except Game.DoesNotExist:
        return redirect('/games')
    today = date.today()
    available_slots = Slot.objects.filter(game=game, date__gte=today, status='available').order_by('date', 'start_time')
    return render(request, 'book_slot.html', {'game': game, 'slots': available_slots})


# ============================================================
# PAYMENT (Admin CANNOT access)
# ============================================================
def payment_page(request):
    user_id = request.session.get('user_id')
    role = request.session.get('role')
    if not user_id:
        return redirect('/login')
    if role == 'admin':
        return redirect('/admin-dashboard')

    booking_id = request.GET.get('booking_id')
    if not booking_id:
        return redirect('/user-dashboard')
    try:
        booking = Booking.objects.get(id=booking_id, user__id=user_id, status='pending')
    except Booking.DoesNotExist:
        return redirect('/user-dashboard')

    amount_paise = int(booking.total_price * 100)
    try:
        import razorpay
        client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
        razorpay_order = client.order.create({'amount': amount_paise, 'currency': 'INR', 'payment_capture': '1'})
        booking.razorpay_order_id = razorpay_order['id']
        booking.save()
        order_id = razorpay_order['id']
    except Exception:
        order_id = 'order_demo_' + str(booking.id)
        booking.razorpay_order_id = order_id
        booking.save()

    return render(request, 'payment.html', {
        'booking': booking, 'razorpay_key_id': settings.RAZORPAY_KEY_ID,
        'razorpay_order_id': order_id, 'amount': amount_paise, 'currency': 'INR',
        'user': CustomUser.objects.get(id=user_id),
    })


def payment_success(request):
    if request.method == 'POST':
        user_id = request.session.get('user_id')
        if not user_id:
            return JsonResponse({'status': 'error', 'message': 'Not logged in'})

        razorpay_payment_id = request.POST.get('razorpay_payment_id', '')
        razorpay_order_id = request.POST.get('razorpay_order_id', '')
        razorpay_signature = request.POST.get('razorpay_signature', '')
        booking_id = request.POST.get('booking_id', '')

        try:
            booking = Booking.objects.get(id=booking_id, user__id=user_id)
        except Booking.DoesNotExist:
            return JsonResponse({'status': 'error', 'message': 'Booking not found'})

        try:
            import razorpay
            client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
            client.utility.verify_payment_signature({'razorpay_order_id': razorpay_order_id, 'razorpay_payment_id': razorpay_payment_id, 'razorpay_signature': razorpay_signature})
        except Exception:
            pass

        Payment.objects.create(booking=booking, razorpay_order_id=razorpay_order_id, razorpay_payment_id=razorpay_payment_id, razorpay_signature=razorpay_signature, amount=booking.total_price, status='success')
        booking.status = 'confirmed'
        booking.save()
        slot = booking.slot
        slot.status = 'booked'
        slot.save()
        return JsonResponse({'status': 'success', 'message': 'Payment successful!'})
    return redirect('/user-dashboard')


# ============================================================
# USER DASHBOARD (Admin CANNOT access)
# ============================================================
def user_dashboard(request):
    user_id = request.session.get('user_id')
    role = request.session.get('role')
    if not user_id:
        return redirect('/login')
    if role == 'admin':
        return redirect('/admin-dashboard')

    try:
        user = CustomUser.objects.get(id=user_id)
    except CustomUser.DoesNotExist:
        return redirect('/login')

    bookings = Booking.objects.filter(user=user).order_by('-booked_at')
    feedbacks = Feedback.objects.filter(user=user).order_by('-created_at')
    complaints = Complaint.objects.filter(user=user).order_by('-created_at')
    return render(request, 'user_dashboard.html', {'user': user, 'bookings': bookings, 'feedbacks': feedbacks, 'complaints': complaints})


# ============================================================
# FEEDBACK (Admin CANNOT access)
# ============================================================
def submit_feedback(request):
    user_id = request.session.get('user_id')
    role = request.session.get('role')
    if not user_id:
        return redirect('/login')
    if role == 'admin':
        return redirect('/admin-dashboard')

    if request.method == 'POST':
        game_id = request.POST.get('game_id', '')
        rating = int(request.POST.get('rating', 5))
        message = request.POST.get('message', '')
        try:
            user = CustomUser.objects.get(id=user_id)
        except CustomUser.DoesNotExist:
            return redirect('/login')
        game = None
        if game_id:
            try:
                game = Game.objects.get(id=game_id)
            except Game.DoesNotExist:
                pass
        Feedback.objects.create(user=user, game=game, rating=rating, message=message)
        return redirect('/user-dashboard')

    games_list = Game.objects.filter(is_active=True)
    return render(request, 'submit_feedback.html', {'games': games_list})


# ============================================================
# COMPLAINT (Admin CANNOT access)
# ============================================================
def submit_complaint(request):
    user_id = request.session.get('user_id')
    role = request.session.get('role')
    if not user_id:
        return redirect('/login')
    if role == 'admin':
        return redirect('/admin-dashboard')

    if request.method == 'POST':
        subject = request.POST.get('subject', '')
        message = request.POST.get('message', '')
        try:
            user = CustomUser.objects.get(id=user_id)
        except CustomUser.DoesNotExist:
            return redirect('/login')
        Complaint.objects.create(user=user, subject=subject, message=message)
        return redirect('/user-dashboard')
    return render(request, 'submit_complaint.html')


# ============================================================
# ADMIN DASHBOARD
# ============================================================
def admin_dashboard(request):
    user_id = request.session.get('user_id')
    role = request.session.get('role')
    if not user_id or role != 'admin':
        return redirect('/login')

    total_users = CustomUser.objects.filter(role='user').count()
    total_games = Game.objects.count()
    total_bookings = Booking.objects.count()
    total_revenue = Payment.objects.filter(status='success').aggregate(total=Sum('amount'))['total'] or 0
    pending_complaints = Complaint.objects.filter(status='open').count()
    new_inquiries = Inquiry.objects.filter(status='new').count()
    recent_bookings = Booking.objects.all().order_by('-booked_at')[:10]
    recent_payments = Payment.objects.filter(status='success').order_by('-paid_at')[:10]

    return render(request, 'admin_dashboard.html', {
        'total_users': total_users, 'total_games': total_games, 'total_bookings': total_bookings,
        'total_revenue': total_revenue, 'pending_complaints': pending_complaints, 'new_inquiries': new_inquiries,
        'recent_bookings': recent_bookings, 'recent_payments': recent_payments,
    })


def admin_games(request):
    user_id = request.session.get('user_id')
    role = request.session.get('role')
    if not user_id or role != 'admin':
        return redirect('/login')
    return render(request, 'admin_games.html', {'games': Game.objects.all().order_by('-created_at')})


def admin_add_game(request):
    user_id = request.session.get('user_id')
    role = request.session.get('role')
    if not user_id or role != 'admin':
        return redirect('/login')
    if request.method == 'POST':
        Game.objects.create(name=request.POST.get('name', ''), description=request.POST.get('description', ''), category=request.POST.get('category', 'action'), price_per_hour=request.POST.get('price_per_hour', 0), max_players=request.POST.get('max_players', 1), image=request.FILES.get('image'))
        return redirect('/admin-games')
    return render(request, 'admin_add_game.html', {'categories': Game.CATEGORY_CHOICES})


def admin_edit_game(request, game_id):
    user_id = request.session.get('user_id')
    role = request.session.get('role')
    if not user_id or role != 'admin':
        return redirect('/login')
    try:
        game = Game.objects.get(id=game_id)
    except Game.DoesNotExist:
        return redirect('/admin-games')
    if request.method == 'POST':
        game.name = request.POST.get('name', game.name)
        game.description = request.POST.get('description', game.description)
        game.category = request.POST.get('category', game.category)
        game.price_per_hour = request.POST.get('price_per_hour', game.price_per_hour)
        game.max_players = request.POST.get('max_players', game.max_players)
        game.is_active = request.POST.get('is_active') == 'on'
        if request.FILES.get('image'):
            game.image = request.FILES.get('image')
        game.save()
        return redirect('/admin-games')
    return render(request, 'admin_edit_game.html', {'game': game, 'categories': Game.CATEGORY_CHOICES})


def admin_delete_game(request, game_id):
    user_id = request.session.get('user_id')
    role = request.session.get('role')
    if not user_id or role != 'admin':
        return redirect('/login')
    try:
        Game.objects.get(id=game_id).delete()
    except Game.DoesNotExist:
        pass
    return redirect('/admin-games')


def admin_slots(request):
    user_id = request.session.get('user_id')
    role = request.session.get('role')
    if not user_id or role != 'admin':
        return redirect('/login')
    return render(request, 'admin_slots.html', {'slots': Slot.objects.all().order_by('-date', '-start_time')})


def admin_add_slot(request):
    user_id = request.session.get('user_id')
    role = request.session.get('role')
    if not user_id or role != 'admin':
        return redirect('/login')
    if request.method == 'POST':
        try:
            game = Game.objects.get(id=request.POST.get('game_id'))
        except Game.DoesNotExist:
            return redirect('/admin-slots')
        Slot.objects.create(game=game, date=request.POST.get('date'), start_time=request.POST.get('start_time'), end_time=request.POST.get('end_time'), status='available')
        return redirect('/admin-slots')
    return render(request, 'admin_add_slot.html', {'games': Game.objects.filter(is_active=True)})


def admin_delete_slot(request, slot_id):
    user_id = request.session.get('user_id')
    role = request.session.get('role')
    if not user_id or role != 'admin':
        return redirect('/login')
    try:
        Slot.objects.get(id=slot_id).delete()
    except Slot.DoesNotExist:
        pass
    return redirect('/admin-slots')


def admin_bookings(request):
    user_id = request.session.get('user_id')
    role = request.session.get('role')
    if not user_id or role != 'admin':
        return redirect('/login')
    return render(request, 'admin_bookings.html', {'bookings': Booking.objects.all().order_by('-booked_at')})


def admin_update_booking(request, booking_id):
    user_id = request.session.get('user_id')
    role = request.session.get('role')
    if not user_id or role != 'admin':
        return redirect('/login')
    try:
        booking = Booking.objects.get(id=booking_id)
    except Booking.DoesNotExist:
        return redirect('/admin-bookings')
    if request.method == 'POST':
        new_status = request.POST.get('status', booking.status)
        booking.status = new_status
        booking.save()
        if new_status == 'cancelled':
            booking.slot.status = 'available'
            booking.slot.save()
    return redirect('/admin-bookings')


def admin_payments(request):
    user_id = request.session.get('user_id')
    role = request.session.get('role')
    if not user_id or role != 'admin':
        return redirect('/login')
    return render(request, 'admin_payments.html', {'payments': Payment.objects.all().order_by('-paid_at')})


def admin_complaints(request):
    user_id = request.session.get('user_id')
    role = request.session.get('role')
    if not user_id or role != 'admin':
        return redirect('/login')
    return render(request, 'admin_complaints.html', {'complaints': Complaint.objects.all().order_by('-created_at')})


def admin_reply_complaint(request, complaint_id):
    user_id = request.session.get('user_id')
    role = request.session.get('role')
    if not user_id or role != 'admin':
        return redirect('/login')
    try:
        complaint = Complaint.objects.get(id=complaint_id)
    except Complaint.DoesNotExist:
        return redirect('/admin-complaints')
    if request.method == 'POST':
        complaint.admin_reply = request.POST.get('admin_reply', '')
        complaint.status = request.POST.get('status', 'resolved')
        complaint.save()
    return redirect('/admin-complaints')


def admin_inquiries(request):
    user_id = request.session.get('user_id')
    role = request.session.get('role')
    if not user_id or role != 'admin':
        return redirect('/login')
    return render(request, 'admin_inquiries.html', {'inquiries': Inquiry.objects.all().order_by('-created_at')})


def admin_reply_inquiry(request, inquiry_id):
    user_id = request.session.get('user_id')
    role = request.session.get('role')
    if not user_id or role != 'admin':
        return redirect('/login')
    try:
        inquiry = Inquiry.objects.get(id=inquiry_id)
    except Inquiry.DoesNotExist:
        return redirect('/admin-inquiries')
    if request.method == 'POST':
        inquiry.admin_reply = request.POST.get('admin_reply', '')
        inquiry.status = request.POST.get('status', 'replied')
        inquiry.save()
    return redirect('/admin-inquiries')


def admin_users(request):
    user_id = request.session.get('user_id')
    role = request.session.get('role')
    if not user_id or role != 'admin':
        return redirect('/login')
    return render(request, 'admin_users.html', {'users': CustomUser.objects.all().order_by('-created_at')})


def admin_feedbacks(request):
    user_id = request.session.get('user_id')
    role = request.session.get('role')
    if not user_id or role != 'admin':
        return redirect('/login')
    return render(request, 'admin_feedbacks.html', {'feedbacks': Feedback.objects.all().order_by('-created_at')})
