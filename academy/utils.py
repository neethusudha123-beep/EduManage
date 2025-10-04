from django.db.models import Sum
from .models import Attendance, LessonPlan, Student, Payment

def attendance_percent(student: Student) -> float:
    if not student.batch:
        return 0.0
    qs = Attendance.objects.filter(student=student, batch=student.batch)
    total = qs.count()
    if total == 0:
        return 0.0
    present = qs.filter(status="Present").count()
    return round((present / total) * 100, 2)

def fees_cleared(student: Student) -> bool:
    agg = student.payments.aggregate(total_balance=Sum("balance_amount"))
    return (agg.get("total_balance") or 0) <= 0

def academics_percent(student: Student) -> float:
    if not student.batch or not hasattr(student.batch, "lesson_plan"):
        return 0.0
    lp = student.batch.lesson_plan
    return lp.progress_percent

def is_exam_eligible(student: Student, required_attendance=75.0, require_fees=True) -> bool:
    if require_fees and not fees_cleared(student):
        return False
    return attendance_percent(student) >= required_attendance

def is_certification_eligible(student: Student, min_percent=40.0, required_attendance=75.0, require_fees=True) -> bool:
    if require_fees and not fees_cleared(student):
        return False
    if attendance_percent(student) < required_attendance:
        return False
    if academics_percent(student) < min_percent:
        return False
    return True
