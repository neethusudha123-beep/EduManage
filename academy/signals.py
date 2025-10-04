from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone
from .models import Student, EnrollmentLetter, StudentIDCard, StudentDocument


# 1️⃣ Create Enrollment Letter when a Student is created
@receiver(post_save, sender=Student)
def create_enrollment_letter(sender, instance, created, **kwargs):
    if created:
        EnrollmentLetter.objects.get_or_create(
            student=instance.user,   # ✅ EnrollmentLetter expects User
            defaults={'is_signed': False, 'signed_at': None}
        )


# # 2️⃣ Issue ID Card when all required documents are verified
# @receiver(post_save, sender=StudentDocument)
# def issue_id_card_when_documents_verified(sender, instance, **kwargs):
#     user = instance.student  # StudentDocument.student is a User
#
#     # Required document types
#     required_docs = {"PHOTO", "AADHAAR", "CERTIFICATE", "RESIDENCE"}
#
#     # Collect unique verified docs for this user
#     verified_docs = set(
#         StudentDocument.objects.filter(
#             student=user, is_verified=True
#         ).values_list("document_type", flat=True)
#     )
#
#     # Check enrollment letter status
#     try:
#         enrollment = EnrollmentLetter.objects.get(student=user)
#         enrollment_signed = enrollment.is_signed
#     except EnrollmentLetter.DoesNotExist:
#         enrollment_signed = False
#
#     # Check if ID card exists
#     id_card, created = StudentIDCard.objects.get_or_create(
#         student=user,
#         defaults={'issued_at': None}  # create if not exists
#     )
#
#     # Issue ID card if all docs verified and enrollment signed
#     if required_docs.issubset(verified_docs) and enrollment_signed:
#         if id_card.issued_at is None:  # only update if not issued yet
#             id_card.issued_at = timezone.now()
#             id_card.save()
