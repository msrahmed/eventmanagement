from django.urls import path
from . import views

urlpatterns = [
    path('login/', views.user_login, name='login'),
    path('', views.dashboard_redirect, name='dashboard_redirect'),
    path('main/', views.main_dashboard, name='main_dashboard'),
    path('unit/', views.unit_dashboard, name='unit_dashboard'),

    # Unit CRUD
    path('units/', views.manage_units, name='manage_units'),
    path('units/create/', views.create_unit, name='create_unit'),
    path('units/edit/<int:unit_id>/', views.edit_unit, name='edit_unit'),
    path('units/delete/<int:unit_id>/', views.delete_unit, name='delete_unit'),

    # User CRUD
    path('users/', views.manage_users, name='manage_users'),
    path('users/create/', views.create_user, name='create_user'),
    path('users/edit/<int:user_id>/', views.edit_user, name='edit_user'),
    path('users/delete/<int:user_id>/', views.delete_user, name='delete_user'),

    # Registrations
    path('registrations/', views.manage_registrations, name='manage_registrations'),
]
