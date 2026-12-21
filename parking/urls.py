from django.urls import path
from django.contrib.auth import views as auth_views
from django.views.generic import TemplateView
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('about/', TemplateView.as_view(template_name='parking/about.html'), name='about'),
    path('register/', views.register, name='register'),
    path('login/', auth_views.LoginView.as_view(
        template_name='parking/login.html'
    ), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('plan/', views.plan, name='plan'),
    path('book/<int:pk>/', views.book, name='book'),
    path('bookings/', views.mine, name='mine'),
    path('bookings/<int:pk>/cancel/', views.cancel, name='cancel'),
]
