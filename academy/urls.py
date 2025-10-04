from django.urls import path
from . import views
from . import bdm_views

urlpatterns=[
    path('',views.home,name='home'),

    path('login/', views.user_login, name='user_login'),
    path('logout/', views.user_logout, name='logout'),

    # Dashboards
    path('bdm-dashboard/', views.bdm_dashboard, name='bdm_dashboard'),
    path('trainer-dashboard/', views.trainer_dashboard, name='trainer_dashboard'),
    path('student-dashboard/', views.student_dashboard, name='student_dashboard'),

    # Students
    path('register-student/', views.add_student, name='register_student'),


    # BDM Features
    path('leads/', views.leads_list, name='leads_list'),
    path('leads/add/', views.add_lead, name='add_lead'),
    path("leads/<int:lead_id>/", views.lead_detail, name="lead_detail"),
    path("leads/<int:lead_id>/edit/", views.edit_lead, name="edit_lead"),



    path('lead/<int:lead_id>/followup/add/', views.add_followup, name='add_followup'),
    # path("add-counselor/", views.add_counselor, name="add_counselor"),


# Students
   path('students/', views.students_list, name='students_list'),                  # List all students
   path('students/add/', views.add_student, name='student_add'),                  # Add new student
   path('students/success/<int:student_id>/', views.student_success, name='student_success'),  # Student success
   path('students/edit/<int:student_id>/', views.edit_student, name='edit_student'),          # Edit student
   path('students/delete/<int:student_id>/', views.delete_student, name='delete_student'),    # Delete student



    # path('students/', views.students_list, name='students_list'),
    # path('students/add/', views.add_student, name='student_add'),
    # path("students/success/<int:student_id>/", views.student_success, name="student_success"),
    path("payments/add/<int:student_id>/", views.add_payment, name="payment_add"),

    path('payments/', views.payments_list, name='payments_list'),
    path("student/payments/add/", views.add_balance_payment, name="student_add_payment"),

    path('student/payments/', views.student_payments, name='student_payments'),
    ## Page to show all students for adding/viewing payments
    path('bdm/payments/', views.bdm_add_payment_page, name='bdm_add_payment_page'),


    path("student/profile/", views.student_profile, name="student_profile"),

    # Trainer-specific students list
    path('trainer/students/', views.trainer_students_list, name='trainer_students_list'),





    path('trainer/courses/', views.trainer_courses, name='trainer_courses'),

    path('onboarding/', views.onboarding_list, name='onboarding_list'),
    path('onboarding/<int:student_id>/', views.manage_onboarding, name='manage_onboarding'),

    # Batches
    path('batches/', views.batches_list, name='batches_list'),
    path('batches/add/', views.add_batch, name='add_batch'),
    path('batches/edit/<int:batch_id>/', views.edit_batch, name='edit_batch'),
    path('student/add/', views.add_student, name='add_student'),

    # Attendance
    path('attendance/<int:batch_id>/', views.attendance_list, name='attendance_list'),
    path('attendance/add/<int:batch_id>/', views.add_attendance, name='add_attendance'),

    # Feedback
    path('feedback/<int:batch_id>/', views.feedback_list, name='feedback_list'),
    path('feedback/add/<int:batch_id>/', views.add_feedback, name='add_feedback'),

    # # Student Issues
    # path('issues/', views.issues_list, name='issues_list'),
    # path('issues/add/', views.add_issue, name='add_issue'),
    #report
    path("reports/", views.reports_dashboard, name="reports_dashboard"),

    path("profile/", views.profile, name="profile"),

    # academy/urls.py
    path('password-change/', views.change_password, name='password_change'),



   # Lesson plan & progress
    path("trainer/batch/<int:batch_id>/lesson-plan/", views.lesson_plan_detail, name="lesson_plan_detail"),
    path("trainer/batch/<int:batch_id>/progress/add/", views.lesson_progress_add, name="lesson_progress_add"),
    path("trainer/batch/<int:batch_id>/extension/", views.course_extension_request, name="course_extension_request"),
    path("trainer/batch/<int:batch_id>/lesson-plan/edit/",views.lesson_plan_edit,name="lesson_plan_edit"),
    path("student/batch/<int:batch_id>/syllabus/",views.student_syllabus_progress,name="student_syllabus_progress"),
  # Exams
    path("trainer/batch/<int:batch_id>/exam/create/", views.exam_create, name="exam_create"),
    path("exam/<int:exam_id>/", views.exam_detail, name="exam_detail"),
    # path("exam/<int:exam_id>/enter-marks/", views.exam_enter_marks, name="exam_enter_marks"),
    path("exam/<int:exam_id>/enter-marks/<int:student_id>/", views.exam_enter_marks, name="exam_enter_marks"),
    path("exams/", views.exam_list, name="exam_list"),

    path("student/results/", views.student_exam_results, name="student_exam_results"),

    # Certification
    path("trainer/certification/reviews/", views.certification_review_list, name="certification_review_list"),
    path("trainer/certification/review/<int:student_id>/", views.certification_review, name="certification_review"),
    path("bdm/certification/issue/<int:student_id>/", views.certification_issue, name="certification_issue"),
    path("student/certification/confirm/", views.certification_confirm_details, name="certification_confirm_details"),
    # urls.py
    path("certificate/view/<int:cert_id>/", views.view_certificate, name="view_certificate"),


    # Placement
    path("student/placement/interest/", views.placement_interest_update, name="placement_interest_update"),
    path("placement/<int:student_id>/add/", views.placement_activity_add, name="placement_activity_add"),
    path("placement/<int:student_id>/", views.placement_activity_list, name="placement_activity_list"),

    # Leave
    path("student/leave/apply/", views.leave_apply, name="leave_apply"),
    path("trainer/leave/reviews/", views.leave_review_list, name="leave_review_list"),
    path("trainer/leave/<int:leave_id>/<str:decision>/", views.leave_review, name="leave_review"),
    #trainer attendance
    path('trainer/batches/', views.trainer_batches_list, name='trainer_batches_list'),
    path('trainer/attendance/<int:batch_id>/', views.trainer_attendance_list, name='trainer_attendance_list'),
    path('trainer/attendance/add/<int:batch_id>/', views.trainer_add_attendance, name='trainer_add_attendance'),

    path("student/attendance/", views.student_attendance, name="student_attendance"),

    path("student/leaves/", views.student_leave_list, name="student_leave_list"),


    #student onboarding
    # Student side
    path("documents/upload/", views.upload_document, name="upload_document"),

    # Admin/BDM side
    path("bdm/documents/", views.document_list, name="document_list"),
    path("bdm/documents/<int:doc_id>/verify/", views.verify_document, name="verify_document"),

    #Enrollment
    path("enrollment/", views.enrollment_status, name="enrollment_status"),
    path("enrollment/confirm/", views.confirm_enrollment, name="confirm_enrollment"),
    #ID card
    path("issue-id-card/", views.issue_id_card, name="issue_id_card"),
    path('bdm/enrollments/', views.enrollment_list, name='enrollment_list'),
    path('bdm/idcards/', views.id_card_list, name='id_card_list'),
    path('id-card/view/', views.view_id_card, name='view_id_card'),


    # Admin dashboard
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('admin-certification/<int:cert_id>/', views.admin_certification_review, name='admin_certification_review'),
    path('admin-certifications/pending/', views.admin_certification_list, name='admin_certification_list'),
    path("certificate/download/<int:cert_id>/", views.download_certificate, name="download_certificate"),

    #Book &LMS###
    path('student/lms/<int:content_id>/access/', views.lms_content_access, name='lms_content_access'),


    # academy/urls.py
    # ---------------- LMS Content ----------------
    path("lms/", views.lms_content_list, name="lms_content_list"),
    path("lms/add/", views.lms_content_add, name="lms_content_add"),
    path("lms/<int:pk>/edit/", views.lms_content_edit, name="lms_content_edit"),
    path("lms/<int:pk>/delete/", views.lms_content_delete, name="lms_content_delete"),


    # ---------------- Books Issued ----------------
    path("books/", views.books_issued_list, name="books_issued_list"),
    path("books/add/", views.books_issued_add, name="books_issued_add"),
    path("books/<int:pk>/edit/", views.books_issued_edit, name="books_issued_edit"),
    path("books/<int:pk>/delete/", views.books_issued_delete, name="books_issued_delete"),


    path("bdm/books/issue/", views.issue_book, name="issue_book"),


    #student enquiry
    path("enquiry/", views.student_enquiry, name="student_enquiry"),

    ##Tele aller
    path("add-telecaller/", views.add_telecaller, name="add_telecaller"),
    path("lead/<int:lead_id>/assign/", views.assign_lead, name="lead_assign"),

    ###staff leave request####
    path("staff-leave-request/", views.staff_leave_request, name="staff_leave_request"),

    ##payment&invoice validation
    path("payment/<int:payment_id>/invoice/", views.payment_invoice_view, name="payment_invoice"),

    # Student feedback
    path('student/feedback/', views.submit_feedback, name='submit_feedback'),

    # Trainer feedback
    path('trainer/feedback/', views.trainer_feedback, name='trainer_feedback'),

    # Trainer side
    path("issues/", views.issue_list, name="issues_list"),  # 👈 matches your redirect
    path("issues/create/", views.issue_create, name="issue_create"),
    path("issues/<int:pk>/update/", views.issue_update, name="issue_update"),

    # Student side
    path("student/issues/", views.student_issue_list, name="student_issue_list"),
    path("student/issues/create/", views.student_issue_create, name="student_issue_create"),

    ###substitute teaching###
    path("substitute/new/", views.create_substitute_request, name="create_substitute_request"),
    path("substitute/my/", views.my_substitute_requests, name="my_substitute_requests"),
    path("substitute/complete/<int:pk>/", views.complete_substitute_request, name="complete_substitute_request"),

 ###forgot pwd###
    path('reset-password/', views.reset_password, name='reset_password')



]