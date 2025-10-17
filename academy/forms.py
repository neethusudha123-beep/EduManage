from django import forms
from .models import Trainer, BDM, Student, Lead, Payment


# -------- Trainer Form --------
class TrainerForm(forms.ModelForm):
    class Meta:
        model = Trainer
        fields = [
            'first_name',
            'last_name',
            'email',
            'phone',
            'expertise',
            'experience_level',
            'date_of_joining',
            'profile_image',
        ]
        widgets = {
            'date_of_joining': forms.DateInput(attrs={'type': 'date'}),
        }


# -------- BDM Form --------
class BDMForm(forms.ModelForm):
    class Meta:
        model = BDM
        fields = [
            'first_name',
            'last_name',
            'email',
            'phone',
            'region',
            'experience_level',
            'date_of_joining',
            'profile_image',
            'notification_enabled',
        ]
        widgets = {
            'date_of_joining': forms.DateInput(attrs={'type': 'date'}),
        }


# -------- Student Form --------
from django import forms
from .models import Student, Batch, Trainer


class StudentForm(forms.ModelForm):
    class Meta:
        model = Student
        fields = [
            "first_name",
            "last_name",
            "email",
            "phone",
            "dob",
            "gender",
            "course",
            "trainer",  # Trainer field
            "batch",    # Batch field
            "profile_image",
        ]
        widgets = {
            "first_name": forms.TextInput(attrs={"class": "form-control"}),
            "last_name": forms.TextInput(attrs={"class": "form-control"}),
            "email": forms.EmailInput(attrs={"class": "form-control"}),
            "phone": forms.TextInput(attrs={"class": "form-control"}),
            "dob": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "gender": forms.Select(attrs={"class": "form-select"}),
            "course": forms.TextInput(attrs={"class": "form-control", "placeholder": "Enter Course Name"}),
            "trainer": forms.Select(attrs={"class": "form-select"}),
            "batch": forms.Select(attrs={"class": "form-select"}),
            "profile_image": forms.ClearableFileInput(attrs={"class": "form-control"}),
        }

    def __init__(self, *args, **kwargs):
        super(StudentForm, self).__init__(*args, **kwargs)
        # Show all batches regardless of trainer
        self.fields['batch'].queryset = Batch.objects.all()


# -------- Lead Form --------
from django import forms
from .models import Lead

class LeadForm(forms.ModelForm):
    class Meta:
        model = Lead
        fields = ["name", "email", "phone", "source", "course", "campaign", "status", "qualification"]
        widgets = {
            "course": forms.TextInput(attrs={"placeholder": "Enter course (for outside leads)"}),
            "campaign": forms.TextInput(attrs={"placeholder": "Enter campaign (for inside leads)"}),
            "qualification": forms.Select(attrs={"class": "form-control"}),  # dropdown for qualification
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({"class": "form-control"})



from django import forms
from .models import FollowUp

class FollowUpForm(forms.ModelForm):
    class Meta:
        model = FollowUp
        fields = ["telecaller", "notes", "next_follow_up_date", "status"]
        widgets = {
            "notes": forms.Textarea(attrs={"rows": 3}),
            "next_follow_up_date": forms.DateInput(attrs={"type": "date"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({'class': 'form-control'})


# -------- Payment Form --------
class PaymentForm(forms.ModelForm):
    class Meta:
        model = Payment
        fields = [
            'payment_type',
            'amount_paid',
            'balance_amount',

            'document',
            'due_date',
        ]
        widgets = {
            'due_date': forms.DateInput(attrs={'type': 'date'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Apply Bootstrap class to all fields
        for field in self.fields.values():
            field.widget.attrs.update({'class': 'form-control'})



from django import forms
from .models import Counselor

class CounselorForm(forms.ModelForm):
    class Meta:
        model = Counselor
        fields = ["name", "email", "phone", "specialization"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "email": forms.EmailInput(attrs={"class": "form-control"}),
            "phone": forms.TextInput(attrs={"class": "form-control"}),
            "specialization": forms.TextInput(attrs={"class": "form-control"}),
        }



from django import forms
from .models import Onboarding

class OnboardingForm(forms.ModelForm):
    class Meta:
        model = Onboarding
        fields = ['documents_collected', 'enrollment_letter_issued', 'id_card_issued', 'pdc_collected']
        widgets = {
            'documents_collected': forms.CheckboxInput(),
            'enrollment_letter_issued': forms.CheckboxInput(),
            'id_card_issued': forms.CheckboxInput(),
            'pdc_collected': forms.CheckboxInput(),
        }




from django import forms
from .models import Batch, Attendance, Feedback, StudentIssue

class BatchForm(forms.ModelForm):
    class Meta:
        model = Batch
        fields = ['name', 'course', 'trainer', 'schedule', 'fees_amount']  # ✅ added fees_amount
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Batch Name'}),
            'course': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Course Name'}),
            'trainer': forms.Select(attrs={'class': 'form-select'}),
            'schedule': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'e.g., Mon-Wed-Fri 6-8PM'}),
            'fees_amount': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Total Fee for Batch'}),
        }


# class AttendanceForm(forms.ModelForm):
#     class Meta:
#         model = Attendance
#         fields = ['student', 'batch', 'date', 'status']
#         widgets = {
#             'student': forms.Select(attrs={'class': 'form-select'}),
#             'batch': forms.Select(attrs={'class': 'form-select'}),
#             'date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
#             'status': forms.Select(attrs={'class': 'form-select'}),
#         }

class FeedbackForm(forms.ModelForm):
    class Meta:
        model = Feedback
        fields = ['student', 'batch', 'comments', 'rating']
        widgets = {
            'student': forms.Select(attrs={'class': 'form-select'}),
            'batch': forms.Select(attrs={'class': 'form-select'}),
            'comments': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Enter feedback here...'}),
            'rating': forms.NumberInput(attrs={'class': 'form-control', 'min': 1, 'max': 5}),
        }







##############################################
from django import forms
from .models import (
    LessonPlan, LessonProgress, CourseExtensionRequest, Exam, ExamResult,
    Certification, PlacementInterest, PlacementActivity,LeaveRequest
)


# forms.py
class LessonPlanForm(forms.ModelForm):
    class Meta:
        model = LessonPlan
        fields = ["syllabus", "total_sessions"]  # remove "batch"
        widgets = {
            "syllabus": forms.Textarea(attrs={"rows": 4, "class": "form-control"}),
            "total_sessions": forms.NumberInput(attrs={"class": "form-control"}),
        }


class LessonProgressForm(forms.ModelForm):
    class Meta:
        model = LessonProgress
        fields = ["topic", "notes", "date"]
        widgets = {
            "topic": forms.TextInput(attrs={"class": "form-control"}),
            "notes": forms.Textarea(attrs={"rows": 3, "class": "form-control"}),
            "date": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
        }


class CourseExtensionRequestForm(forms.ModelForm):
    class Meta:
        model = CourseExtensionRequest
        fields = ["reason"]
        widgets = {
            "reason": forms.Textarea(attrs={"rows": 3, "class": "form-control"}),
        }


class ExamForm(forms.ModelForm):
    class Meta:
        model = Exam
        fields = [
            "exam_type", "date", "max_marks",
            "min_pass_percent", "required_attendance_percent", "fees_must_be_cleared"
        ]
        widgets = {
            "exam_type": forms.Select(attrs={"class": "form-control"}),
            "date": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
            "max_marks": forms.NumberInput(attrs={"class": "form-control"}),
            "min_pass_percent": forms.NumberInput(attrs={"class": "form-control"}),
            "required_attendance_percent": forms.NumberInput(attrs={"class": "form-control"}),
            "fees_must_be_cleared": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }


class ExamResultForm(forms.ModelForm):
    class Meta:
        model = ExamResult
        fields = ["marks_obtained"]  # only marks are editable
        widgets = {
            "marks_obtained": forms.NumberInput(attrs={"class": "form-control"}),
        }


# class CertificationReviewForm(forms.ModelForm):
#     class Meta:
#         model = Certification
#         fields = ["approved_by_trainer", "remarks"]
#         widgets = {
#             "approved_by_trainer": forms.CheckboxInput(attrs={"class": "form-check-input"}),
#             "remarks": forms.Textarea(attrs={"rows": 3, "class": "form-control"}),
#         }


# class CertificationStudentConfirmForm(forms.ModelForm):
#     class Meta:
#         model = Certification
#         fields = ["details_confirmed"]
#         widgets = {
#             "details_confirmed": forms.CheckboxInput(attrs={"class": "form-check-input"}),
#         }


class PlacementInterestForm(forms.ModelForm):
    class Meta:
        model = PlacementInterest
        fields = ["willing"]
        widgets = {
            "willing": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }


class PlacementActivityForm(forms.ModelForm):
    class Meta:
        model = PlacementActivity
        fields = ["company", "role", "drive_date", "status", "notes"]
        widgets = {
            "company": forms.TextInput(attrs={"class": "form-control"}),
            "role": forms.TextInput(attrs={"class": "form-control"}),
            "drive_date": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
            "status": forms.Select(attrs={"class": "form-control"}),
            "notes": forms.Textarea(attrs={"rows": 3, "class": "form-control"}),
        }

class LeaveRequestForm(forms.ModelForm):
    class Meta:
        model = LeaveRequest
        fields = ["from_date", "to_date", "reason"]
        widgets = {
            "from_date": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
            "to_date": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
            "reason": forms.Textarea(attrs={"rows": 3, "class": "form-control"}),
        }



class AttendanceForm(forms.ModelForm):
    class Meta:
        model = Attendance
        fields = ['student', 'date', 'status']  # batch removed
        widgets = {
            'student': forms.Select(attrs={'class': 'form-select'}),
            'date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
        }
###########################################
from django import forms
from .models import StudentDocument

class DocumentForm(forms.ModelForm):
    class Meta:
        model = StudentDocument
        fields = ["document_type", "file"]
#########################################
from django import forms
from .models import Certification

class CertificationReviewForm(forms.ModelForm):
    class Meta:
        model = Certification
        fields = ['trainer_remarks', 'approved_by_trainer']
        widgets = {
            'trainer_remarks': forms.Textarea(attrs={
                'class': 'form-control',  # Bootstrap styling
                'rows': 4,
                'placeholder': 'Enter your remarks here...'
            }),
            'approved_by_trainer': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
        }
        labels = {
            'trainer_remarks': 'Trainer Remarks',
            'approved_by_trainer': 'Approve Certification',
        }

class CertificationAdminApprovalForm(forms.ModelForm):
    admin_remarks = forms.CharField(widget=forms.Textarea, required=False, label="Admin Remarks")

    class Meta:
        model = Certification
        fields = ['admin_remarks']
class CertificationStudentConfirmForm(forms.ModelForm):
    details_confirmed = forms.BooleanField(required=True, label="I confirm my details are correct for certification")

    class Meta:
        model = Certification
        fields = ['details_confirmed']



# academy/forms.py
from django import forms
from .models import LMSContent,BooksIssued

class LMSContentForm(forms.ModelForm):
    class Meta:
        model = LMSContent
        fields = ["batch", "title", "description", "file"]
        widgets = {
            "batch": forms.Select(attrs={"class": "form-control"}),
            "title": forms.TextInput(attrs={"class": "form-control"}),
            "description": forms.Textarea(attrs={"rows": 3, "class": "form-control"}),
            "file": forms.ClearableFileInput(attrs={"class": "form-control"}),
        }
class BooksIssuedForm(forms.ModelForm):
    class Meta:
        model = BooksIssued
        fields = ["student", "title", "issue_date", "return_date"]


########################
# forms.py
from django import forms
from .models import Telecaller

class TelecallerForm(forms.ModelForm):
    class Meta:
        model = Telecaller
        fields = ['name', 'email', 'phone']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Full Name'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Email'}),
            'phone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Phone Number'}),
        }



from django import forms
from .models import StaffLeaveRequest

class StaffLeaveRequestForm(forms.ModelForm):
    class Meta:
        model = StaffLeaveRequest
        fields = ["role", "reason", "from_date", "to_date"]
        widgets = {
            "role": forms.Select(attrs={"class": "form-select"}),
            "reason": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
            "from_date": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
            "to_date": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
        }



####trainer feedback####
from django import forms
from .models import TrainerFeedback

class TrainerFeedbackForm(forms.ModelForm):
    class Meta:
        model = TrainerFeedback
        fields = ['trainer', 'rating', 'comment']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({'class': 'form-control'})



####student isssue
class StudentIssueForm(forms.ModelForm):
    class Meta:
        model = StudentIssue
        fields = ['title', 'category', 'description']  # remove 'student' and 'status'
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'rows': 3, 'class': 'form-control'}),
            'category': forms.Select(attrs={'class': 'form-control'}),
        }


from django import forms
from .models import StudentIssue

class TrainerIssueForm(forms.ModelForm):
    class Meta:
        model = StudentIssue
        fields = ['student', 'title', 'category', 'description', 'status', 'resolution_notes']
        widgets = {
            'student': forms.Select(attrs={'class': 'form-control'}),
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'rows': 3, 'class': 'form-control'}),
            'category': forms.Select(attrs={'class': 'form-control'}),
            'status': forms.Select(attrs={'class': 'form-control'}),
            'resolution_notes': forms.Textarea(attrs={'rows': 3, 'class': 'form-control'}),
        }
###############################################
from django import forms
from .models import SubstituteRequest

class SubstituteRequestForm(forms.ModelForm):
    class Meta:
        model = SubstituteRequest
        fields = ["batch", "date", "reason"]
        widgets = {
            "batch": forms.Select(attrs={"class": "form-control"}),
            "date": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
            "reason": forms.Textarea(attrs={"rows": 3, "class": "form-control"}),
        }


class SubstituteCompletionForm(forms.ModelForm):
    class Meta:
        model = SubstituteRequest
        fields = ["portions_covered", "attendance_recorded", "remarks"]
        widgets = {
            "portions_covered": forms.Textarea(attrs={"rows": 3, "class": "form-control"}),
            "attendance_recorded": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "remarks": forms.Textarea(attrs={"rows": 2, "class": "form-control"}),
        }

from django import forms
from .models import OnlineClass

class OnlineClassForm(forms.ModelForm):
    class Meta:
        model = OnlineClass
        fields = ['batch', 'title', 'meeting_link', 'date_time', 'description']

        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'batch': forms.Select(attrs={'class': 'form-select'}),
            'meeting_link': forms.URLInput(attrs={'class': 'form-control'}),
            'date_time': forms.DateTimeInput(attrs={'class': 'form-control', 'type': 'datetime-local'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }

from django import forms
from .models import Announcement

class AnnouncementForm(forms.ModelForm):
    class Meta:
        model = Announcement
        fields = ['title', 'message', 'batch', 'visible_to_students']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter announcement title'
            }),
            'message': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Write your announcement here...'
            }),
            'batch': forms.Select(attrs={
                'class': 'form-select',
            }),
            'visible_to_students': forms.CheckboxInput(attrs={
                'class': 'form-check-input',
            }),
        }
        labels = {
            'visible_to_students': 'Visible to Students',
        }
##assignment###
from django import forms
from .models import Assignment, Submission


# Reusable date input with calendar picker
class DateInput(forms.DateInput):
    input_type = 'date'


# ========== Trainer Form ==========
class AssignmentForm(forms.ModelForm):
    class Meta:
        model = Assignment
        fields = ['batch', 'title', 'description', 'file', 'due_date']
        widgets = {
            'batch': forms.Select(attrs={
                'class': 'form-select',
            }),
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter assignment title',
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Write assignment instructions or details...',
            }),
            'file': forms.ClearableFileInput(attrs={
                'class': 'form-control',
            }),
            'due_date': DateInput(attrs={
                'class': 'form-control',
            }),
        }
        labels = {
            'batch': 'Select Batch',
            'title': 'Assignment Title',
            'description': 'Assignment Description',
            'file': 'Attach File (optional)',
            'due_date': 'Due Date',
        }

    # Optional clean method example (validation)
    def clean_due_date(self):
        due_date = self.cleaned_data.get('due_date')
        if not due_date:
            raise forms.ValidationError("Please select a due date.")
        return due_date


# ========== Student Submission Form ==========
class SubmissionForm(forms.ModelForm):
    class Meta:
        model = Submission
        fields = ['file']
        widgets = {
            'file': forms.ClearableFileInput(attrs={
                'class': 'form-control',
            }),
        }
        labels = {
            'file': 'Upload Your Assignment File',
        }

    # Optional validation (prevent empty upload)
    def clean_file(self):
        file = self.cleaned_data.get('file')
        if not file:
            raise forms.ValidationError("Please upload your assignment file.")
        return file
