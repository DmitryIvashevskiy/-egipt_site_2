from django.utils import translation
from django.conf import settings

class LanguageMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        # Получаем язык из сессии, куки или параметра GET
        user_language = None
        
        # 1. Проверяем GET параметр (для отладки)
        if 'lang' in request.GET:
            user_language = request.GET.get('lang')
            if user_language in dict(settings.LANGUAGES).keys():
                request.session['user_language'] = user_language
        
        # 2. Проверяем сессию
        elif 'user_language' in request.session:
            user_language = request.session.get('user_language')
        
        # 3. Проверяем куки (если используете)
        # elif 'django_language' in request.COOKIES:
        #     user_language = request.COOKIES.get('django_language')
        
        # 4. Используем язык браузера или дефолтный
        if not user_language:
            user_language = request.META.get('HTTP_ACCEPT_LANGUAGE', '').split(',')[0].split('-')[0]
            if user_language not in dict(settings.LANGUAGES).keys():
                user_language = settings.LANGUAGE_CODE
        
        # Устанавливаем язык
        translation.activate(user_language)
        request.LANGUAGE_CODE = user_language
        
        response = self.get_response(request)
        
        # Устанавливаем заголовок Content-Language
        response['Content-Language'] = user_language
        
        # Сохраняем в куки (опционально)
        # response.set_cookie('django_language', user_language)
        
        return response