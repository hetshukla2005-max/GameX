"""
URL configuration for Myproject project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from Myapp import views

urlpatterns = [
    path('django-admin/', admin.site.urls),

    # Public pages
    path('', views.index),
    path('about', views.about),
    path('contact', views.contact),

    # Auth
    path('signup', views.signup),
    path('login', views.login),
    path('logout', views.logout),
    path('change-password', views.change_password),
    path('forgot-password', views.forgot_password),
    path('verify-otp', views.verify_otp),
    path('reset-password', views.reset_password),

    # Games
    path('games', views.games),
    path('game-detail/<int:game_id>', views.game_detail),

    # Booking & Payment
    path('book-slot', views.book_slot),
    path('payment', views.payment_page),
    path('payment-success', views.payment_success),

    # User dashboard
    path('user-dashboard', views.user_dashboard),
    path('submit-feedback', views.submit_feedback),
    path('submit-complaint', views.submit_complaint),

    # Admin dashboard
    path('admin-dashboard', views.admin_dashboard),
    path('admin-games', views.admin_games),
    path('admin-add-game', views.admin_add_game),
    path('admin-edit-game/<int:game_id>', views.admin_edit_game),
    path('admin-delete-game/<int:game_id>', views.admin_delete_game),
    path('admin-slots', views.admin_slots),
    path('admin-add-slot', views.admin_add_slot),
    path('admin-delete-slot/<int:slot_id>', views.admin_delete_slot),
    path('admin-bookings', views.admin_bookings),
    path('admin-update-booking/<int:booking_id>', views.admin_update_booking),
    path('admin-payments', views.admin_payments),
    path('admin-complaints', views.admin_complaints),
    path('admin-reply-complaint/<int:complaint_id>', views.admin_reply_complaint),
    path('admin-inquiries', views.admin_inquiries),
    path('admin-reply-inquiry/<int:inquiry_id>', views.admin_reply_inquiry),
    path('admin-users', views.admin_users),
    path('admin-feedbacks', views.admin_feedbacks),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATICFILES_DIRS[0])
