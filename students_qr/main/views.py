from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required, user_passes_test
from .models import Student, Certificate, Diploma, PaymentReceipt, StudentUniversity
from .forms import CertificateForm, DiplomaForm, PaymentReceiptForm, StudentForm, StudentUniversityFormSet
from .qr_generator import generate_certificate_qr, generate_diploma_qr


def admin_required(function=None):
    """
    Декоратор для проверки, что пользователь является администратором
    """
    actual_decorator = user_passes_test(
        lambda u: u.is_authenticated and (u.is_staff or u.is_superuser),
        login_url='students:login'
    )
    if function:
        return actual_decorator(function)
    return actual_decorator

@login_required
def student_list(request):
    students = Student.objects.all().order_by('full_name_english')
    is_admin = request.user.is_staff or request.user.is_superuser
    return render(request, 'students/student_list.html', {
        'students': students,
        'is_admin': is_admin
    })

# @login_required
# def student_detail(request, student_id):
#     student = get_object_or_404(Student, id=student_id)
#     certificates = student.certificates.all()
#     diplomas = student.diplomas.all()
#     return render(request, 'students/student_detail.html', {
#         'student': student,
#         'certificates': certificates,
#         'diplomas': diplomas
#     })


from .models import Student, Certificate, Diploma, PaymentReceipt
from .forms import CertificateForm, DiplomaForm, PaymentReceiptForm

@login_required
def student_detail(request, student_id):
    student = get_object_or_404(Student, id=student_id)
    certificates = student.certificates.all()
    diplomas = student.diplomas.all()
    payment_receipts = student.payment_receipts.all()
    
    # Добавляем флаг is_admin в контекст
    is_admin = request.user.is_staff or request.user.is_superuser
    
    if request.method == 'POST' and is_admin:
        # Проверяем, какой тип формы был отправлен
        if 'add_receipt' in request.POST:
            form = PaymentReceiptForm(request.POST, request.FILES)
            if form.is_valid():
                receipt = form.save(commit=False)
                receipt.student = student
                receipt.save()
                messages.success(request, 'Чек успешно загружен')
                return redirect('students:student_detail', student_id=student.id)
        
        # Удаление чека
        elif 'delete_receipt' in request.POST:
            receipt_id = request.POST.get('receipt_id')
            if receipt_id:
                receipt = get_object_or_404(PaymentReceipt, id=receipt_id, student=student)
                receipt.delete()
                messages.success(request, 'Чек успешно удален')
                return redirect('students:student_detail', student_id=student.id)
        
        # Удаление сертификата
        elif 'delete_certificate' in request.POST:
            certificate_id = request.POST.get('certificate_id')
            if certificate_id:
                certificate = get_object_or_404(Certificate, id=certificate_id, student=student)
                certificate.delete()
                messages.success(request, 'Сертификат успешно удален')
                return redirect('students:student_detail', student_id=student.id)
        
        # Удаление диплома
        elif 'delete_diploma' in request.POST:
            diploma_id = request.POST.get('diploma_id')
            if diploma_id:
                diploma = get_object_or_404(Diploma, id=diploma_id, student=student)
                diploma.delete()
                messages.success(request, 'Диплом успешно удален')
                return redirect('students:student_detail', student_id=student.id)
    
    else:
        form = PaymentReceiptForm()
    
    return render(request, 'students/student_detail.html', {
        'student': student,
        'certificates': certificates,
        'diplomas': diplomas,
        'payment_receipts': payment_receipts,
        'form': form,
        'is_admin': is_admin,
    })

# students/views.py
from django.shortcuts import get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Student

@login_required
def delete_student(request, student_id):
    """Удаление студента и всех связанных данных"""
    if not (request.user.is_staff or request.user.is_superuser):
        messages.error(request, 'У вас нет прав для удаления студентов')
        return redirect('students:student_list')
    
    student = get_object_or_404(Student, id=student_id)
    
    if request.method == 'POST':
        # Получаем имя студента для сообщения
        student_name = student.full_name_english
        
        # Удаляем студента (это также удалит все связанные объекты,
        # если в моделях правильно настроены on_delete=CASCADE)
        student.delete()
        
        messages.success(request, f'Студент {student_name} успешно удален')
        return redirect('students:student_list')
    
    # Если запрос не POST, перенаправляем на страницу студента
    return redirect('students:student_detail', student_id=student_id)

@admin_required
def add_certificate(request, student_id):
    student = get_object_or_404(Student, id=student_id)
    
    if request.method == 'POST':
        form = CertificateForm(request.POST, request.FILES)
        if form.is_valid():
            certificate = form.save(commit=False)
            certificate.student = student
            certificate.save()
            
            # Генерируем QR-код после сохранения справки
            generate_certificate_qr(certificate, request)
            
            return redirect('students:student_detail', student_id=student.id)
    else:
        form = CertificateForm()
    
    return render(request, 'students/add_certificate.html', {
        'form': form,
        'student': student
    })

@admin_required
def add_diploma(request, student_id):
    student = get_object_or_404(Student, id=student_id)
    
    if request.method == 'POST':
        form = DiplomaForm(request.POST, request.FILES)
        if form.is_valid():
            diploma = form.save(commit=False)
            diploma.student = student
            diploma.save()
            
            # Генерируем QR-код после сохранения диплома
            generate_diploma_qr(diploma, request)
            
            return redirect('students:student_detail', student_id=student.id)
    else:
        form = DiplomaForm()
    
    return render(request, 'students/add_diploma.html', {
        'form': form,
        'student': student
    })

@login_required
def certificate_detail(request, student_id, certificate_id):
    student = get_object_or_404(Student, id=student_id)
    certificate = get_object_or_404(Certificate, id=certificate_id, student=student)
    return render(request, 'students/certificate_detail.html', {
        'certificate': certificate,
        'student': student
    })

@login_required
def diploma_detail(request, student_id, diploma_id):
    student = get_object_or_404(Student, id=student_id)
    diploma = get_object_or_404(Diploma, id=diploma_id, student=student)
    return render(request, 'students/diploma_detail.html', {
        'diploma': diploma,
        'student': student
    })


from django.http import FileResponse, Http404
import os

@login_required
def view_receipt(request, student_id, receipt_id):
    """Просмотр чека оплаты"""
    student = get_object_or_404(Student, id=student_id)
    receipt = get_object_or_404(PaymentReceipt, id=receipt_id, student=student)
    
    if not receipt.payment_receipt:
        raise Http404("Файл чека не найден")
    
    # Проверяем расширение файла
    file_extension = os.path.splitext(receipt.payment_receipt.name)[1].lower()
    
    if file_extension == '.pdf':
        return FileResponse(receipt.payment_receipt.open(), 
                          content_type='application/pdf')
    else:
        return FileResponse(receipt.payment_receipt.open(), 
                          content_type='image/jpeg')


@admin_required
def add_student(request):
    if request.method == 'POST':
        form = StudentForm(request.POST, request.FILES)
        university_formset = StudentUniversityFormSet(request.POST, request.FILES)
        
        if form.is_valid():
            student = form.save()
            
            # Сохраняем университеты
            university_formset = StudentUniversityFormSet(request.POST, request.FILES, instance=student)
            if university_formset.is_valid():
                university_formset.save()
            
            return redirect('students:student_detail', student_id=student.id)
    else:
        form = StudentForm()
        university_formset = StudentUniversityFormSet()
    
    return render(request, 'students/add_student.html', {
        'form': form,
        'university_formset': university_formset,
    })


from django.shortcuts import redirect
from django.urls import reverse
from django.conf import settings
from django.utils.translation import activate
from django.http import HttpResponseRedirect

def set_language(request):
    if request.method == 'POST':
        language = request.POST.get('language')
        
        # Проверяем, что язык поддерживается
        if language in dict(settings.LANGUAGES).keys():
            # Сохраняем язык в сессии
            request.session['user_language'] = language
            request.session.modified = True  # Важно!
    
    # Возвращаем на предыдущую страницу
    redirect_url = request.META.get('HTTP_REFERER', '/')
    return HttpResponseRedirect(redirect_url)

def toggle_language(request):
    # Получаем текущий язык из сессии или дефолтный
    current_language = request.session.get('user_language', settings.LANGUAGE_CODE)
    
    # Переключаем язык
    new_language = 'ar' if current_language == 'ru' else 'ru'
    
    # Сохраняем новый язык в сессии
    request.session['user_language'] = new_language
    request.session.modified = True  # Важно для сохранения сессии!
    
    # Возвращаем на предыдущую страницу без GET параметров
    redirect_url = request.META.get('HTTP_REFERER', '/')
    
    # Убираем параметр lang из URL если он есть
    from urllib.parse import urlparse, urlunparse, parse_qs, urlencode
    if redirect_url:
        parsed = urlparse(redirect_url)
        query_dict = parse_qs(parsed.query)
        
        # Удаляем параметр lang если он есть
        if 'lang' in query_dict:
            del query_dict['lang']
        
        # Собираем URL обратно
        new_query = urlencode(query_dict, doseq=True)
        redirect_url = urlunparse(parsed._replace(query=new_query))
    
    return HttpResponseRedirect(redirect_url or '/')