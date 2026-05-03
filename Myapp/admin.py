from django.contrib import admin
from Myapp.models import *
# Register your models here.

@admin.register(CustomUser)
class CustomUserAdmin(admin.ModelAdmin):
    list_display = ['username', 'email', 'password','phone','role','profile_image','created_at']

@admin.register(Game)
class GameAdmin(admin.ModelAdmin):
    list_display = ['name', 'description','category','image','price_per_hour','max_players','is_active','created_at']

@admin.register(Slot)
class SlotAdmin(admin.ModelAdmin):
    list_display = ['game', 'date','start_time','end_time','status','created_at']

@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ['user','game','slot','num_players','total_price','status','razorpay_order_id','booked_at']

@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ['booking','razorpay_order_id','razorpay_payment_id','razorpay_signature','amount','status','paid_at']

@admin.register(Feedback)
class FeedbackAdmin(admin.ModelAdmin):
    list_display = ['user','game','rating','message','created_at']

@admin.register(Complaint)
class ComplaintAdmin(admin.ModelAdmin):
    list_display = ['user','subject','message','status','admin_reply','created_at']

@admin.register(Inquiry)
class InquiryAdmin(admin.ModelAdmin):
    list_display = ['name','email','phone','subject','message','status','admin_reply','created_at']

