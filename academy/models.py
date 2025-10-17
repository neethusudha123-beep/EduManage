from django.db import models
from django.contrib.auth.models import User, Group
import random, string
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
from django.conf import settings


# ------------------ Choices ------------------
EXPERIENCE_CHOICES = [
    ('Junior', 'Junior'),
    ('Senior', 'Senior'),
]

STATUS_CHOICES = [
    ("New", "New"),
    ("In Progress", "In Progress"),
    ("Converted", "Converted"),
    ("Lost", "Lost"),
]


# ------------------ Trainer ------------------
class Trainer(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, blank=True, null=True)
    first_name = models.CharField(max_length=50)
    last_name = models.CharField(max_length=50)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=15)
    expertise = models.CharField(max_length=200)
    experience_level = models.CharField(max_length=10, choices=EXPERIENCE_CHOICES, default='Junior')
    profile_image = models.ImageField(upload_to='trainer_images/', blank=True, null=True)
    date_of_joining = models.DateField()

    class Meta:
        verbose_name = "Trainer"
        verbose_name_plural = "Trainers"

    def __str__(self):
        return f"{self.first_name} {self.last_name}"

    def save(self, *args, **kwargs):
        if not self.user:
            password = ''.join(random.choices(string.ascii_letters + string.digits, k=8))
            new_user = User.objects.create_user(username=self.email, password=password, email=self.email)
            self.user = new_user
            trainer_group, created = Group.objects.get_or_create(name="Trainer")
            self.user.groups.add(trainer_group)
        super().save(*args, **kwargs)


# ------------------ BDM ------------------
class BDM(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, blank=True, null=True)
    first_name = models.CharField(max_length=50)
    last_name = models.CharField(max_length=50)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=15)
    region = models.CharField(max_length=100)
    experience_level = models.CharField(max_length=10, choices=EXPERIENCE_CHOICES, default='Junior')
    profile_image = models.ImageField(upload_to='bdm_images/', blank=True, null=True)
    date_of_joining = models.DateField()
    notification_enabled = models.BooleanField(default=True)

    class Meta:
        verbose_name = "BDM"
        verbose_name_plural = "BDMs"

    def __str__(self):
        return f"{self.first_name} {self.last_name}"

    def save(self, *args, **kwargs):
        if not self.user:
            password = ''.join(random.choices(string.ascii_letters + string.digits, k=8))
            new_user = User.objects.create_user(username=self.email, password=password, email=self.email)
            self.user = new_user
            bdm_group, created = Group.objects.get_or_create(name="BDM")
            self.user.groups.add(bdm_group)
        super().save(*args, **kwargs)


# ------------------ Student ------------------

class Student(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, blank=True, null=True)
    bdm = models.ForeignKey("BDM", on_delete=models.CASCADE, related_name='students')
    trainer = models.ForeignKey("Trainer", on_delete=models.SET_NULL, related_name="students", null=True, blank=True)
    batch = models.ForeignKey("Batch", on_delete=models.SET_NULL, null=True, blank=True, related_name="students")  # link to Batch

    # 🔹 Personal Info
    first_name = models.CharField(max_length=50, blank=True, null=True)
    last_name = models.CharField(max_length=50, blank=True, null=True)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=15)
    dob = models.DateField(blank=True, null=True)
    gender = models.CharField(max_length=10, choices=[("Male","Male"),("Female","Female"),("Other","Other")], blank=True, null=True)

    # 🔹 Academic Info
    course = models.CharField(max_length=100)
    profile_image = models.ImageField(upload_to='student_images/', blank=True, null=True)
    date_registered = models.DateField(auto_now_add=True)

    def __str__(self):
        return f"{self.first_name} {self.last_name or ''}".strip()

    def save(self, *args, **kwargs):
        # ✅ Auto-create login account if not already created
        if not self.user:
            # generate random password
            password = ''.join(random.choices(string.ascii_letters + string.digits, k=8))
            # create User object
            new_user = User.objects.create_user(
                username=self.email,
                password=password,
                email=self.email,
                first_name=self.first_name or "",
                last_name=self.last_name or ""
            )
            self.user = new_user

            # add student to Student group
            student_group, created = Group.objects.get_or_create(name="Student")
            self.user.groups.add(student_group)

            # store plain password temporarily (for showing after registration)
            self._plain_password = password

        else:
            # Keep User table in sync if Student is updated
            self.user.first_name = self.first_name or ""
            self.user.last_name = self.last_name or ""
            self.user.email = self.email
            self.user.username = self.email
            self.user.save()

        super().save(*args, **kwargs)

    @property
    def plain_password(self):
        """Return plain password if available (for success message)"""
        return getattr(self, "_plain_password", None)

    @property
    def lesson_progress_percent(self):
        """
        Returns the student's own lesson progress based on attendance and lesson plan.
        Only counts lessons the student attended.
        """
        total_sessions = self.batch.lesson_plan.total_sessions if hasattr(self.batch, "lesson_plan") else 0

        if total_sessions == 0:
            return 0

        # Count number of lessons student attended (Present)
        attended_dates = self.attendance.filter(status="Present").values_list("date", flat=True).distinct()

        # Count how many of these dates actually have a lesson entry
        lessons_done = self.batch.progress_entries.filter(date__in=attended_dates).count()

        return round((lessons_done / total_sessions) * 100, 2)


# ------------------ Counselor ------------------DElete part###
class Counselor(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, blank=True, null=True)
    name = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=15)
    specialization = models.CharField(max_length=100, blank=True, null=True)

    def __str__(self):
        return self.name


# ------------------ CounselorNote ------------------
class CounselorNote(models.Model):
    lead = models.ForeignKey("Lead", on_delete=models.CASCADE, related_name="counselor_notes")
    counselor = models.ForeignKey(Counselor, on_delete=models.CASCADE)
    note = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)



############################################Delete end####
# models.py
class Telecaller(models.Model):
    name = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=15)

    def __str__(self):
        return self.name
# ------------------ TelecallerNote ------------------
class TelecallerNote(models.Model):
    lead = models.ForeignKey("Lead", on_delete=models.CASCADE, related_name="telecaller_notes")
    telecaller = models.ForeignKey(Telecaller, on_delete=models.CASCADE)
    note = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)


# ------------------ Lead ------------------
class Lead(models.Model):
    bdm = models.ForeignKey(BDM, on_delete=models.CASCADE, related_name="leads")
    name = models.CharField(max_length=100)
    email = models.EmailField()
    phone = models.CharField(max_length=15, blank=True, null=True)
    source = models.CharField(max_length=50)

    # Make campaign optional (only for inside leads)
    campaign = models.CharField(max_length=100, blank=True, null=True)

    # Add a course field (for outside leads)
    course = models.CharField(max_length=100, blank=True, null=True)

    # 🔹 New field for student qualification
    qualification = models.CharField(
        max_length=50,
        choices=[
            ("High School", "High School"),
            ("Bachelor's", "Bachelor's"),
            ("Master's", "Master's"),
            ("PhD", "PhD"),
            ("Other", "Other")
        ],
        blank=True,
        null=True
    )

    status = models.CharField(max_length=50, choices=STATUS_CHOICES, default="New")
    telecaller = models.ForeignKey("Telecaller", on_delete=models.SET_NULL, null=True, blank=True)

    def __str__(self):
        return f"{self.name} - {self.status}"


class FollowUp(models.Model):
    lead = models.ForeignKey(Lead, on_delete=models.CASCADE, related_name="followups")
    telecaller = models.ForeignKey('Telecaller', on_delete=models.SET_NULL, null=True, blank=True)
    date = models.DateField(auto_now_add=True)
    notes = models.TextField()
    next_follow_up_date = models.DateField(blank=True, null=True)
    status = models.CharField(max_length=50, choices=STATUS_CHOICES, default="In Progress")

    def __str__(self):
        return f"Follow-up for {self.lead.name} on {self.date}"




# ------------------ Payment ------------------
class Payment(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="payments")
    payment_type = models.CharField(max_length=20, choices=[
        ("Booking Fee", "Booking Fee"),
        ("Balance Fee", "Balance Fee"),
        ("EMI", "EMI"),
        ("PDC", "PDC"),
    ])
    amount_paid = models.FloatField()
    balance_amount = models.FloatField()
    document = models.FileField(upload_to="payment_docs/", blank=True, null=True)
    due_date = models.DateField(blank=True, null=True)
    date_paid = models.DateField(auto_now_add=True)
    # ✅ Admin validation status
    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("validated", "Validated"),
    ]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")

    def __str__(self):
        return f"{self.student.first_name} {self.student.last_name} - {self.payment_type} - {self.amount_paid} - {self.status}"



#########################################delete
# ------------------ Onboarding ------------------
class Onboarding(models.Model):
    student = models.OneToOneField(Student, on_delete=models.CASCADE, related_name="onboarding")
    documents_collected = models.BooleanField(default=False)
    enrollment_letter_issued = models.BooleanField(default=False)
    id_card_issued = models.BooleanField(default=False)
    pdc_collected = models.BooleanField(default=False)

##########################################################
# ------------------ Academic Coordination ------------------
class Batch(models.Model):
    name = models.CharField(max_length=100)
    course = models.CharField(max_length=100)
    trainer = models.ForeignKey(Trainer, on_delete=models.SET_NULL, null=True, blank=True, related_name="batches")
    schedule = models.TextField()  # e.g., "Mon-Wed-Fri 6-8PM"

    # 🔹 New field for fee per batch
    fees_amount = models.FloatField(default=0)

    def __str__(self):
        return f"{self.name} - {self.course}"

######################################################
class Attendance(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="attendance")
    batch = models.ForeignKey(Batch, on_delete=models.CASCADE, related_name="attendance")
    date = models.DateField()
    status = models.CharField(max_length=10, choices=[("Present", "Present"), ("Absent", "Absent")])


class Feedback(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="feedbacks")
    batch = models.ForeignKey(Batch, on_delete=models.CASCADE, related_name="feedbacks")
    comments = models.TextField()
    rating = models.IntegerField(default=5)
    created_at = models.DateTimeField(auto_now_add=True)
#################delete end#######




# ---------- student and trainer task ----------


# ---------- Lesson Plan & Progress ----------
class LessonPlan(models.Model):
    batch = models.OneToOneField(Batch, on_delete=models.CASCADE, related_name="lesson_plan")
    syllabus = models.TextField(blank=True, null=True)
    total_sessions = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f"Lesson Plan - {self.batch.name}"

    @property
    def sessions_covered(self):
        # Use batch's related progress_entries
        return self.batch.progress_entries.count()

    @property
    def progress_percent(self):
        if self.total_sessions == 0:
            return 0
        return round((self.sessions_covered / self.total_sessions) * 100, 2)


class LessonProgress(models.Model):
    batch = models.ForeignKey(Batch, on_delete=models.CASCADE, related_name="progress_entries")
    trainer = models.ForeignKey(Trainer, on_delete=models.SET_NULL, null=True, blank=True)
    date = models.DateField(default=timezone.now)
    topic = models.CharField(max_length=200)
    notes = models.TextField(blank=True, null=True)

    class Meta:
        ordering = ["-date"]

    def __str__(self):
        return f"{self.batch.name} - {self.topic} ({self.date})"


class CourseExtensionRequest(models.Model):
    batch = models.ForeignKey(Batch, on_delete=models.CASCADE, related_name="extension_requests")
    requested_by = models.ForeignKey(Trainer, on_delete=models.SET_NULL, null=True, blank=True)
    reason = models.TextField()
    requested_on = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=[("Pending","Pending"),("Approved","Approved"),("Rejected","Rejected")], default="Pending")

    def __str__(self):
        return f"Extension: {self.batch.name} - {self.status}"


# ---------- Exams & Grades ----------
EXAM_TYPES = [
    ("Quiz", "Quiz"),
    ("Mid-Term", "Mid-Term"),
    ("Final", "Final"),
]

class Exam(models.Model):
    batch = models.ForeignKey(Batch, on_delete=models.CASCADE, related_name="exams")
    exam_type = models.CharField(max_length=20, choices=EXAM_TYPES)
    date = models.DateField()
    max_marks = models.PositiveIntegerField(default=100, validators=[MinValueValidator(1)])
    min_pass_percent = models.FloatField(default=40.0, validators=[MinValueValidator(0), MaxValueValidator(100)])
    required_attendance_percent = models.FloatField(default=75.0, validators=[MinValueValidator(0), MaxValueValidator(100)])
    fees_must_be_cleared = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.batch.name} - {self.exam_type} ({self.date})"


class ExamResult(models.Model):
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name="results")
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="exam_results")
    marks_obtained = models.FloatField(validators=[MinValueValidator(0)])
    grade = models.CharField(max_length=2, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("exam", "student")

    def __str__(self):
        return f"{self.student} - {self.exam.exam_type} - {self.marks_obtained}"

    def save(self, *args, **kwargs):
        if self.marks_obtained is not None:
            percent = (self.marks_obtained / max(self.exam.max_marks, 1)) * 100
            if percent >= 85:
                self.grade = "A"
            elif percent >= 70:
                self.grade = "B"
            elif percent >= self.exam.min_pass_percent:
                self.grade = "C"
            else:
                self.grade = "F"
        else:
            self.grade = None  # No marks yet

        super().save(*args, **kwargs)


# ---------- Certification ----------
class Certification(models.Model):
    student = models.OneToOneField("Student", on_delete=models.CASCADE, related_name="certification")

    # Eligibility & approvals
    eligible = models.BooleanField(default=False)
    approved_by_trainer = models.BooleanField(default=False)
    approved_by_admin = models.BooleanField(default=False)  # Admin approval

    # Issuance
    issued = models.BooleanField(default=False)
    issued_on = models.DateField(blank=True, null=True)

    # Academic info
    overall_percent = models.FloatField(
        default=0, validators=[MinValueValidator(0), MaxValueValidator(100)]
    )

    # Remarks / confirmations
    trainer_remarks = models.TextField(blank=True, null=True)
    admin_remarks = models.TextField(blank=True, null=True)
    details_confirmed = models.BooleanField(default=False)

    def __str__(self):
        return f"Certification - {self.student} ({'Issued' if self.issued else 'Pending'})"

# ---------- Placement ----------
PLACEMENT_STATUS = [
    ("Applied","Applied"),
    ("Interview","Interview"),
    ("Selected","Selected"),
    ("Offered","Offered"),
    ("Rejected","Rejected"),
    ("Joined","Joined"),
]

class PlacementInterest(models.Model):
    student = models.OneToOneField(Student, on_delete=models.CASCADE, related_name="placement_interest")
    willing = models.BooleanField(default=False)
    updated_on = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.student} - {'Willing' if self.willing else 'Not Willing'}"


class PlacementActivity(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="placement_activities")
    company = models.CharField(max_length=150)
    role = models.CharField(max_length=150)
    drive_date = models.DateField()
    status = models.CharField(max_length=20, choices=PLACEMENT_STATUS, default="Applied")
    notes = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"{self.student} - {self.company} - {self.status}"


# ---------- Leave ----------
LEAVE_STATUS = [("Pending","Pending"), ("Approved","Approved"), ("Rejected","Rejected")]

class LeaveRequest(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="leave_requests")
    batch = models.ForeignKey(Batch, on_delete=models.CASCADE, related_name="leave_requests")
    from_date = models.DateField()
    to_date = models.DateField()
    reason = models.TextField()
    status = models.CharField(max_length=10, choices=LEAVE_STATUS, default="Pending")
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_by = models.ForeignKey(Trainer, on_delete=models.SET_NULL, null=True, blank=True)

    def __str__(self):
        return f"Leave: {self.student} ({self.from_date} → {self.to_date}) - {self.status}"

#2. Document Submission
class StudentDocument(models.Model):
    DOCUMENT_TYPES = [
        ("PHOTO", "Photo"),
        ("AADHAAR", "Aadhaar"),
        ("CERTIFICATE", "Certificate"),
        ("RESIDENCE", "Residence Proof"),
    ]

    student = models.ForeignKey(User, on_delete=models.CASCADE)
    document_type = models.CharField(max_length=50, choices=DOCUMENT_TYPES)
    file = models.FileField(upload_to="student_docs/")
    is_verified = models.BooleanField(default=False)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.student.username} - {self.document_type}"

##3: Enrollment Letter
class EnrollmentLetter(models.Model):
    student = models.OneToOneField(User, on_delete=models.CASCADE)
    is_signed = models.BooleanField(default=False)
    signed_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"Enrollment - {self.student.username}"

class StudentIDCard(models.Model):
    student = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    issued_at = models.DateTimeField(null=True, blank=True)  # ⬅️ no auto_now_add
    is_issued = models.BooleanField(default=False)           # ⬅️ track if admin issued
    issued_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True, blank=True,
        on_delete=models.SET_NULL,
        related_name="issued_idcards"
    )

    def __str__(self):
        return f"ID Card - {self.student.username}"



######LMS and BOOKS######
class LMSContent(models.Model):
    batch = models.ForeignKey(Batch, on_delete=models.CASCADE, related_name="lms_contents")
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True, null=True)
    file = models.FileField(upload_to="lms/")
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.title} - {self.batch.name}"

class LMSAccess(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="lms_accesses")
    content = models.ForeignKey(LMSContent, on_delete=models.CASCADE, related_name="access_records")
    accessed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("student", "content")

    def __str__(self):
        return f"{self.student.user.get_full_name()} accessed {self.content.title}"


class BooksIssued(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="books_issued")
    title = models.CharField(max_length=200)
    issue_date = models.DateField(default=timezone.now)
    return_date = models.DateField(blank=True, null=True)

    def __str__(self):
        return f"{self.title} - {self.student.user.get_full_name()}"


###Admin part#####


# 3. Leave Request (Trainer / BDM)
class StaffLeaveRequest(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    role_choices = [
        ('Trainer', 'Trainer'),
        ('BDM', 'BDM'),
    ]
    role = models.CharField(max_length=20, choices=role_choices)
    reason = models.TextField()
    from_date = models.DateField()
    to_date = models.DateField()
    status_choices = [
        ('Pending', 'Pending'),
        ('Approved', 'Approved'),
        ('Rejected', 'Rejected'),
    ]
    status = models.CharField(max_length=20, choices=status_choices, default='Pending')

    def __str__(self):
        return f"{self.user.username} - {self.role} - {self.status}"


# 4. Monthly Report
class MonthlyReport(models.Model):
    month = models.CharField(max_length=20)  # Example: "September 2025"
    created_at = models.DateTimeField(auto_now_add=True)
    details = models.TextField()

    def __str__(self):
        return f"Report - {self.month}"



##student trainer feedback###
class TrainerFeedback(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='trainer_feedbacks')
    trainer = models.ForeignKey(Trainer, on_delete=models.SET_NULL, null=True, blank=True, related_name='trainer_feedbacks')
    rating = models.PositiveSmallIntegerField()  # e.g., 1-5
    comment = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.student} → {self.trainer} ({self.rating})"


####student issues####
STATUS_CHOICES = [
    ("pending", "Pending"),
    ("in_progress", "In Progress"),
    ("resolved", "Resolved"),
]

CATEGORY_CHOICES = [
    ("academic", "Academic"),
    ("attendance", "Attendance"),
    ("exam", "Exam"),
    ("other", "Other"),
]

class StudentIssue(models.Model):
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name="issues")
    title = models.CharField(max_length=255, default="General Issue")  # 👈 default added
    description = models.TextField()
    category = models.CharField(
        max_length=20,
        choices=CATEGORY_CHOICES,
        default="other"
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="pending"
    )
    resolution_notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(blank=True, null=True)

    def __str__(self):
        return f"{self.student.username} - {self.title}"
######Substitute teaching#####
class SubstituteRequest(models.Model):
    created_by = models.ForeignKey(User, on_delete=models.CASCADE)   # trainer
    batch = models.ForeignKey(Batch, on_delete=models.CASCADE)
    date = models.DateField()
    reason = models.TextField()
    requested_at = models.DateTimeField(auto_now_add=True)
    is_completed = models.BooleanField(default=False)
    portions_covered = models.TextField(blank=True)
    attendance_recorded = models.BooleanField(default=False)
    remarks = models.TextField(blank=True)

    def mark_completed(self, portions, attendance, remarks=""):
        self.portions_covered = portions
        self.attendance_recorded = attendance
        self.remarks = remarks
        self.is_completed = True
        self.save()

    def __str__(self):
        return f"{self.batch} | {self.date} | by {self.created_by}"


##online class
class OnlineClass(models.Model):
    batch = models.ForeignKey(Batch, on_delete=models.CASCADE)
    trainer = models.ForeignKey(Trainer, on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    meeting_link = models.URLField()
    date_time = models.DateTimeField()
    description = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"{self.title} - {self.batch.name}"


class Announcement(models.Model):
    title = models.CharField(max_length=255)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    batch = models.ForeignKey('Batch', on_delete=models.SET_NULL, null=True, blank=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    visible_to_students = models.BooleanField(default=True)

    def __str__(self):
        return self.title

####assignment####


class Assignment(models.Model):
    trainer = models.ForeignKey("Trainer", on_delete=models.CASCADE, related_name="assignments")
    batch = models.ForeignKey("Batch", on_delete=models.CASCADE, related_name="assignments")
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    file = models.FileField(upload_to="assignments/", blank=True, null=True)
    due_date = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


class Submission(models.Model):
    assignment = models.ForeignKey(Assignment, on_delete=models.CASCADE, related_name="submissions")
    student = models.ForeignKey("Student", on_delete=models.CASCADE, related_name="submissions")
    file = models.FileField(upload_to="submissions/")
    submitted_at = models.DateTimeField(auto_now_add=True)
    grade = models.CharField(max_length=20, blank=True, null=True)
    feedback = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"{self.student} - {self.assignment.title}"

