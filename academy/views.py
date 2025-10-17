from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from .models import Lead, FollowUp  # make sure FollowUp is imported
from .forms import LeadForm, FollowUpForm,CounselorForm,OnboardingForm  # import FollowUpForm here

from .models import BDM, Trainer, Student, Lead, Payment,Onboarding
from .forms import LeadForm, StudentForm, PaymentForm,OnlineClassForm
from django import forms
from .models import Batch, Attendance, Feedback, StudentIssue,StudentDocument,EnrollmentLetter,StudentIDCard,Telecaller,TrainerFeedback
from .forms import BatchForm, AttendanceForm, FeedbackForm, StudentIssueForm,DocumentForm,CertificationAdminApprovalForm,TelecallerForm,TrainerFeedbackForm
# ----------------- Reports & Analytics -----------------
from django.db import models
from django.db.models import Count, Sum, Avg, Q, Case, When


from django.utils.timezone import now
from django.utils import timezone
from django.contrib.auth.models import User
from django.contrib.admin.views.decorators import staff_member_required
from django.http import HttpResponse
from .forms import StaffLeaveRequestForm






###########################
from .models import (
    LessonPlan, LessonProgress, CourseExtensionRequest,
    Exam, ExamResult, Certification,
    PlacementInterest, PlacementActivity, LeaveRequest
)
from .forms import (
    LessonPlanForm, LessonProgressForm, CourseExtensionRequestForm,
    ExamForm, ExamResultForm, CertificationReviewForm, CertificationStudentConfirmForm,
    PlacementInterestForm, PlacementActivityForm, LeaveRequestForm,LMSContentForm,BooksIssuedForm
)
from .utils import attendance_percent, fees_cleared, academics_percent, is_exam_eligible, is_certification_eligible
from django.db import transaction

from .models import LeaveRequest
from .models import LMSContent, LMSAccess, BooksIssued





# ----------------- Role Checks -----------------
def is_bdm(user):
    return hasattr(user, "bdm")

def is_trainer(user):
    return hasattr(user, "trainer")

def is_student(user):
    return hasattr(user, "student")

# ----------------- Auth Views -----------------
def home(request):
    return render(request, "academy/home.html")

def user_login(request):
    if request.method == "POST":
        username = request.POST["username"]
        password = request.POST["password"]
        user = authenticate(request, username=username, password=password)

        if user:
            login(request, user)
            if is_bdm(user):
                return redirect("bdm_dashboard")
            elif is_trainer(user):
                return redirect("trainer_dashboard")
            elif is_student(user):
                return redirect("student_dashboard")
            else:
                messages.error(request, "Role not assigned to this user.")
                return redirect("home")
        else:
            messages.error(request, "❌ Invalid username or password", extra_tags="login")
            return redirect("home")
    return render(request, "academy/home.html")

def user_logout(request):
    logout(request)
    return redirect("home")


# ----------------- BDM Dashboard -----------------
@login_required
@user_passes_test(is_bdm)
def bdm_dashboard(request):
    bdm_user = BDM.objects.get(user=request.user)

    # Leads, Students, Payments
    leads = Lead.objects.filter(bdm=bdm_user)
    students = Student.objects.filter(bdm=bdm_user)
    payments = Payment.objects.filter(student__bdm=bdm_user)

    # Old onboarding pending count (you can remove this if using new counts)
    # onboarding_pending_count = Student.objects.filter(
    #     bdm=bdm_user, onboarding__documents_collected=False
    # ).count()

    # Academic Coordination counts
    batches = Batch.objects.all()  # Pass batches to template
    total_batches = batches.count()
    # attendance_pending = Attendance.objects.filter(status="Absent").count()
    # feedback_pending = Feedback.objects.filter(comments__exact="").count()
    # unresolved_issues = StudentIssue.objects.filter(resolved=False).count()

    # ------------------ New Onboarding Counts ------------------
    unverified_documents_count = StudentDocument.objects.filter(is_verified=False).count()
    unsigned_enrollment_count = EnrollmentLetter.objects.filter(is_signed=False).count()
    unissued_idcards_count = StudentIDCard.objects.filter(issued_at__isnull=True).count()
    # -----------------------------------------------------------
    # ---------------- LMS & Books ----------------
    lms_contents = LMSContent.objects.all().order_by("-uploaded_at")[:5]
    books_issued = BooksIssued.objects.all().order_by("-issue_date")[:5]
    # Placement activities (latest 5 across all BDM students)
    placement_activities = PlacementActivity.objects.filter(student__in=students).order_by("-drive_date")[:5]

    context = {
        "bdm_user": bdm_user,
        "leads": leads,
        "students": students,
        "payments": payments,
        "total_leads": leads.count(),
        "total_students": students.count(),
        "total_payments": payments.count(),
        # "onboarding_pending_count": onboarding_pending_count,  # old, optional
        "batches": batches,
        "total_batches": total_batches,
        # "attendance_pending": attendance_pending,
        # "feedback_pending": feedback_pending,
        # "unresolved_issues": unresolved_issues,
        "recent_students": students.order_by('-date_registered')[:5],
        # --------- Add new onboarding counts to context ---------
        "unverified_documents_count": unverified_documents_count,
        "unsigned_enrollment_count": unsigned_enrollment_count,
        "unissued_idcards_count": unissued_idcards_count,
        "lms_contents": lms_contents,
        "books_issued": books_issued,
        "placement_activities": placement_activities,
    }

    return render(request, "academy/bdm_dashboard.html", context)

# ----------------- Trainer Dashboard -----------------
@login_required
@user_passes_test(lambda u: hasattr(u, "trainer"))
def trainer_dashboard(request):
    trainer_user = Trainer.objects.get(user=request.user)

    # Batches assigned to this trainer
    batches = Batch.objects.filter(trainer=trainer_user)

    # Students assigned to trainer's batches
    students = Student.objects.filter(batch__in=batches)
    total_students = students.count()

    # Total courses (assuming each batch has a course)
    total_courses = batches.values('course').distinct().count()

    # Pending leave requests in trainer's batches
    pending_leaves = LeaveRequest.objects.filter(batch__in=batches, status="Pending")
    all_leaves = LeaveRequest.objects.filter(batch__in=batches).order_by("-created_at")

    # Ensure Certification objects exist for all students
    for s in students:
        Certification.objects.get_or_create(student=s)

    # Pending certification reviews for students in trainer's batches
    pending_certifications = Certification.objects.filter(
        student__batch__in=batches,
        approved_by_trainer=False
    )
    # Fetch feedbacks related to this trainer
    feedbacks = TrainerFeedback.objects.filter(trainer=trainer_user).order_by('-created_at')

    # Compute average rating
    avg_rating = feedbacks.aggregate(avg=Avg('rating'))['avg']

    # new for issues
    issues = StudentIssue.objects.order_by("-created_at")

    context = {
        "trainer_user": trainer_user,
        "batches": batches,
        "total_students": total_students,
        "total_courses": total_courses,
        "pending_leaves": pending_leaves,
        "all_leaves": all_leaves,
        "pending_certifications": pending_certifications,
        "feedback_data": feedbacks,
        "avg_rating": avg_rating,
        "issues": issues,
    }

    return render(request, "academy/trainer_dashboard.html", context)

# ----------------- Student Dashboard -----------------

@login_required
@user_passes_test(is_student)
def student_dashboard(request):
    try:
        student_user = Student.objects.get(user=request.user)
    except Student.DoesNotExist:
        messages.error(request, "Student profile not found.")
        return redirect("home")

    # ---------------- Documents ----------------
    documents = StudentDocument.objects.filter(student=request.user)
    required_docs = ["PHOTO", "AADHAAR", "CERTIFICATE", "RESIDENCE"]

    document_status = []
    for doc_type in required_docs:
        docs_of_type = documents.filter(document_type=doc_type)
        if docs_of_type.exists():
            verified = docs_of_type.filter(is_verified=True).exists()
            document_status.append({
                "type": doc_type,
                "verified": verified,
                "uploaded": True,
            })
        else:
            document_status.append({
                "type": doc_type,
                "verified": False,
                "uploaded": False,
            })

    # ---------------- Enrollment Letter ----------------
    letter = EnrollmentLetter.objects.filter(student=request.user).first()
    enrollment_signed = letter.is_signed if letter else False

    # ---------------- ID Card ----------------
    # ---------------- ID Card ----------------
    id_card = StudentIDCard.objects.filter(student=request.user).first()
    id_card_status = "⏳ Pending"

    if id_card and id_card.is_issued and id_card.issued_at:
        id_card_status = "✅ Issued"

    # ---------------- Progress Calculation ----------------
    total_steps = 6
    completed_steps = sum([1 for d in document_status if d["verified"]])
    if letter and letter.is_signed:
        completed_steps += 1
    if id_card and id_card.issued_at:
        completed_steps += 1

    progress_percent = round((completed_steps / total_steps) * 100)

    # ---------------- Payments ----------------
    # ---------------- Payments ----------------
    payments = Payment.objects.filter(student=student_user).order_by('date_paid', 'id')
    total_fee = student_user.batch.fees_amount if student_user.batch else 0
    running_balance = total_fee

    for payment in payments:
        running_balance -= payment.amount_paid
        payment.balance = max(running_balance, 0)  # temporary attribute for template

    # ---------------- Attendance ----------------
    attendance = Attendance.objects.filter(student=student_user, batch=student_user.batch).order_by("-date")
    total_attendance = attendance.count()
    present_count = attendance.filter(status="Present").count()
    attendance_percent = round((present_count / total_attendance) * 100, 2) if total_attendance > 0 else 0

    # ---------------- Exam Results ----------------
    results = ExamResult.objects.filter(student=student_user).select_related("exam").order_by("-created_at")

    # ---------------- Placement Activities ----------------
    placements = PlacementActivity.objects.filter(student=student_user).order_by("-drive_date")

    # ---------------- Leave Requests ----------------
    leaves = LeaveRequest.objects.filter(student=student_user).order_by("-created_at")

    # ---------------- Certification ----------------
    cert = Certification.objects.filter(student=student_user).first()
    total_paid_for_cert = sum(p.amount_paid for p in payments)
    batch_fee = student_user.batch.fees_amount if student_user.batch else 0
    fees_cleared = total_paid_for_cert >= batch_fee

    cert_message = None
    if cert and cert.approved_by_admin:
        if fees_cleared:  # only show if fees cleared too
            cert_message = "🎉 Congratulations! You have passed all exams. You can download your certificate."
        else:
            cert_message = "✅ Your certificate is approved. Please clear pending fees to download."

    # ---------------- Lesson Plan & Progress ----------------
    lesson_plan = getattr(student_user.batch, "lesson_plan", None) if student_user.batch else None
    progress_entries = student_user.batch.progress_entries.select_related("trainer").all()[:5] if student_user.batch else []

    # Get latest LMS content for the student's batch
    lms_contents = LMSContent.objects.filter(batch=student_user.batch).order_by("-uploaded_at")

    # Get LMS content accessed by student
    accessed_content_ids = LMSAccess.objects.filter(student=student_user).values_list("content_id", flat=True)

    # LMS progress: number of accessed contents vs total contents
    total_contents = lms_contents.count()
    accessed_count = len(accessed_content_ids)
    progress_percent = round((accessed_count / total_contents) * 100, 2) if total_contents else 0

    # Books issued to this student
    books = BooksIssued.objects.filter(student=student_user).order_by("-issue_date")
    # ---------------- Student Issues ----------------
    issues = StudentIssue.objects.filter(student=request.user).order_by('-created_at')

    # ---------------- Placement Interest Form ----------------
    # Show form only if certificate is approved by admin
    if cert and cert.approved_by_admin:
        pi, _ = PlacementInterest.objects.get_or_create(student=student_user)
        placement_interest_form = PlacementInterestForm(instance=pi)
    else:
        placement_interest_form = None
    # ---------------- Context ----------------
    context = {
        "student_user": student_user,
        "document_status": document_status,
        "documents": documents,
        "letter": letter,
        "enrollment_signed": enrollment_signed,
        "id_card": id_card,
        "id_card_status": id_card_status,
        "progress_percent": progress_percent,
        "payments": payments,
        "attendance": attendance,
        "attendance_percent": attendance_percent,
        "results": results,
        "placements": placements,
        "leaves": leaves,
        "cert": cert,
        "total_paid_for_cert": total_paid_for_cert,
        "batch_fee": batch_fee,
        "fees_cleared": fees_cleared,
        "lesson_plan": lesson_plan,
        "progress_entries": progress_entries,
        "lms_contents": lms_contents,
        "accessed_content_ids": accessed_content_ids,
        "progress_percent": progress_percent,
        "books": books,
        "cert_message": cert_message,
        "issues": issues,
        "placement_interest_form": placement_interest_form,

    }

    return render(request, "academy/student_dashboard.html", context)

# ----------------- CRUD: Leads -----------------
######Inside leads generation##############

@login_required
@user_passes_test(is_bdm)
def add_lead(request):
    if request.method == "POST":
        form = LeadForm(request.POST)
        if form.is_valid():
            lead = form.save(commit=False)
            lead.bdm = BDM.objects.get(user=request.user)
            lead.save()
            messages.success(request, "Lead added successfully!")
            return redirect("bdm_dashboard")
    else:
        form = LeadForm()
    return render(request, "academy/lead_form.html", {"form": form})

####################student enquiry section in home page(outside lead)##########
def student_enquiry(request):
    if request.method == "POST":
        name = request.POST.get("name")
        email = request.POST.get("email")
        phone = request.POST.get("phone")
        course = request.POST.get("course")
        message = request.POST.get("message")

        # Get a default BDM (first one for now)
        bdm = BDM.objects.first()

        if not bdm:
            messages.error(request, "❌ No BDM available. Please contact admin.", extra_tags="enquiry")
            return redirect("home")

        Lead.objects.create(
            bdm=bdm,
            name=name,
            email=email,
            phone=phone,
            source="Website",
            campaign=course if course else "General",
            status="New"
        )

        messages.success(request, "✅ Your enquiry has been submitted successfully!", extra_tags="enquiry")
        return redirect("home")

    return redirect("home")

@login_required
@user_passes_test(is_bdm)
def leads_list(request):
    bdm_user = BDM.objects.get(user=request.user)
    leads = Lead.objects.filter(bdm=bdm_user)
    return render(request, "academy/leads_list.html", {"leads": leads})

@login_required
def edit_lead(request, lead_id):
    lead = get_object_or_404(Lead, id=lead_id)
    if request.method == "POST":
        form = LeadForm(request.POST, instance=lead)
        if form.is_valid():
            form.save()
            messages.success(request, "Lead updated successfully!")
            return redirect("lead_detail", lead_id=lead.id)
    else:
        form = LeadForm(instance=lead)
    return render(request, "academy/lead_form.html", {"form": form})

@login_required
@user_passes_test(lambda u: hasattr(u, 'bdm') or hasattr(u, 'counselor'))
def lead_detail(request, lead_id):
    lead = get_object_or_404(Lead, id=lead_id)
    followups = lead.followups.all().order_by('-date')  # latest first
    return render(request, "academy/lead_detail.html", {"lead": lead, "followups": followups})

#followup
@login_required
@user_passes_test(lambda u: hasattr(u, 'bdm') or hasattr(u, 'counselor'))
def add_followup(request, lead_id):
    lead = get_object_or_404(Lead, id=lead_id)
    if request.method == "POST":
        form = FollowUpForm(request.POST)
        if form.is_valid():
            followup = form.save(commit=False)
            followup.lead = lead
            followup.save()
            messages.success(request, "Follow-up added successfully!")
            return redirect("lead_detail", lead_id=lead.id)
    else:
        form = FollowUpForm()
    return render(request, "academy/followup_form.html", {"form": form, "lead": lead})

#################TEllecaller###############
@login_required
@user_passes_test(is_bdm)
def add_telecaller(request):
    if request.method == "POST":
        form = TelecallerForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Telecaller added successfully!")
            return redirect("bdm_dashboard")
    else:
        form = TelecallerForm()
    return render(request, "academy/telecaller_form.html", {"form": form})

@login_required
@user_passes_test(is_bdm)
def telecaller_list(request):
    telecallers = Telecaller.objects.all()
    return render(request, "academy/telecaller_list.html", {"telecallers": telecallers})


@login_required
def assign_lead(request, lead_id):
    lead = get_object_or_404(Lead, id=lead_id)
    telecallers = Telecaller.objects.all()  # list of telecallers to choose from

    if request.method == "POST":
        telecaller_id = request.POST.get("telecaller")
        telecaller = get_object_or_404(Telecaller, id=telecaller_id)
        lead.telecaller = telecaller
        lead.save()
        return redirect("leads_list")

    return render(request, "academy/assign_lead.html", {"lead": lead, "telecallers": telecallers})


# ----------------- CRUD: Students -----------------
# ----------------- Add Student -----------------
@login_required
@user_passes_test(is_bdm)
def add_student(request):
    if request.method == "POST":
        form = StudentForm(request.POST, request.FILES)
        if form.is_valid():
            student = form.save(commit=False)
            student.bdm = BDM.objects.get(user=request.user)
            student.save()

            # Render success immediately to show generated password
            return render(
                request,
                "academy/student_success.html",
                {
                    "student": student,
                    "username": student.email,
                    "password": student.plain_password,
                },
            )
    else:
        form = StudentForm()

    return render(request, "academy/student_form.html", {"form": form})

# ----------------- Edit Student -----------------
@login_required
@user_passes_test(is_bdm)
def edit_student(request, student_id):
    student = get_object_or_404(Student, id=student_id)
    if request.method == "POST":
        form = StudentForm(request.POST, request.FILES, instance=student)
        if form.is_valid():
            form.save()
            messages.success(request, f"{student.first_name} updated successfully!")
            return redirect("students_list")
    else:
        form = StudentForm(instance=student)
    return render(request, "academy/student_form.html", {"form": form, "student": student})

# ----------------- Delete Student -----------------
@login_required
@user_passes_test(is_bdm)
def delete_student(request, student_id):
    student = get_object_or_404(Student, id=student_id)
    if request.method == "POST":
        if student.user:
            student.user.delete()  # delete linked User
        student.delete()
        messages.success(request, "Student deleted successfully!")
        return redirect("students_list")
    return render(request, "academy/student_confirm_delete.html", {"student": student})

# ----------------- List Students -----------------
@login_required
@user_passes_test(is_bdm)
def students_list(request):
    bdm_user = BDM.objects.get(user=request.user)
    students = Student.objects.filter(bdm=bdm_user)
    return render(request, "academy/students_list.html", {"students": students})

# ----------------- Student Success -----------------
@login_required
@user_passes_test(is_bdm)
def student_success(request, student_id):
    student = get_object_or_404(Student, id=student_id)
    return render(
        request,
        "academy/student_success.html",
        {
            "student": student,
            "username": student.email,
            "password": student.plain_password,  # only available immediately after creation
        },
    )
# ----------------- CRUD: Payments -----------------
@login_required
@user_passes_test(is_bdm)
def add_payment(request, student_id):
    student = get_object_or_404(Student, id=student_id)
    if request.method == "POST":
        form = PaymentForm(request.POST)
        if form.is_valid():
            payment = form.save(commit=False)
            payment.student = student
            payment.save()
            messages.success(request, "Payment added successfully!")
            return redirect("bdm_dashboard")
    else:
        form = PaymentForm()
    return render(request, "academy/payment_form.html", {"form": form, "student": student})

@login_required
@user_passes_test(is_bdm)
def payments_list(request):
    bdm_user = BDM.objects.get(user=request.user)
    payments = Payment.objects.filter(student__bdm=bdm_user).order_by('date_paid')

    # Calculate running balance dynamically
    student_balances = {}
    for payment in payments:
        student_id = payment.student.id
        # Get total fees safely
        total_fees = payment.student.batch.fees_amount if payment.student.batch else 0

        if student_id not in student_balances:
            student_balances[student_id] = total_fees
        # Subtract amount paid
        student_balances[student_id] -= payment.amount_paid
        # Attach dynamic balance to payment instance
        payment.dynamic_balance = max(student_balances[student_id], 0)

    return render(request, "academy/payments_list.html", {"payments": payments})


@login_required
@user_passes_test(is_bdm)
def bdm_add_payment_page(request):
    # List all students
    students = Student.objects.all()

    context = {
        "students": students
    }
    return render(request, "academy/bdm_payments_list.html", context)

# @login_required
# def trainer_courses(request):
#     try:
#         trainer_user = Trainer.objects.get(email=request.user.email)
#     except Trainer.DoesNotExist:
#         messages.error(request, "Trainer profile not found.")
#         return redirect("home")
#
#     # Get batches linked to this trainer
#     batches = trainer_user.batches.all()  # using related_name="batches"
#
#     context = {
#         "trainer_user": trainer_user,
#         "batches": batches,
#         "total_batches": batches.count(),
#     }
#     return render(request, "academy/trainer_courses.html", context)




@login_required
@user_passes_test(is_student)
def student_payments(request):
    student_user = Student.objects.get(user=request.user)
    payments_qs = Payment.objects.filter(student=student_user).order_by('date_paid')

    total_fee = student_user.batch.fees_amount if student_user.batch else 0
    running_balance = total_fee
    payments = []

    for p in payments_qs:
        running_balance -= p.amount_paid
        payments.append({
            "id": p.id,
            "payment_type": p.payment_type,
            "amount_paid": p.amount_paid,
            "balance": max(running_balance, 0),  # decreasing balance
            "date_paid": p.date_paid,
            "status": p.status,
        })

    context = {
        "student_user": student_user,
        "payments": payments,
    }
    return render(request, "academy/student_payments.html", context)
###student add payment###############
@login_required
@user_passes_test(is_student)
def add_balance_payment(request):
    student = Student.objects.get(user=request.user)

    if request.method == "POST":
        form = PaymentForm(request.POST, request.FILES)  # include document upload
        if form.is_valid():
            payment = form.save(commit=False)
            payment.student = student

            # ✅ Calculate balance before saving
            total_fee = student.batch.fees_amount if student.batch else 0
            last_payment = Payment.objects.filter(student=student).order_by("-date_paid").first()
            previous_balance = last_payment.balance_amount if last_payment else total_fee

            payment.balance_amount = max(previous_balance - payment.amount_paid, 0)
            payment.save()

            messages.success(request, "Your payment has been submitted and is pending validation!")
            return redirect("student_payments")
    else:
        form = PaymentForm()

    return render(request, "academy/student_add_payment.html", {"form": form, "student": student})



@login_required
@user_passes_test(is_student)
def student_profile(request):
    student_user = Student.objects.get(user=request.user)
    if request.method == "POST":
        form = StudentForm(request.POST, request.FILES, instance=student_user)
        if form.is_valid():
            form.save()
            messages.success(request, "Profile updated successfully!")
            return redirect("student_dashboard")
    else:
        form = StudentForm(instance=student_user)

    return render(request, "academy/student_profile.html", {"form": form, "student_user": student_user})

# #################TEllecaller####
# @login_required
# @user_passes_test(is_bdm)
# def add_telecaller(request):
#     if request.method == "POST":
#         form = TelecallerForm(request.POST)
#         if form.is_valid():
#             form.save()
#             messages.success(request, "Telecaller added successfully!")
#             return redirect("bdm_dashboard")
#     else:
#         form = TelecallerForm()
#     return render(request, "academy/telecaller_form.html", {"form": form})
#
# @login_required
# def assign_lead(request, lead_id):
#     lead = get_object_or_404(Lead, id=lead_id)
#     telecallers = Telecaller.objects.all()  # list of telecallers to choose from
#
#     if request.method == "POST":
#         telecaller_id = request.POST.get("telecaller")
#         telecaller = get_object_or_404(Telecaller, id=telecaller_id)
#         lead.telecaller = telecaller
#         lead.save()
#         return redirect("leads_list")
#
#     return render(request, "academy/assign_lead.html", {"lead": lead, "telecallers": telecallers})
# @login_required
# @user_passes_test(is_bdm)
# def add_counselor(request):
#     if request.method == "POST":
#         form = CounselorForm(request.POST)
#         if form.is_valid():
#             form.save()
#             messages.success(request, "Counselor added successfully!")
#             return redirect("bdm_dashboard")
#     else:
#         form = CounselorForm()
#     return render(request, "academy/counselor_form.html", {"form": form})





# Only BDM can manage onboarding
# @login_required
# @user_passes_test(lambda u: hasattr(u, 'bdm'))
# def onboarding_list(request):
#     bdm_user = BDM.objects.get(user=request.user)
#     students = Student.objects.filter(bdm=bdm_user)
#     return render(request, 'academy/onboarding_list.html', {'students': students})
#
# @login_required
# @user_passes_test(lambda u: hasattr(u, 'bdm'))
# def manage_onboarding(request, student_id):
#     student = get_object_or_404(Student, id=student_id)
#     onboarding, created = Onboarding.objects.get_or_create(student=student)
#
#     if request.method == "POST":
#         form = OnboardingForm(request.POST, instance=onboarding)
#         if form.is_valid():
#             form.save()
#             messages.success(request, f"Onboarding updated for {student.first_name} {student.last_name}")
#             return redirect('onboarding_list')
#     else:
#         form = OnboardingForm(instance=onboarding)
#
#     return render(request, 'academy/onboarding_form.html', {'form': form, 'student': student})



#################BDM################
# ----------------- Batches -----------------
@login_required
@user_passes_test(is_bdm)
def batches_list(request):
    batches = Batch.objects.all()
    return render(request, "academy/batches_list.html", {"batches": batches})

@login_required
@user_passes_test(is_bdm)
def add_batch(request):
    if request.method == "POST":
        form = BatchForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect("batches_list")
    else:
        form = BatchForm()
    return render(request, "academy/batch_form.html", {"form": form})

@login_required
@user_passes_test(is_bdm)
def edit_batch(request, batch_id):
    batch = get_object_or_404(Batch, id=batch_id)
    if request.method == "POST":
        form = BatchForm(request.POST, instance=batch)
        if form.is_valid():
            form.save()
            return redirect("batches_list")
    else:
        form = BatchForm(instance=batch)
    return render(request, "academy/batch_form.html", {"form": form})

######trainer batch view##########
@login_required
@user_passes_test(lambda u: hasattr(u, "trainer"))
def trainer_my_batches(request):
    trainer_user = Trainer.objects.get(user=request.user)
    batches = Batch.objects.filter(trainer=trainer_user)

    context = {
        "trainer_user": trainer_user,
        "batches": batches,
    }
    return render(request, "academy/trainer_batches.html", context)


# # ----------------- Attendance -----------------#####delete part
# @login_required
# @user_passes_test(is_bdm)
# def attendance_list(request, batch_id):
#     batch = get_object_or_404(Batch, id=batch_id)
#     attendance = batch.attendance.all()
#     return render(request, "academy/attendance_list.html", {"attendance": attendance, "batch": batch})
#
# @login_required
# @user_passes_test(is_bdm)
# def add_attendance(request, batch_id):
#     batch = get_object_or_404(Batch, id=batch_id)
#
#     if request.method == "POST":
#         form = AttendanceForm(request.POST)
#         if form.is_valid():
#             attendance = form.save(commit=False)
#             attendance.batch = batch  # assign batch explicitly
#             attendance.save()
#             return redirect("attendance_list", batch_id=batch.id)
#     else:
#         form = AttendanceForm()  # batch is already set in view
#
#     return render(request, "academy/attendance_form.html", {"form": form, "batch": batch})
#
# # ----------------- Feedback -----------------
# @login_required
# @user_passes_test(is_bdm)
# def feedback_list(request, batch_id):
#     batch = get_object_or_404(Batch, id=batch_id)
#     feedbacks = batch.feedbacks.all()
#     return render(request, "academy/feedback_list.html", {"feedbacks": feedbacks, "batch": batch})
#
# @login_required
# @user_passes_test(is_bdm)
# def add_feedback(request, batch_id):
#     batch = get_object_or_404(Batch, id=batch_id)
#
#     if request.method == "POST":
#         form = FeedbackForm(request.POST)
#         if form.is_valid():
#             feedback = form.save(commit=False)
#             feedback.batch = batch  # assign batch explicitly
#             feedback.save()
#             return redirect("feedback_list", batch_id=batch.id)
#     else:
#         form = FeedbackForm()
#
#     return render(request, "academy/feedback_form.html", {"form": form, "batch": batch})

# # ----------------- Student Issues -----------------
# @login_required
# @user_passes_test(is_bdm)
# def issues_list(request):
#     issues = StudentIssue.objects.all()
#     return render(request, "academy/issues_list.html", {"issues": issues})
#
# @login_required
# @user_passes_test(is_bdm)
# def add_issue(request):
#     if request.method == "POST":
#         form = StudentIssueForm(request.POST)
#         if form.is_valid():
#             form.save()
#             return redirect("issues_list")
#     else:
#         form = StudentIssueForm()
#     return render(request, "academy/issue_form.html", {"form": form})

#######Trainer ####

@login_required
@user_passes_test(is_trainer)
def trainer_students_list(request):
    trainer_user = Trainer.objects.get(user=request.user)
    students = Student.objects.filter(trainer=trainer_user)
    return render(request, "academy/trainer_students_list.html", {"students": students})

@login_required
def trainer_courses(request):
    try:
        trainer_user = Trainer.objects.get(email=request.user.email)
    except Trainer.DoesNotExist:
        messages.error(request, "Trainer profile not found.")
        return redirect("home")

    # Get batches linked to this trainer
    batches = trainer_user.batches.all()  # using related_name="batches"

    context = {
        "trainer_user": trainer_user,
        "batches": batches,
        "total_batches": batches.count(),
    }
    return render(request, "academy/trainer_courses.html", context)


# ----------------- Reports & Analytics -----------------
# ----------------- BDM -----------------


from django.db.models import Sum, Avg, Count, Case, When, FloatField
from django.utils.timezone import now
from django.contrib.auth.decorators import login_required, user_passes_test
from django.shortcuts import render
from .models import Lead, Student, Payment, Attendance, TrainerFeedback, Telecaller, Trainer, Batch

@login_required
@user_passes_test(is_bdm)  # Only BDM can see full reports
def reports_dashboard(request):
    today = now().date()

    # --- Lead Conversion ---
    total_leads = Lead.objects.count()
    converted_leads = Lead.objects.filter(status="Converted").count()
    conversion_rate = (converted_leads / total_leads * 100) if total_leads > 0 else 0

    # --- Admissions (Students) ---
    total_students = Student.objects.count()
    new_students = Student.objects.filter(date_registered__month=today.month).count()

    # --- Payments ---
    total_collected = Payment.objects.aggregate(Sum("amount_paid"))["amount_paid__sum"] or 0
    total_pending = Payment.objects.aggregate(Sum("balance_amount"))["balance_amount__sum"] or 0
    payment_count = Payment.objects.count()

    # --- Academic Progress & Attendance ---
    avg_attendance = Attendance.objects.aggregate(
        avg=Avg(
            Case(
                When(status="Present", then=1),
                When(status="Absent", then=0),
                default=None,
                output_field=FloatField(),
            )
        )
    )["avg"] or 0
    avg_attendance = round(avg_attendance * 100, 2)

    avg_feedback = TrainerFeedback.objects.aggregate(Avg("rating"))["rating__avg"] or 0

    # --- Telecaller Performance ---
    telecaller_performance = Telecaller.objects.annotate(
        leads_handled=Count("lead", distinct=True),  # 'lead' is reverse FK from Lead.telecaller
        followups_done=Count("lead__followups", distinct=True),  # related follow-ups
    )

    # --- Trainer Performance ---
    trainer_performance = Trainer.objects.annotate(
        total_batches=Count("batches", distinct=True),
        total_students=Count("students", distinct=True),
        avg_feedback=Avg("students__trainer_feedbacks__rating"),
    )

    # --- Batch Performance ---
    batches = Batch.objects.annotate(
        total_students=Count("students", distinct=True),
        avg_feedback=Avg("students__trainer_feedbacks__rating")
    )

    context = {
        "total_leads": total_leads,
        "converted_leads": converted_leads,
        "conversion_rate": round(conversion_rate, 2),

        "total_students": total_students,
        "new_students": new_students,

        "total_collected": total_collected,
        "total_pending": total_pending,
        "payment_count": payment_count,

        "avg_attendance": avg_attendance,
        "avg_feedback": round(avg_feedback, 2),

        "telecaller_performance": telecaller_performance,
        "trainer_performance": trainer_performance,
        "batches": batches,
    }

    return render(request, "academy/reports_dashboard.html", context)
##########################user profile and change password section###########
from django.contrib.auth.decorators import login_required

@login_required
def profile(request):
    user = request.user

    # detect role
    role = None
    if user.groups.filter(name="BDM").exists():
        role = "BDM"
    elif user.groups.filter(name="Trainer").exists():
        role = "Trainer"
    elif user.groups.filter(name="Student").exists():
        role = "Student"
    elif user.groups.filter(name="Counselor").exists():
        role = "Counselor"

    context = {"user": user, "role": role}
    return render(request, "academy/profile.html", context)


# academy/views.py
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth import update_session_auth_hash

@login_required
def change_password(request):
    if request.method == 'POST':
        form = PasswordChangeForm(user=request.user, data=request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)  # keeps the user logged in
            messages.success(request, 'Password changed successfully!')
            return redirect('profile')
    else:
        form = PasswordChangeForm(user=request.user)
    return render(request, 'academy/change_password.html', {'form': form})



# @login_required
# @user_passes_test(is_bdm)
# def bdm_add_payment_page(request):
#     # List all students
#     students = Student.objects.all()
#
#     context = {
#         "students": students
#     }
#     return render(request, "academy/bdm_payments_list.html", context)


################################################################################
##############################Lesson plan / progress###############
@login_required
@user_passes_test(is_trainer)
def lesson_plan_detail(request, batch_id):
    batch = get_object_or_404(Batch, id=batch_id)
    lesson_plan, _ = LessonPlan.objects.get_or_create(batch=batch)
    progress_list = batch.progress_entries.select_related("trainer").all()

    return render(request, "academy/lesson_plan_detail.html", {
        "batch": batch,
        "lesson_plan": lesson_plan,
        "progress_list": progress_list  # <-- matches the template
    })


# ---------------- Lesson Plan Edit ----------------
@login_required
@user_passes_test(is_trainer)
def lesson_plan_edit(request, batch_id):
    batch = get_object_or_404(Batch, id=batch_id)
    lesson_plan, _ = LessonPlan.objects.get_or_create(batch=batch)

    if request.method == "POST":
        form = LessonPlanForm(request.POST, instance=lesson_plan)
        if form.is_valid():
            form.save()
            messages.success(request, "Lesson plan updated successfully.")
            return redirect("lesson_plan_detail", batch_id=batch.id)
    else:
        form = LessonPlanForm(instance=lesson_plan)

    return render(request, "academy/lesson_plan_form.html", {
        "form": form,
        "batch": batch
    })

# ---------------- Add Lesson Progress ----------------
@login_required
@user_passes_test(is_trainer)
def lesson_progress_add(request, batch_id):
    batch = get_object_or_404(Batch, id=batch_id)

    if request.method == "POST":
        form = LessonProgressForm(request.POST)
        if form.is_valid():
            entry = form.save(commit=False)
            entry.batch = batch
            entry.trainer = Trainer.objects.get(user=request.user)
            entry.save()
            messages.success(request, "Progress updated.")
            return redirect("lesson_plan_detail", batch_id=batch.id)
    else:
        form = LessonProgressForm()

    return render(request, "academy/lesson_progress_form.html", {
        "form": form,
        "batch": batch
    })

@login_required
@user_passes_test(is_student)
def student_syllabus_progress(request, batch_id):
    student_user = Student.objects.get(user=request.user)
    batch = get_object_or_404(Batch, id=batch_id)

    lesson_plan = getattr(batch, "lesson_plan", None)
    progress_list = batch.progress_entries.select_related("trainer").all() if lesson_plan else []

    context = {
        "batch": batch,
        "lesson_plan": lesson_plan,
        "progress_list": progress_list,
    }
    return render(request, "academy/student_syllabus.html", context)

@login_required
@user_passes_test(is_trainer)
def course_extension_request(request, batch_id):
    batch = get_object_or_404(Batch, id=batch_id)
    if request.method == "POST":
        form = CourseExtensionRequestForm(request.POST)
        if form.is_valid():
            req = form.save(commit=False)
            req.batch = batch
            req.requested_by = Trainer.objects.get(user=request.user)
            req.save()
            messages.success(request, "Extension request submitted.")
            return redirect("lesson_plan_detail", batch_id=batch.id)
    else:
        form = CourseExtensionRequestForm()
    return render(request, "academy/course_extension_form.html", {"form": form, "batch": batch})
#student section###
@login_required
@user_passes_test(is_student)
def student_lesson_plan(request):
    student_user = Student.objects.get(user=request.user)
    lesson_plan = getattr(student_user.batch, "lesson_plan", None)
    progress_entries = student_user.batch.progress_entries.all()

    # Calculate sessions covered and progress percentage
    sessions_covered = progress_entries.count()
    progress_percent = (
        round((sessions_covered / lesson_plan.total_sessions) * 100, 2)
        if lesson_plan and lesson_plan.total_sessions > 0
        else 0
    )

    context = {
        "lesson_plan": lesson_plan,
        "progress_entries": progress_entries,
        "sessions_covered": sessions_covered,
        "progress_percent": progress_percent,
        "batch": student_user.batch,
    }

    return render(request, "academy/student_lesson_plan.html", context)





################################Exams & marks####################################
@login_required
@user_passes_test(is_trainer)
def exam_create(request, batch_id):
    batch = get_object_or_404(Batch, id=batch_id)
    if request.method == "POST":
        form = ExamForm(request.POST)
        if form.is_valid():
            exam = form.save(commit=False)
            exam.batch = batch
            exam.save()
            messages.success(request, "Exam created.")
            return redirect("exam_detail", exam_id=exam.id)
    else:
        form = ExamForm()
    return render(request, "academy/exam_form.html", {"form": form, "batch": batch})

def academics_percent(student, exam):
    """Return percentage marks for a student for a specific exam."""
    result = ExamResult.objects.filter(student=student, exam=exam).first()
    if not result or result.marks_obtained is None:
        return 0
    total_marks = getattr(result, "total_marks", 100)  # default total marks 100 if not set
    return round((result.marks_obtained / total_marks) * 100, 2)


@login_required
@user_passes_test(is_trainer)
def exam_detail(request, exam_id):
    exam = get_object_or_404(Exam, id=exam_id)
    batch = exam.batch
    students = batch.students.all()

    eligible_students = []
    ineligible_students = []

    for student in students:
        reasons = []

        # --- Attendance ---
        attendance_records = Attendance.objects.filter(student=student, batch=batch)
        total_classes = attendance_records.count()
        attended = attendance_records.filter(status="Present").count()
        attendance_percent = round((attended / total_classes * 100), 2) if total_classes else 0

        if attendance_percent < exam.required_attendance_percent:
            reasons.append("Low attendance")

        # --- Fees ---
        payments = Payment.objects.filter(student=student)
        total_paid = sum(p.amount_paid for p in payments)
        batch_total = batch.fees_amount or 0
        balance = batch_total - total_paid

        if exam.fees_must_be_cleared and balance > 0:
            reasons.append("Pending fees")

        if balance <= 0:
            fees_status = "cleared"
        elif total_paid > 0:
            fees_status = "partial"
        else:
            fees_status = "not_paid"

        fees_info = {
            'paid': total_paid,
            'total': batch_total,
            'balance': balance,
            'status': fees_status
        }

        # --- Academics ---
        previous_exams = Exam.objects.filter(batch=batch).exclude(id=exam.id)

        if previous_exams.exists():
            previous_results = ExamResult.objects.filter(student=student, exam__in=previous_exams)
            total_obtained = sum(r.marks_obtained for r in previous_results)
            total_max = sum(r.exam.max_marks for r in previous_results)
            academics_percent = round((total_obtained / total_max * 100), 2) if total_max else None

        else:
            academics_percent = None  # First exam

        # --- Eligibility check ---
        # ✅ Comment out or skip academics eligibility
        # if academics_percent is not None and academics_percent < exam.min_pass_percent:
        #     reasons.append("Low academic performance")

        # --- Build student info dict ---
        student_info = {
            'student': student,
            'attendance_percent': attendance_percent,
            'fees': fees_info,
            'academics_percent': academics_percent,
            'reasons': reasons
        }

        # --- Add to eligible/ineligible lists ---
        if reasons:
            ineligible_students.append(student_info)
        else:
            eligible_students.append(student_info)

    # --- Exam Results ---
    results = ExamResult.objects.filter(exam=exam).select_related('student')

    return render(request, "academy/exam_detail.html", {
        "exam": exam,
        "eligible_students": eligible_students,
        "ineligible_students": ineligible_students,
        "results": results,
    })


@login_required
@user_passes_test(is_trainer)
@transaction.atomic
def exam_enter_marks(request, exam_id, student_id):
    exam = get_object_or_404(Exam, id=exam_id)
    student = get_object_or_404(Student, id=student_id)

    # Only fetch existing result; do NOT create a new one yet
    try:
        result = ExamResult.objects.get(student=student, exam=exam)
    except ExamResult.DoesNotExist:
        result = None

    if request.method == "POST":
        form = ExamResultForm(request.POST, instance=result)
        if form.is_valid():
            form.instance.student = student
            form.instance.exam = exam
            form.save()  # marks_obtained is now set, so no error
            messages.success(request, f"Marks saved/updated for {student}.")
            return redirect("exam_detail", exam_id=exam.id)
    else:
        form = ExamResultForm(instance=result)

    return render(request, "academy/exam_result_form.html", {
        "form": form,
        "exam": exam,
        "student": student
    })

@login_required
@user_passes_test(is_student)
def student_exam_results(request):
    student = Student.objects.get(user=request.user)
    results = student.exam_results.select_related("exam", "exam__batch").all().order_by("-created_at")
    return render(request, "academy/student_exam_results.html", {"results": results})

@login_required
@user_passes_test(is_trainer)
def exam_list(request):
    # Get batches assigned to the trainer
    trainer_user = request.user.trainer  # assuming you have a Trainer model related to User
    batches = trainer_user.batches.all()  # or whatever related_name you used

    # Get exams for those batches, ordered by exam date descending
    exams = Exam.objects.filter(batch__in=batches).select_related('batch').order_by('date', 'id')

    return render(request, "academy/exam_list.html", {"exams": exams})

####################################Certification#############################



@login_required
@user_passes_test(is_trainer)
def certification_review(request, student_id):
    student = get_object_or_404(Student, id=student_id)
    cert, _ = Certification.objects.get_or_create(student=student)

    # Calculate exam percentage
    results = student.exam_results.all()
    total_marks = sum(r.marks_obtained for r in results)
    total_max = sum(getattr(r.exam, "max_marks", 0) for r in results)
    academics_percent = round((total_marks / total_max) * 100, 2) if total_max else 0.0

    # Attendance
    attendance_percent_value = float(attendance_percent(student))

    # Fees
    total_paid = sum(p.amount_paid for p in student.payments.all())
    batch_fee = student.batch.fees_amount if student.batch else 0
    fees_status = total_paid >= batch_fee

    # Eligibility
    cert.eligible = academics_percent >= 40.0 and attendance_percent_value >= 75.0 and fees_status
    cert.overall_percent = academics_percent

    if request.method == "POST":
        form = CertificationReviewForm(request.POST, instance=cert)
        if form.is_valid():
            cert.approved_by_trainer = True
            cert.trainer_remarks = form.cleaned_data.get("trainer_remarks")
            cert.save()
            messages.success(request, "Certification reviewed by trainer.")
            return redirect("trainer_students_list")
    else:
        form = CertificationReviewForm(instance=cert)

    context = {
        "student": student,
        "cert": cert,
        "form": form,
        "attendance": attendance_percent_value,
        "fees_status": fees_status,
        "total_paid": total_paid,
        "batch_fee": batch_fee,
        "exam_results": results,
    }
    return render(request, "academy/certification_review.html", context)


####certificae view in student##
# views.py
@login_required
def view_certificate(request, cert_id):
    cert = get_object_or_404(Certification, id=cert_id, student__user=request.user)

    if not (cert.approved_by_admin and cert.issued):
        return HttpResponse("Certificate not available yet.", status=403)

    return render(request, "academy/student_certificate_download.html", {"cert": cert})

#######
# # Admin dashboard
# @staff_member_required
# def admin_dashboard(request):
#     certifications = Certification.objects.all().order_by('-eligible', '-issued')
#
#     # Pending approvals (eligible & trainer approved but not admin approved)
#     pending = []
#     for cert in certifications.filter(eligible=True, approved_by_trainer=True, approved_by_admin=False):
#         student = cert.student
#         pending.append({
#             'cert': cert,
#             'attendance': attendance_percent(student),
#         })
#
#     # Approved but not issued
#     approved = []
#     for cert in certifications.filter(approved_by_admin=True, issued=False):
#         student = cert.student
#         approved.append({
#             'cert': cert,
#             'attendance': attendance_percent(student),
#         })
#
#     # Issued certificates
#     issued = []
#     for cert in certifications.filter(issued=True):
#         student = cert.student
#         issued.append({
#             'cert': cert,
#             'attendance': attendance_percent(student),
#         })
#
#     context = {
#         'pending': pending,
#         'approved': approved,
#         'issued': issued,
#     }
#     return render(request, 'academy/admin_dashboard.html', context)
#
#
# # Admin certification review
# @staff_member_required
# def admin_certification_review(request, cert_id):
#     cert = get_object_or_404(Certification, id=cert_id)
#     student = cert.student
#     attendance_value = attendance_percent(student)
#
#     if request.method == "POST":
#         action = request.POST.get('action')
#         remarks = request.POST.get('admin_remarks', '')
#         cert.admin_remarks = remarks
#
#         if action == 'approve':
#             cert.approved_by_admin = True
#             cert.issued = True
#             cert.issued_on = timezone.now().date()
#             messages.success(request, f"Certification approved and issued for {student}.")
#             # TODO: send notification/email to student
#         elif action == 'reject':
#             cert.approved_by_admin = False
#             messages.info(request, f"Certification rejected for {student}.")
#
#         cert.save()
#         return redirect('admin_dashboard')
#
#     return render(request, 'academy/admin_certification_review.html', {
#         'cert': cert,
#         'attendance': attendance_value,
#     })
# @login_required
# @staff_member_required
# def certification_admin_approval(request, student_id):
#     student = get_object_or_404(Student, id=student_id)
#     cert = get_object_or_404(Certification, student=student)
#
#     if not cert.eligible or not cert.approved_by_trainer:
#         messages.error(request, "Student not eligible or not approved by trainer.")
#         return redirect("admin_dashboard")
#
#     if request.method == "POST":
#         form = CertificationAdminApprovalForm(request.POST, instance=cert)
#         if form.is_valid():
#             cert.approved_by_admin = True
#             cert.admin_remarks = form.cleaned_data.get("admin_remarks")
#             cert.save()
#             messages.success(request, f"{student.first_name} approved by admin.")
#             # Optional: send notification to student here
#             return redirect("admin_dashboard")
#     else:
#         form = CertificationAdminApprovalForm(instance=cert)
#
#     return render(request, "academy/certification_admin_approval.html", {"student": student, "cert": cert, "form": form})
#
#
#
# @staff_member_required
# def admin_certification_list(request):
#     # Only show certifications that are eligible and trainer-approved but not yet admin-approved
#     certifications = Certification.objects.filter(
#         eligible=True,
#         approved_by_trainer=True,
#         approved_by_admin=False
#     )
#     return render(request, 'academy/admin_certification_list.html', {'certifications': certifications})

# Step 6: Student Notification & Download
@login_required
def certification_view(request):
    student = get_object_or_404(Student, user=request.user)
    cert = get_object_or_404(Certification, student=student)

    if cert.issued:
        message = f"Congratulations! Your certificate is issued on {cert.issued_on}."
    elif cert.eligible and cert.approved_by_trainer and cert.approved_by_admin:
        message = "Certificate ready for issuance!"
    else:
        message = "Certificate pending approval."

    # Include admin remarks
    admin_message = cert.admin_remarks if cert.admin_remarks else ""

    return render(
        request,
        "academy/certification_student.html",
        {"cert": cert, "message": message, "admin_message": admin_message},
    )


@login_required
def download_certificate(request, cert_id):
    cert = get_object_or_404(Certification, id=cert_id, student=request.user.student)

    # Example: return a simple PDF/placeholder response
    response = HttpResponse(content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="certificate_{cert.student.user.username}.pdf"'

    # TODO: generate real PDF here using reportlab/weasyprint/etc.
    response.write(b"%PDF-1.4\n%...dummy pdf content...")
    return response
###########################################
# @login_required
# @user_passes_test(is_bdm)
# def certification_issue(request, student_id):
#     student = get_object_or_404(Student, id=student_id)
#     cert, _ = Certification.objects.get_or_create(student=student)
#
#     if not (cert.eligible and cert.approved_by_trainer and cert.details_confirmed):
#         messages.error(request, "Cannot issue: criteria not met.")
#         return redirect("bdm_dashboard")
#
#     # Issue certificate
#     cert.issued = True
#     cert.issued_on = timezone.now().date()
#     cert.save()
#
#     messages.success(request, "Certificate issued.")
#     return redirect("bdm_dashboard")


@login_required
@user_passes_test(is_student)
def certification_confirm_details(request):
    student = Student.objects.get(user=request.user)
    cert, _ = Certification.objects.get_or_create(student=student)

    if request.method == "POST":
        form = CertificationStudentConfirmForm(request.POST, instance=cert)
        if form.is_valid():
            form.save()
            messages.success(request, "Details confirmed for certification.")
            return redirect("student_dashboard")
    else:
        form = CertificationStudentConfirmForm(instance=cert)

    return render(
        request,
        "academy/certification_confirm.html",
        {"form": form, "cert": cert},
    )

@login_required
@user_passes_test(lambda u: hasattr(u, "trainer"))
def certification_review_list(request):
    trainer = request.user.trainer
    batches = Batch.objects.filter(trainer=trainer)

    # Base queryset (certifications of students in trainer's batches)
    certs = Certification.objects.filter(
        student__batch__in=batches
    ).select_related('student', 'student__batch')

    # Pending trainer approval
    pending_reviews = certs.filter(approved_by_trainer=False)

    # Approved by trainer but not yet issued
    reviewed = certs.filter(approved_by_trainer=True, issued=False)

    # Issued by admin (final certificates)
    issued = certs.filter(issued=True)

    return render(request, "academy/certification_review_list.html", {
        "pending_reviews": pending_reviews,
        "reviewed": reviewed,
        "issued": issued,
    })


################################Placement:###############################

#####bdm view##################
@login_required
@user_passes_test(is_bdm)
def bdm_placement_page(request):
    bdm_user = BDM.objects.get(user=request.user)
    students = Student.objects.filter(bdm=bdm_user)
    placement_activities = PlacementActivity.objects.filter(student__in=students).order_by("-drive_date")

    context = {
        "bdm_user": bdm_user,
        "students": students,
        "placement_activities": placement_activities,
    }
    return render(request, "academy/bdm_placement.html", context)

# Student updates placement interest
@login_required
@user_passes_test(lambda u: hasattr(u, 'student'))
def placement_interest_update(request):
    student = request.user.student

    # Get the student's certification safely
    cert = getattr(student, "certification", None)

    # Block access if certification does not exist or is not approved by admin
    if not cert or not cert.approved_by_admin:
        messages.warning(request, "You cannot update placement interest until your certificate is approved by admin.")
        return redirect("student_dashboard")

    # Get or create the PlacementInterest object
    pi, _ = PlacementInterest.objects.get_or_create(student=student)

    if request.method == "POST":
        form = PlacementInterestForm(request.POST, instance=pi)
        if form.is_valid():
            form.save()
            messages.success(request, "Placement interest updated.")
            return redirect("student_dashboard")
    else:
        form = PlacementInterestForm(instance=pi)

    return render(request, "academy/placement_interest_form.html", {"form": form})

@login_required
@user_passes_test(lambda u: hasattr(u, 'trainer') or hasattr(u, 'bdm'))
def placement_activity_add(request, student_id):
    student = get_object_or_404(Student, id=student_id)
    if request.method == "POST":
        form = PlacementActivityForm(request.POST)
        if form.is_valid():
            pa = form.save(commit=False)
            pa.student = student
            pa.save()
            messages.success(request, "Placement activity added.")
            return redirect("placement_activity_list", student_id=student.id)
    else:
        form = PlacementActivityForm()
    return render(request, "academy/placement_activity_form.html", {"form": form, "student": student})

@login_required
def placement_activity_list(request, student_id=None):
    if hasattr(request.user, "student"):
        student = Student.objects.get(user=request.user)
    else:
        student = get_object_or_404(Student, id=student_id)
    activities = student.placement_activities.all().order_by("-drive_date")
    return render(request, "academy/placement_activity_list.html", {"student": student, "activities": activities})


#######################Student Leave Apply:####################################
@login_required
@user_passes_test(is_student)
def leave_apply(request):
    student = Student.objects.get(user=request.user)
    if not student.batch:
        messages.error(request, "You are not assigned to a batch.")
        return redirect("student_dashboard")

    if request.method == "POST":
        form = LeaveRequestForm(request.POST)
        if form.is_valid():
            lr = form.save(commit=False)
            lr.student = student
            lr.batch = student.batch
            lr.save()
            messages.success(request, "Leave request submitted.")
            return redirect("student_dashboard")
    else:
        form = LeaveRequestForm()
    return render(request, "academy/leave_form.html", {"form": form})

@login_required
@user_passes_test(is_trainer)
def leave_review(request, leave_id, decision):
    lr = get_object_or_404(LeaveRequest, id=leave_id)
    trainer = Trainer.objects.get(user=request.user)
    if decision not in ["Approved", "Rejected"]:
        messages.error(request, "Invalid decision.")
        return redirect("trainer_dashboard")
    lr.status = decision
    lr.reviewed_by = trainer
    lr.save()
    messages.success(request, f"Leave {decision.lower()}.")
    return redirect("trainer_dashboard")


# @login_required
# @user_passes_test(lambda u: hasattr(u, "trainer"))
# def certification_review_list(request):
#     trainer = request.user.trainer
#     batches = Batch.objects.filter(trainer=trainer)
#
#     # Base queryset (certifications of students in trainer's batches)
#     certs = Certification.objects.filter(
#         student__batch__in=batches
#     ).select_related('student', 'student__batch')
#
#     # Pending trainer approval
#     pending_reviews = certs.filter(approved_by_trainer=False)
#
#     # Approved by trainer but not yet issued
#     reviewed = certs.filter(approved_by_trainer=True, issued=False)
#
#     # Issued by admin (final certificates)
#     issued = certs.filter(issued=True)
#
#     return render(request, "academy/certification_review_list.html", {
#         "pending_reviews": pending_reviews,
#         "reviewed": reviewed,
#         "issued": issued,
#     })
@login_required
@user_passes_test(is_student)
def student_leave_list(request):
    try:
        student_user = Student.objects.get(user=request.user)
    except Student.DoesNotExist:
        messages.error(request, "Student profile not found.")
        return redirect("home")

    leaves = LeaveRequest.objects.filter(student=student_user).select_related("reviewed_by").order_by("-created_at")

    return render(request, "academy/student_leave_list.html", {
        "student_user": student_user,
        "leaves": leaves,
    })



def leave_review_list(request):
    leaves = LeaveRequest.objects.filter(status="Pending")
    return render(request, "academy/leave_review_list.html", {"leaves": leaves})

###trainer leave approve ###
@login_required
@user_passes_test(lambda u: hasattr(u, "trainer"))
def trainer_pending_leaves(request):
    trainer_user = Trainer.objects.get(user=request.user)
    batches = Batch.objects.filter(trainer=trainer_user)

    # Get selected batch ID from query params
    batch_id = request.GET.get('batch')
    if batch_id:
        pending_leaves = LeaveRequest.objects.filter(batch_id=batch_id, status="Pending")
    else:
        pending_leaves = LeaveRequest.objects.filter(batch__in=batches, status="Pending")

    context = {
        "trainer_user": trainer_user,
        "batches": batches,
        "pending_leaves": pending_leaves,
        "selected_batch": int(batch_id) if batch_id else None,
    }
    return render(request, "academy/trainer_pending_leaves.html", context)


###past leaves aprroved by trainer####
@login_required
@user_passes_test(lambda u: hasattr(u, "trainer"))
def trainer_past_leaves(request):
    trainer_user = Trainer.objects.get(user=request.user)
    batches = Batch.objects.filter(trainer=trainer_user)

    # Filter by batch if query parameter exists
    selected_batch_id = request.GET.get("batch")
    if selected_batch_id:
        batches = batches.filter(id=selected_batch_id)

    # Approved or rejected leaves
    past_leaves = LeaveRequest.objects.filter(batch__in=batches).exclude(status="Pending").order_by("-created_at")

    context = {
        "trainer_user": trainer_user,
        "batches": batches,
        "past_leaves": past_leaves,
        "selected_batch": int(selected_batch_id) if selected_batch_id else None,
    }
    return render(request, "academy/trainer_past_leaves.html", context)

#####################Trainer attendence##########################
@login_required
@user_passes_test(is_trainer)
def trainer_batches_list(request):
    trainer_user = Trainer.objects.get(user=request.user)
    batches = Batch.objects.filter(trainer=trainer_user)
    return render(request, "academy/trainer_batches_list.html", {"batches": batches})

@login_required
@user_passes_test(is_trainer)
def trainer_attendance_list(request, batch_id):
    batch = get_object_or_404(Batch, id=batch_id)
    attendance = batch.attendance.all()
    return render(request, "academy/trainer_attendance_list.html", {"attendance": attendance, "batch": batch})

from django.utils import timezone

from django.utils import timezone


@login_required
@user_passes_test(is_trainer)
def trainer_add_attendance(request, batch_id):
    batch = get_object_or_404(Batch, id=batch_id)
    students = Student.objects.filter(batch=batch)

    if request.method == "POST":
        date = request.POST.get("date")
        if not date:
            messages.error(request, "Please select a date.")
            return redirect("trainer_add_attendance", batch_id=batch.id)

        for student in students:
            status = request.POST.get(f"status_{student.id}")
            if status:
                # Delete duplicates first
                Attendance.objects.filter(student=student, batch=batch, date=date).delete()
                # Create a new clean record
                Attendance.objects.create(student=student, batch=batch, date=date, status=status)

        messages.success(request, "Attendance saved successfully!")
        return redirect("trainer_attendance_list", batch_id=batch.id)

    return render(
        request,
        "academy/trainer_attendance_form.html",
        {"batch": batch, "students": students},
    )


@login_required
@user_passes_test(is_student)
def student_attendance(request):
    student = get_object_or_404(Student, user=request.user)

    # Get all attendance records of the student
    attendance = Attendance.objects.filter(student=student).order_by("-date")

    # Calculate percentage
    total = attendance.count()
    present = attendance.filter(status="Present").count()
    percentage = round((present / total) * 100, 2) if total > 0 else 0

    return render(
        request,
        "academy/student_attendance.html",
        {
            "student": student,
            "attendance": attendance,
            "percentage": percentage,
        },
    )


# @login_required
# @user_passes_test(is_student)
# def student_leave_list(request):
#     try:
#         student_user = Student.objects.get(user=request.user)
#     except Student.DoesNotExist:
#         messages.error(request, "Student profile not found.")
#         return redirect("home")
#
#     leaves = LeaveRequest.objects.filter(student=student_user).select_related("reviewed_by").order_by("-created_at")
#
#     return render(request, "academy/student_leave_list.html", {
#         "student_user": student_user,
#         "leaves": leaves,
#     })
##student onboarding ############
###bdm side view####
def onboarding_dashboard(request):
    # ------------------ New Onboarding Counts ------------------
    unverified_documents_count = StudentDocument.objects.filter(is_verified=False).count()
    unsigned_enrollment_count = EnrollmentLetter.objects.filter(is_signed=False).count()
    unissued_idcards_count = StudentIDCard.objects.filter(issued_at__isnull=True).count()
    # -----------------------------------------------------------

    context = {
        'unverified_documents_count': unverified_documents_count,
        'unsigned_enrollment_count': unsigned_enrollment_count,
        'unissued_idcards_count': unissued_idcards_count,
    }
    return render(request, 'academy/onboarding_dashboard.html', context)
#1. Document Submission
@login_required
def upload_document(request):
    if request.method == "POST":
        form = DocumentForm(request.POST, request.FILES)
        if form.is_valid():
            doc = form.save(commit=False)
            doc.student = request.user
            doc.save()
            messages.success(request, "Document uploaded successfully.")
    else:
        form = DocumentForm()
    return render(request, "academy/student_upload_document.html", {"form": form})




#3: Enrollment Letter
@login_required
def enrollment_status(request):
    student = Student.objects.get(user=request.user)
    letter, created = EnrollmentLetter.objects.get_or_create(student=student)
    return render(request, "academy/enrollment_status.html", {"letter": letter})


@login_required
def confirm_enrollment(request):
    user = request.user  # this is a User instance
    letter, created = EnrollmentLetter.objects.get_or_create(student=user)

    if not letter.is_signed:
        letter.is_signed = True
        letter.signed_at = timezone.now()
        letter.save()
        messages.success(request, "✅ Enrollment confirmed successfully!")
    else:
        messages.info(request, "You have already confirmed your enrollment.")

    return redirect("student_dashboard")  # redirect to your dashboard

#ID card
@login_required
def issue_id_card(request):
    student = request.user
    id_card, created = StudentIDCard.objects.get_or_create(student=student)
    if not id_card.is_issued:
        id_card.is_issued = True
        id_card.issued_at = timezone.now()
        id_card.save()
        messages.success(request, "Your ID card has been issued successfully.")
    else:
        messages.info(request, "Your ID card is already issued.")
    return redirect("student_dashboard")

#bdm side
# Document list
from collections import defaultdict

@login_required
@user_passes_test(is_bdm)
def document_list(request):
    documents = StudentDocument.objects.select_related('student').order_by('student__username', '-uploaded_at')

    # Group documents by student, avoid duplicates by document_type
    students_docs = defaultdict(dict)  # student -> {doc_type: doc}

    for doc in documents:
        # Only keep the latest upload for each document type
        if doc.document_type not in students_docs[doc.student]:
            students_docs[doc.student][doc.document_type] = doc

    # Prepare data for template
    students_documents = []
    for student, docs_dict in students_docs.items():
        docs_list = list(docs_dict.values())
        all_verified = all(d.is_verified for d in docs_list)
        students_documents.append({
            'student': student,
            'documents': docs_list,
            'all_verified': all_verified
        })

    return render(request, "academy/document_list.html", {"students_documents": students_documents})
# Verify document
@login_required
@user_passes_test(is_bdm)
def verify_document(request, doc_id):
    # Only allow documents belonging to student users
    student_users = User.objects.filter(groups__name="Student")
    doc = get_object_or_404(StudentDocument, id=doc_id, student__in=student_users)

    doc.is_verified = True
    doc.save()

    messages.success(request, f"{doc.document_type} for {doc.student.username} verified.")
    return redirect("document_list")

#@login_required
@user_passes_test(is_bdm)
def enrollment_list(request):
    # Only users in the Student group
    student_users = User.objects.filter(groups__name="Student")

    # Only enrollment letters linked to those student users
    letters = EnrollmentLetter.objects.filter(student__in=student_users).order_by('-student__date_joined')

    return render(request, 'academy/enrollment_list.html', {'letters': letters})
# ID cards
@login_required
@user_passes_test(is_bdm)
def id_card_list(request):
    # Only users in the Student group
    student_users = User.objects.filter(groups__name="Student")

    # Only ID cards linked to student users
    idcards = StudentIDCard.objects.filter(
        student__in=student_users
    ).select_related('student', 'issued_by').order_by('-student__date_joined')

    # Optional: count unissued cards for dashboard badge
    unissued_idcards_count = idcards.filter(is_issued=False).count()

    return render(request, 'academy/id_card_list.html', {
        'idcards': idcards,
        'unissued_idcards_count': unissued_idcards_count
    })
### ----------------- Download / Print ID Card -----------------
@login_required
@user_passes_test(lambda u: hasattr(u, 'student'))  # check if logged-in user is a student
def view_id_card(request):
    user = request.user  # User instance

    try:
        id_card = StudentIDCard.objects.get(student=user)
        id_card_status = "✅ Issued" if id_card.is_issued else "❌ Not Issued"
    except StudentIDCard.DoesNotExist:
        id_card = None
        id_card_status = "❌ Not Issued"

    context = {
        "user": user,
        "id_card": id_card,
        "id_card_status": id_card_status,
    }

    return render(request, "academy/id_card.html", context)

########################BOOK AND LMS######################################
@login_required
@user_passes_test(is_student)
def lms_content_access(request, content_id):
    student = request.user.student
    content = get_object_or_404(LMSContent, id=content_id)

    # Record access if not already done
    LMSAccess.objects.get_or_create(student=student, content=content)

    # Redirect to file
    return redirect(content.file.url)
# ---------------- LMS Content Management ----------------
@login_required
@user_passes_test(is_bdm)
def lms_content_list(request):
    lms_contents = LMSContent.objects.all().order_by("-uploaded_at")
    return render(request, "academy/lms_content_list.html", {"lms_contents": lms_contents})


@login_required
@user_passes_test(is_bdm)
def lms_content_add(request):
    if request.method == "POST":
        form = LMSContentForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, "LMS content added successfully.")
            return redirect("lms_content_list")
    else:
        form = LMSContentForm()
    return render(request, "academy/lms_content_form.html", {"form": form})


@login_required
@user_passes_test(is_bdm)
def lms_content_edit(request, pk):
    content = get_object_or_404(LMSContent, pk=pk)
    if request.method == "POST":
        form = LMSContentForm(request.POST, request.FILES, instance=content)
        if form.is_valid():
            form.save()
            messages.success(request, "LMS content updated successfully.")
            return redirect("lms_content_list")
    else:
        form = LMSContentForm(instance=content)
    return render(request, "academy/lms_content_form.html", {"form": form, "content": content})


@login_required
@user_passes_test(is_bdm)
def lms_content_delete(request, pk):
    content = get_object_or_404(LMSContent, pk=pk)
    content.delete()
    messages.success(request, "LMS content deleted successfully.")
    return redirect("lms_content_list")



# ---------------- Books Issued Management ----------------
@login_required
@user_passes_test(is_bdm)
def books_issued_list(request):
    books = BooksIssued.objects.all().order_by("-issue_date")
    return render(request, "academy/books_issued_list.html", {"books": books})


@login_required
@user_passes_test(is_bdm)
def books_issued_add(request):
    if request.method == "POST":
        form = BooksIssuedForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Book issued successfully.")
            return redirect("books_issued_list")
    else:
        form = BooksIssuedForm()
    return render(request, "academy/books_issued_form.html", {"form": form})


@login_required
@user_passes_test(is_bdm)
def books_issued_edit(request, pk):
    book = get_object_or_404(BooksIssued, pk=pk)
    if request.method == "POST":
        form = BooksIssuedForm(request.POST, instance=book)
        if form.is_valid():
            form.save()
            messages.success(request, "Book updated successfully.")
            return redirect("books_issued_list")
    else:
        form = BooksIssuedForm(instance=book)
    return render(request, "academy/books_issued_form.html", {"form": form, "book": book})


@login_required
@user_passes_test(is_bdm)
def books_issued_delete(request, pk):
    book = get_object_or_404(BooksIssued, pk=pk)
    book.delete()
    messages.success(request, "Book deleted successfully.")
    return redirect("books_issued_list")

def issue_book(request):
    students = Student.objects.all()
    if request.method == "POST":
        student_id = request.POST.get("student")
        title = request.POST.get("title")
        student = Student.objects.get(id=student_id)
        BooksIssued.objects.create(
            student=student,
            title=title,
            issue_date=now().date()
        )
        return redirect("bdm_dashboard")  # back to BDM dashboard
    return render(request, "academy/issue_book.html", {"students": students})



# ####################student enquiry section in home page(outside lead)##########
# def student_enquiry(request):
#     if request.method == "POST":
#         name = request.POST.get("name")
#         email = request.POST.get("email")
#         phone = request.POST.get("phone")
#         course = request.POST.get("course")
#         message = request.POST.get("message")
#
#         # Get a default BDM (first one for now)
#         bdm = BDM.objects.first()
#
#         if not bdm:
#             messages.error(request, "❌ No BDM available. Please contact admin.", extra_tags="enquiry")
#             return redirect("home")
#
#         Lead.objects.create(
#             bdm=bdm,
#             name=name,
#             email=email,
#             phone=phone,
#             source="Website",
#             campaign=course if course else "General",
#             status="New"
#         )
#
#         messages.success(request, "✅ Your enquiry has been submitted successfully!", extra_tags="enquiry")
#         return redirect("home")
#
#     return redirect("home")
#####################Stafff(BDM Trainer) lEAve request to admin###################

@login_required
def staff_leave_request(request):
    if request.method == "POST":
        form = StaffLeaveRequestForm(request.POST)
        if form.is_valid():
            leave_request = form.save(commit=False)
            leave_request.user = request.user  # assign current staff user
            leave_request.save()
            messages.success(request, "Leave request submitted successfully!")
            return redirect("staff_leave_request")
    else:
        form = StaffLeaveRequestForm()

    # Show past leave requests for this user
    requests = request.user.staffleaverequest_set.all().order_by("-from_date")

    return render(request, "academy/staff_leave_request.html", {
        "form": form,
        "requests": requests,  # changed from past_requests → requests
    })

################################Payment invoice###################################


from django.db.models import Sum

def payment_invoice_view(request, payment_id):
    payment = get_object_or_404(Payment.objects.select_related("student__batch"), id=payment_id)
    student = payment.student
    batch = student.batch
    batch_fee = batch.fees_amount if batch else 0

    # Sum of all previous payments with lower ID (ensures order even on same date)
    previous_paid = Payment.objects.filter(
        student=student,
        id__lt=payment.id  # all payments inserted before this payment
    ).aggregate(Sum('amount_paid'))['amount_paid__sum'] or 0

    balance_before = batch_fee - previous_paid
    balance_after = balance_before - payment.amount_paid
    total_paid_till_now = previous_paid + payment.amount_paid

    context = {
        "academy_name": "ACADEMY NAME",
        "payment": payment,
        "student": student,
        "batch": batch,
        "balance_before": balance_before,
        "balance_after": balance_after,
        "total_paid_till_now": total_paid_till_now,
    }
    return render(request, "academy/payment_invoice.html", context)

################################student feedback trainer#############################
@login_required
def submit_feedback(request):
    student = request.user.student
    if request.method == "POST":
        form = TrainerFeedbackForm(request.POST)
        if form.is_valid():
            feedback = form.save(commit=False)
            feedback.student = student
            feedback.save()
            return redirect('student_dashboard')
    else:
        form = TrainerFeedbackForm()
    return render(request, 'academy/Trainer-feedback_form.html', {'form': form})



@login_required
def trainer_feedback(request):
    trainer = request.user.trainer  # Get the logged-in trainer
    # Get feedbacks for this trainer, newest first
    feedbacks = TrainerFeedback.objects.filter(trainer=trainer).order_by('-created_at')

    # Prepare data with batch name
    feedback_data = []
    for fb in feedbacks:
        batch_name = fb.student.batch.name if fb.student.batch else "Not Assigned"
        feedback_data.append({
            'student': fb.student,
            'batches': batch_name,
            'rating': fb.rating,
            'comment': fb.comment,
            'created_at': fb.created_at,
        })

    # Calculate average rating
    avg_rating = feedbacks.aggregate(Avg('rating'))['rating__avg'] or 0

    context = {
        'feedback_data': feedback_data,
        'avg_rating': avg_rating,
    }

    return render(request, 'academy/trainer_feedback.html', context)


############################student issues#######################################
# -------------------
# Trainer Side Views
# -------------------
def issue_list(request):
    issues = StudentIssue.objects.all().order_by('-created_at')
    return render(request, 'academy/issues_list.html', {'issues': issues})

def issue_create(request):
    if request.method == 'POST':
        form = TrainerIssueForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Student issue logged successfully.")
            return redirect('issues_list')
    else:
        form = TrainerIssueForm()
    return render(request, 'academy/issue_form.html', {'form': form, 'title': 'Log Student Issue'})

from .forms import TrainerIssueForm  # make sure to import this


def issue_update(request, pk):
    issue = get_object_or_404(StudentIssue, pk=pk)

    if request.method == 'POST':
        form = TrainerIssueForm(request.POST, instance=issue)  # ✅ use TrainerIssueForm
        if form.is_valid():
            updated_issue = form.save(commit=False)
            # Automatically set resolved_at when status is changed to 'resolved'
            if updated_issue.status == 'resolved' and not updated_issue.resolved_at:
                updated_issue.resolved_at = timezone.now()
            updated_issue.save()
            messages.success(request, "Student issue updated successfully.")
            return redirect('issues_list')  # ✅ make sure your URL name matches urls.py
    else:
        form = TrainerIssueForm(instance=issue)

    return render(request, 'academy/issue_form.html', {'form': form, 'title': 'Update Student Issue'})
# -------------------
# Student Side Views
# -------------------
@login_required
def student_issue_list(request):
    issues = StudentIssue.objects.filter(student=request.user).order_by('-created_at')
    return render(request, 'academy/student_issue_list.html', {'issues': issues})


@login_required
def student_issue_create(request):
    if request.method == 'POST':
        form = StudentIssueForm(request.POST)
        if form.is_valid():
            issue = form.save(commit=False)
            issue.student = request.user  # ⚠ assign User instance
            issue.status = 'pending'
            issue.save()
            messages.success(request, "Your issue has been submitted successfully.")
            return redirect('student_issue_list')
    else:
        form = StudentIssueForm()
    return render(request, 'academy/student_issue_form.html', {'form': form, 'title': 'Submit Issue'})


##############substitute teaching##################################################
from .models import SubstituteRequest
from .forms import SubstituteRequestForm, SubstituteCompletionForm

@login_required
def create_substitute_request(request):
    """Trainer creates a substitute request"""
    if request.method == "POST":
        form = SubstituteRequestForm(request.POST)
        if form.is_valid():
            subreq = form.save(commit=False)
            subreq.created_by = request.user
            subreq.save()
            messages.success(request, "Substitute request submitted.")
            return redirect("my_substitute_requests")
    else:
        form = SubstituteRequestForm()
    return render(request, "academy/sub_request_form.html", {"form": form})

@login_required
def my_substitute_requests(request):
    """Trainer views their own requests"""
    subreqs = SubstituteRequest.objects.filter(created_by=request.user)
    return render(request, "academy/my_sub_requests.html", {"subreqs": subreqs})

@login_required
def complete_substitute_request(request, pk):
    """Trainer marks substitute teaching completed"""
    subreq = get_object_or_404(SubstituteRequest, pk=pk, created_by=request.user)
    if request.method == "POST":
        form = SubstituteCompletionForm(request.POST, instance=subreq)
        if form.is_valid():
            subreq = form.save(commit=False)
            subreq.is_completed = True
            subreq.save()
            messages.success(request, "Substitute teaching marked completed.")
            return redirect("my_substitute_requests")
    else:
        form = SubstituteCompletionForm(instance=subreq)
    return render(request, "academy/complete_sub_request.html", {"form": form, "subreq": subreq})


####forgot password###
def reset_password(request):
    """
    SUPER BASIC reset: user enters username/email and a new password.
    For demo purposes only. No email verification.
    """
    if request.method != 'POST':
        return redirect('home')

    username = (request.POST.get('username') or '').strip()
    new_password = (request.POST.get('new_password') or '').strip()

    if not username or not new_password:
        messages.error(request, 'Username and new password are required.', extra_tags='reset')
        return redirect('home')

    # Try to get user by username or email
    user = User.objects.filter(username=username).first()
    if not user and '@' in username:
        user = User.objects.filter(email__iexact=username).first()

    if not user:
        messages.error(request, 'User not found.', extra_tags='reset')
        return redirect('home')

    # Update password
    user.set_password(new_password)
    user.save()

    messages.success(request, '✅ Password updated. Please log in with the new password.', extra_tags='reset')
    return redirect('home')

##################Courses################
def web_development(request):
    return render(request, 'courses/web_development.html')

def data_science(request):
    return render(request, 'courses/data_science.html')

def digital_marketing(request):
    return render(request, 'courses/digital_marketing.html')

def ui_ux_design(request):
    return render(request, 'courses/uiux_design.html')


#################show students’ lesson progress################
##trainer side##########
@login_required
@user_passes_test(is_trainer)
def student_lesson_progress_view(request, batch_id):
    batch = get_object_or_404(Batch, id=batch_id)
    students = Student.objects.filter(batch=batch).select_related("batch")

    # Calculate overall batch progress
    lesson_plan = getattr(batch, "lesson_plan", None)
    total_sessions = lesson_plan.total_sessions if lesson_plan else 0
    if total_sessions == 0:
        overall_progress_percent = 0
    else:
        # Count how many session entries exist
        sessions_covered = batch.progress_entries.count()
        overall_progress_percent = round((sessions_covered / total_sessions) * 100, 2)

    context = {
        "batch": batch,
        "students": students,
        "overall_progress_percent": overall_progress_percent,
    }
    return render(request, "academy/student_lesson_progress.html", context)


###student view####
from django.shortcuts import render, get_object_or_404
from .models import Attendance, LessonProgress, Batch


@login_required
@user_passes_test(is_student)
def my_progress_dashboard(request, batch_id):
    student = request.user.student
    batch = student.batch

    if not batch or batch.id != batch_id:
        messages.error(request, "You are not enrolled in this batch.")
        return redirect("student_dashboard")

    # Attendance
    total_sessions = batch.attendance.values("date").distinct().count()
    attended_sessions = student.attendance.filter(status="Present").count()
    attendance_percent = round((attended_sessions / total_sessions) * 100, 2) if total_sessions else 0

    # Lesson Progress
    lesson_progress_percent = student.lesson_progress_percent

    # Overall Progress (average of attendance & lesson)
    overall_progress = round((attendance_percent + lesson_progress_percent) / 2, 2)

    context = {
        "student": student,
        "batch": batch,
        "attended_sessions": attended_sessions,
        "total_sessions": total_sessions,
        "attendance_percent": attendance_percent,
        "lesson_progress_percent": lesson_progress_percent,
        "overall_progress": overall_progress,  # pass to template
    }
    return render(request, "academy/my_progress_dashboard.html", context)



###online class ###
from .models import OnlineClass

def trainer_online_classes(request):
    try:
        trainer = request.user.trainer
    except AttributeError:
        # user is not a trainer
        return redirect('home')  # change to wherever non-trainers should go

    classes = OnlineClass.objects.filter(trainer=trainer).order_by('date_time')
    return render(request, 'academy/online_classes.html', {'classes': classes})


def create_online_class(request):
    try:
        trainer = request.user.trainer
    except AttributeError:
        return redirect('home')  # non-trainer cannot create class

    if request.method == 'POST':
        form = OnlineClassForm(request.POST)
        if form.is_valid():
            online_class = form.save(commit=False)
            online_class.trainer = trainer  # assign current trainer
            online_class.save()
            return redirect('trainer_online_classes')
    else:
        form = OnlineClassForm()
    return render(request, 'academy/create_online_class.html', {'form': form})

####student side###
def student_online_classes(request):
    try:
        student = request.user.student
    except AttributeError:
        return redirect('student_dashboard')  # user is not a student

    if student.batch:
        classes = OnlineClass.objects.filter(batch=student.batch).order_by('date_time')
    else:
        classes = []  # no batch assigned

    return render(request, 'academy/student_online_classes.html', {'classes': classes})

###student dashboard views#########
##student profile#######
@login_required
@user_passes_test(is_student)
def student_profile_view(request):
    try:
        student_user = Student.objects.get(user=request.user)
    except Student.DoesNotExist:
        messages.error(request, "Student profile not found.")
        return redirect("home")

    context = {
        "student_user": student_user,
    }
    return render(request, "academy/student_profile_view.html", context)

#####student lesson progess#########
@login_required
@user_passes_test(lambda u: hasattr(u, 'student'))
def student_learning_progress(request):
    """
    View for showing Lesson Plan, Recent Progress, LMS content, and Books Issued
    in a dedicated page.
    """
    # Get the student object
    student_user = get_object_or_404(Student, user=request.user)

    # ---------------- Lesson Plan ----------------
    lesson_plan = getattr(student_user.batch, "lesson_plan", None) if student_user.batch else None
    progress_entries = student_user.batch.progress_entries.select_related("trainer").all()[
                       :5] if student_user.batch else []

    # ---------------- LMS Contents ----------------
    lms_contents = LMSContent.objects.filter(batch=student_user.batch).order_by(
        "-uploaded_at") if student_user.batch else []
    accessed_content_ids = LMSAccess.objects.filter(student=student_user).values_list("content_id", flat=True)

    # ---------------- Books Issued ----------------
    books = BooksIssued.objects.filter(student=student_user).order_by("-issue_date")

    # ---------------- Context ----------------
    context = {
        "student_user": student_user,
        "lesson_plan": lesson_plan,
        "progress_entries": progress_entries,
        "lms_contents": lms_contents,
        "accessed_content_ids": accessed_content_ids,
        "books": books,
    }

    return render(request, "academy/learning-progress.html", context)
##lms and book
# views.py
@login_required
@user_passes_test(lambda u: hasattr(u, 'student'))
def student_lms(request):
    """View for LMS content page"""
    student_user = get_object_or_404(Student, user=request.user)
    lms_contents = LMSContent.objects.filter(batch=student_user.batch).order_by("-uploaded_at")
    accessed_content_ids = LMSAccess.objects.filter(student=student_user).values_list("content_id", flat=True)

    context = {
        "student_user": student_user,
        "lms_contents": lms_contents,
        "accessed_content_ids": accessed_content_ids,
    }
    return render(request, "academy/student_lms.html", context)


@login_required
@user_passes_test(lambda u: hasattr(u, 'student'))
def student_books(request):
    """View for Books issued to the student"""
    student_user = get_object_or_404(Student, user=request.user)
    books = BooksIssued.objects.filter(student=student_user).order_by("-issue_date")

    context = {
        "student_user": student_user,
        "books": books,
    }
    return render(request, "academy/student_books.html", context)

###certification view ####
@login_required
@user_passes_test(is_student)
def student_certification_status(request):
    """Separate page to show full certification details for the student."""
    student_user = get_object_or_404(Student, user=request.user)

    # Fetch certification record
    cert = Certification.objects.filter(student=student_user).first()

    # Calculate if fees are cleared
    payments = Payment.objects.filter(student=student_user)
    total_paid = sum(p.amount_paid for p in payments)
    batch_fee = student_user.batch.fees_amount if student_user.batch else 0
    fees_cleared = total_paid >= batch_fee

    # Message for the student
    cert_message = None
    if cert and cert.approved_by_admin:
        if fees_cleared:
            cert_message = "🎉 Congratulations! You have passed all exams. You can download your certificate."
        else:
            cert_message = "✅ Your certificate is approved. Please clear pending fees to download."

    context = {
        "student_user": student_user,
        "cert": cert,
        "fees_cleared": fees_cleared,
        "cert_message": cert_message,
    }
    return render(request, "academy/student_certification_view.html", context)

####onboarding view###########
@login_required
@user_passes_test(is_student)
def student_onboarding_status(request):
    try:
        student_user = Student.objects.get(user=request.user)
    except Student.DoesNotExist:
        messages.error(request, "Student profile not found.")
        return redirect("home")

    # ---------------- Documents ----------------
    documents = StudentDocument.objects.filter(student=request.user)
    required_docs = ["PHOTO", "AADHAAR", "CERTIFICATE", "RESIDENCE"]

    document_status = []
    for doc_type in required_docs:
        docs_of_type = documents.filter(document_type=doc_type)
        if docs_of_type.exists():
            verified = docs_of_type.filter(is_verified=True).exists()
            document_status.append({
                "type": doc_type,
                "verified": verified,
                "uploaded": True,
            })
        else:
            document_status.append({
                "type": doc_type,
                "verified": False,
                "uploaded": False,
            })

    # ---------------- Enrollment Letter ----------------
    letter = EnrollmentLetter.objects.filter(student=request.user).first()
    enrollment_signed = letter.is_signed if letter else False

    # ---------------- ID Card ----------------
    id_card = StudentIDCard.objects.filter(student=request.user).first()
    id_card_status = "⏳ Pending"
    if id_card and id_card.is_issued and id_card.issued_at:
        id_card_status = "✅ Issued"

    # ---------------- Progress Calculation ----------------
    total_steps = 6
    completed_steps = sum([1 for d in document_status if d["verified"]])
    if letter and letter.is_signed:
        completed_steps += 1
    if id_card and id_card.issued_at:
        completed_steps += 1

    progress_percent = round((completed_steps / total_steps) * 100)

    context = {
        "student_user": student_user,
        "document_status": document_status,
        "letter": letter,
        "id_card": id_card,
        "id_card_status": id_card_status,
        "progress_percent": progress_percent,
    }

    return render(request, "academy/student_onboarding.html", context)
###upcoming exams####
@login_required
@user_passes_test(is_student)
def student_scheduled_exams(request):
    student = Student.objects.get(user=request.user)
    batch = student.batch

    if not batch:
        messages.warning(request, "You are not assigned to any batch.")
        return redirect("student_dashboard")

    # Get exams for the batch which are in the future or today
    today = timezone.now().date()
    scheduled_exams = Exam.objects.filter(batch=batch, date__gte=today).order_by('date')

    return render(request, "academy/student_scheduled_exams.html", {
        "scheduled_exams": scheduled_exams,
        "student": student,
    })
###create announcement##########
from .forms import AnnouncementForm
from .models import Announcement, Batch

@login_required
def create_announcement(request):
    user = request.user
    if request.method == "POST":
        form = AnnouncementForm(request.POST)
        if form.is_valid():
            ann = form.save(commit=False)
            ann.created_by = user
            # Limit trainer to their own batch
            if hasattr(user, 'trainer'):
                ann.batch = form.cleaned_data['batch']
            ann.save()
            messages.success(request, "Announcement posted successfully!")
            return redirect('announcement_list')
    else:
        form = AnnouncementForm()
        # Limit batch choices for trainer
        if hasattr(user, 'trainer'):
            form.fields['batch'].queryset = user.trainer.batches.all()
    return render(request, "academy/announcement_form.html", {"form": form})



@login_required
def announcement_list(request):
    announcements = Announcement.objects.all().order_by('-created_at')
    return render(request, 'academy/announcement_list.html', {'announcements': announcements})

@login_required
def announcement_detail(request, pk):
    announcement = get_object_or_404(Announcement, id=pk)
    return render(request, 'academy/announcement_detail.html', {'announcement': announcement})


@login_required
@user_passes_test(is_student)
def student_announcements(request):
    student = request.user.student
    # Global announcements + batch-specific announcements
    announcements = Announcement.objects.filter(
        visible_to_students=True
    ).filter(
        models.Q(batch__isnull=True) | models.Q(batch=student.batch)
    ).order_by('-created_at')
    return render(request, "academy/student_announcements.html", {"announcements": announcements})


####assignment####
from .models import Assignment, Submission, Batch
from .forms import AssignmentForm, SubmissionForm
###trainer side  ##3
@login_required
def create_assignment(request):
    if request.method == 'POST':
        form = AssignmentForm(request.POST, request.FILES)
        if form.is_valid():
            assignment = form.save(commit=False)
            assignment.trainer = request.user.trainer  # Assuming logged in user is trainer
            assignment.save()
            return redirect('trainer_assignments')
    else:
        form = AssignmentForm()
    return render(request, 'academy/create_assignment.html', {'form': form})


@login_required
def trainer_assignments(request):
    assignments = Assignment.objects.filter(trainer=request.user.trainer)
    return render(request, 'academy/trainer_assignments.html', {'assignments': assignments})

@login_required
def view_submissions(request, assignment_id):
    # Use 'trainer' field instead of 'created_by'
    assignment = get_object_or_404(Assignment, id=assignment_id, trainer=request.user.trainer)
    submissions = assignment.submissions.all()
    return render(request, 'academy/view_submissions.html', {
        'assignment': assignment,
        'submissions': submissions
    })


###student side###
@login_required
def student_assignments(request):
    student = request.user.student
    assignments = Assignment.objects.filter(batch=student.batch)
    return render(request, 'academy/student_assignments.html', {'assignments': assignments})


@login_required
def submit_assignment(request, assignment_id):
    assignment = get_object_or_404(Assignment, id=assignment_id)
    student = request.user.student
    if request.method == 'POST':
        form = SubmissionForm(request.POST, request.FILES)
        if form.is_valid():
            submission = form.save(commit=False)
            submission.assignment = assignment
            submission.student = student
            submission.save()
            return redirect('student_assignments')
    else:
        form = SubmissionForm()
    return render(request, 'academy/submit_assignment.html', {'form': form, 'assignment': assignment})


##student monitoring###
def student_monitoring(request, batch_id):
    batch = get_object_or_404(Batch, id=batch_id)
    students = batch.students.all()  # related_name="students" in Student model

    student_data = []

    for student in students:
        # 1️⃣ Attendance %
        total_classes = Attendance.objects.filter(batch=batch).count()
        present_count = Attendance.objects.filter(batch=batch, student=student, status="Present").count()
        attendance_percent = (present_count / total_classes * 100) if total_classes > 0 else 0

        # 2️⃣ Average Marks
        avg_marks = ExamResult.objects.filter(student=student, exam__batch=batch).aggregate(avg=Avg('marks_obtained'))['avg'] or 0

        # 3️⃣ Assignments
        total_assignments = Assignment.objects.filter(batch=batch).count()
        submitted_assignments = Submission.objects.filter(student=student, assignment__batch=batch).count()

        student_data.append({
            'student': student,
            'attendance_percent': round(attendance_percent, 2),
            'avg_marks': round(avg_marks, 2),
            'submitted_assignments': submitted_assignments,
            'total_assignments': total_assignments
        })

    context = {
        'batch': batch,
        'student_data': student_data
    }
    return render(request, 'academy/student_monitoring.html', context)