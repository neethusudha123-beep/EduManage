from django.contrib import admin,messages
from .models import Trainer, BDM
from django.utils.html import format_html
from django.contrib.auth.models import User
from django.contrib.auth.admin import UserAdmin
from django.utils.timezone import now
from django.db.models import Sum
from .models import Certification,StaffLeaveRequest,MonthlyReport,Payment,Lead,Student,Batch,StudentIDCard
from django.utils import timezone
from django.shortcuts import redirect
from django.urls import path
from django.utils.html import format_html

# -------- Trainer Admin --------
@admin.register(Trainer)
class TrainerAdmin(admin.ModelAdmin):
    list_display = ('first_name', 'last_name', 'email', 'phone', 'expertise', 'experience_level', 'date_of_joining', 'profile_image_tag')
    readonly_fields = ('profile_image_tag',)
    search_fields = ('first_name', 'last_name', 'email', 'phone')
    list_filter = ('experience_level', 'date_of_joining')

    def profile_image_tag(self, obj):
        if obj.profile_image:
            return format_html('<img src="{}" width="50" height="50" style="border-radius:50%;" />', obj.profile_image.url)
        return "-"
    profile_image_tag.short_description = 'Profile Image'


# -------- BDM Admin --------
@admin.register(BDM)
class BDMAdmin(admin.ModelAdmin):
    list_display = ('first_name', 'last_name', 'email', 'phone', 'region', 'experience_level', 'date_of_joining', 'notification_enabled', 'profile_image_tag')
    readonly_fields = ('profile_image_tag',)
    search_fields = ('first_name', 'last_name', 'email', 'phone', 'region')
    list_filter = ('region', 'experience_level', 'notification_enabled', 'date_of_joining')

    def profile_image_tag(self, obj):
        if obj.profile_image:
            return format_html('<img src="{}" width="50" height="50" style="border-radius:50%;" />', obj.profile_image.url)
        return "-"
    profile_image_tag.short_description = 'Profile Image'


class CustomUserAdmin(UserAdmin):
    list_display = ('username', 'email', 'get_role', 'is_staff', 'is_active')
    list_filter = ('groups', 'is_staff', 'is_active')

    def get_role(self, obj):
        groups = obj.groups.values_list('name', flat=True)
        return ", ".join(groups) if groups else "-"

    get_role.short_description = 'Role'

# replace default UserAdmin with ours
admin.site.unregister(User)
admin.site.register(User, CustomUserAdmin)
####certificates approval###

@admin.register(Certification)
class CertificationAdmin(admin.ModelAdmin):
    list_display = ("id", "student", "eligible","overall_percent", "approved_by_trainer","trainer_remarks", "approved_by_admin", "issued", "issued_on")
    list_filter = ("eligible", "approved_by_trainer", "approved_by_admin", "issued")
    search_fields = ("student__first_name", "student__last_name", "student__user__username")
    actions = ["approve_certificates", "reject_certificates", "issue_certificates"]

    def approve_certificates(self, request, queryset):
        updated = queryset.update(approved_by_admin=True)
        self.message_user(request, f"{updated} certifications approved by admin.")
    approve_certificates.short_description = "Approve selected certifications"

    def reject_certificates(self, request, queryset):
        updated = queryset.update(approved_by_admin=False)
        self.message_user(request, f"{updated} certifications rejected by admin.")
    reject_certificates.short_description = "Reject selected certifications"

    def issue_certificates(self, request, queryset):
        updated = queryset.update(issued=True, issued_on=timezone.now().date())
        self.message_user(request, f"{updated} certifications issued.")
    issue_certificates.short_description = "Issue selected certifications"




# 3. Staff Leave Request Admin
@admin.register(StaffLeaveRequest)
class StaffLeaveRequestAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "role", "from_date", "to_date", "status", "reason")  # Added reason)
    list_filter = ("role", "status")
    search_fields = ("user__username",)
    actions = ["approve_leave", "reject_leave"]

    def approve_leave(self, request, queryset):
        queryset.update(status="Approved")
    approve_leave.short_description = "Approve selected staff leave requests"

    def reject_leave(self, request, queryset):
        queryset.update(status="Rejected")
    reject_leave.short_description = "Reject selected staff leave requests"

# 4. MonthlyReport Admin
@admin.register(MonthlyReport)
class MonthlyReportAdmin(admin.ModelAdmin):
    list_display = ("month", "created_at")
    readonly_fields = ("details_html",)  # show HTML table
    change_list_template = "admin/academy/monthlyreport/change_list.html"  # custom template for button

    # --- Render HTML in admin ---
    def details_html(self, obj):
        return format_html(obj.details)

    details_html.short_description = "Report Details"

    # --- Add custom URL for Generate Report button ---
    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path("generate/", self.admin_site.admin_view(self.generate_report), name="generate-monthly-report")
        ]
        return custom_urls + urls

    # --- Method to generate report automatically ---
    def generate_report(self, request):
        today = now().date()
        month_name = today.strftime("%B %Y")

        # --- Prevent duplicate report for same month ---
        if MonthlyReport.objects.filter(month=month_name).exists():
            self.message_user(request, f"Report for {month_name} already exists.", messages.WARNING)
            return redirect("..")

        # --- Monthly Stats ---
        total_leads = Lead.objects.count()
        converted = Lead.objects.filter(status="Converted").count()
        new_students = Student.objects.filter(date_registered__month=today.month).count()
        total_collected = Payment.objects.aggregate(Sum("amount_paid"))["amount_paid__sum"] or 0
        certifications = Certification.objects.filter(issued_on__month=today.month).count()

        # --- Batch-wise Details ---
        batches = Batch.objects.all()
        batch_rows = ""
        for batch in batches:
            student_list = ", ".join([f"{s.first_name} {s.last_name}" for s in batch.students.all()])
            trainer_name = batch.trainer.user.get_full_name() if batch.trainer else "N/A"
            batch_rows += f"""
            <tr>
                <td>{batch.name}</td>
                <td>{trainer_name}</td>
                <td>{student_list or "No students"}</td>
            </tr>
            """

        batch_table = f"""
        <h3>Batch-wise Student Details</h3>
        <table border="1" cellpadding="5" cellspacing="0">
            <tr>
                <th>Batch</th>
                <th>Trainer</th>
                <th>Students</th>
            </tr>
            {batch_rows}
        </table>
        """

        # --- Combine stats + batch table ---
        report_text = f"""
        <h2>Monthly Report: {month_name}</h2>
        <table border="1" cellpadding="5" cellspacing="0">
            <tr><th>Category</th><th>Count / Amount</th></tr>
            <tr><td>Total Leads</td><td>{total_leads}</td></tr>
            <tr><td>Converted Leads</td><td>{converted}</td></tr>
            <tr><td>New Students</td><td>{new_students}</td></tr>
            <tr><td>Total Collected (₹)</td><td>{total_collected}</td></tr>
            <tr><td>Certifications Done</td><td>{certifications}</td></tr>
        </table>
        {batch_table}
        """

        # --- Save report ---
        MonthlyReport.objects.create(month=month_name, details=report_text)
        self.message_user(request, f"Monthly Report for {month_name} generated successfully.", messages.SUCCESS)
        return redirect("..")


#paymnt and invoice validation
#paymnt and invoice validation
@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("id", "student", "payment_type", "amount_paid", "balance_amount", "status", "date_paid")
    actions = ["mark_as_validated"]

    def mark_as_validated(self, request, queryset):
        updated = queryset.update(status="validated")
        self.message_user(request, f"{updated} payment(s) marked as validated.")
    mark_as_validated.short_description = "Mark selected payments as validated"

###ID card###
@admin.register(StudentIDCard)
class StudentIDCardAdmin(admin.ModelAdmin):
    list_display = ("student", "is_issued", "issued_at", "issued_by")
    list_filter = ("is_issued",)
    actions = ["issue_selected_cards"]

    def issue_selected_cards(self, request, queryset):
        updated = 0
        for card in queryset.filter(is_issued=False):
            card.is_issued = True
            card.issued_at = timezone.now()
            card.issued_by = request.user
            card.save()
            updated += 1
        self.message_user(request, f"{updated} ID card(s) issued successfully.")
    issue_selected_cards.short_description = "Issue selected ID cards"
